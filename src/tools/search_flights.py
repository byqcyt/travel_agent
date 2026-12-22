import ast
import json
import re
from datetime import datetime, timezone, timedelta
from typing import Optional

from langchain_core.tools import tool

from src.utils.api_clients import trip_flights, aviationstack, variflight_flight_prices
from src.utils.domestic import is_domestic_route, to_city_code


_CST = timezone(timedelta(hours=8))


DOMESTIC_SOURCE_NOTE = (
    "Price source note: this is a mainland-China domestic route, so quotes come from "
    "VariFlight (飞友/飞常准) in CNY — tax = 基建费, oilfee = 燃油费 (null means the source "
    "did not provide it). Fares are reference quotes; confirm the final price on the "
    "booking page. Mention this briefly when presenting prices."
)

INTL_SOURCE_NOTE = (
    "Price source note: quotes are Trip.com international-site fares ({currency}) "
    "and may differ from mainland China booking platforms (Ctrip/Qunar/Baidu); "
    "treat them as a reference and confirm the final price on the booking page. "
    "Mention this briefly when presenting prices."
)


def _fmt_minutes(minutes) -> str:
    if not minutes:
        return "?"
    return f"{minutes // 60}h{minutes % 60}m"


# ---------------------------------------------------------------------------
# VariFlight (domestic) result helpers
# ---------------------------------------------------------------------------

_NUM_KEYS = ("price", "lowestPrice", "lowPrice", "minPrice", "ticketPrice",
             "cabinPrice", "fare", "adultPrice", "amount")
_NESTED_KEYS = ("cabins", "cabinPrices", "fares", "prices", "discounts", "products", "cabinList")


def _to_number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if value else None
    if isinstance(value, str):
        s = value.strip().replace(",", "")
        try:
            return float(s) if s else None
        except ValueError:
            return None
    return None


def _extract_rows(raw: str):
    """Parse the tool text (JSON or Python-repr payload) into flight dicts."""
    text = (raw or "").strip()
    # MCP returns "Flight prices: {...}" — a Python repr, not strict JSON.
    body = text.split(":", 1)[1].strip() if text.lower().startswith("flight prices:") else text
    if not body:
        return None

    data = None
    for parser in (json.loads, ast.literal_eval, _loads_relaxed):
        try:
            data = parser(body)
            break
        except (ValueError, SyntaxError, TypeError):
            continue
    if data is None:
        return None
    if isinstance(data, list):
        data = {"data": data}

    rows = data if isinstance(data, list) else data.get("data") or data.get("flights")
    if isinstance(data, dict) and rows is None:
        for key in ("list", "items", "result", "records", "flightList"):
            v = data.get(key)
            if isinstance(v, list):
                rows = v
                break
    if not isinstance(rows, list) or not rows:
        return None
    rows = [r for r in rows if isinstance(r, dict)]
    return rows or None


def _loads_relaxed(text: str):
    """Last-resort parser: force double quotes on keys/strings via ast after regex."""
    fixed = re.sub(r"(?<=[{,])\s*'([^']+)'\s*:", r' "\1":', text)
    fixed = fixed.replace("'", '"')
    return json.loads(fixed)


def _row_price(row: dict):
    for k in _NUM_KEYS:
        n = _to_number(row.get(k))
        if n:
            return n
    for k in _NESTED_KEYS:
        v = row.get(k)
        if isinstance(v, list):
            candidates = []
            for c in v:
                if not isinstance(c, dict):
                    continue
                for kk in _NUM_KEYS:
                    n = _to_number(c.get(kk))
                    if n:
                        candidates.append(n)
                        break
            if candidates:
                return min(candidates)
    return None


def _cheapest_cabin(row: dict):
    """Lowest current fare across cabins (prefers economy when both exist)."""
    cabins = row.get("cabins") or row.get("cabinPrices") or []
    cands = []
    for c in cabins:
        if not isinstance(c, dict):
            continue
        price = _to_number(c.get("price"))
        if not price:
            continue
        cands.append({
            "price": price,
            "orig": _to_number(c.get("stprice")),
            "discount": c.get("discount"),
            "name": c.get("classname") or c.get("cabinclass") or "Cabin",
            "seats": c.get("seatnum"),
        })
    if not cands:
        return None
    econ = [c for c in cands if "经济" in str(c["name"]) or str(c["name"]).upper() == "Y"]
    pool = econ or cands
    return min(pool, key=lambda c: c["price"])


def _ts_to_hhmm(value):
    if value in (None, ""):
        return None
    num = _to_number(value)
    if num and num > 1_000_000_000:
        try:
            return datetime.fromtimestamp(int(num), _CST).strftime("%H:%M")
        except (OverflowError, OSError, ValueError):
            pass
    s = str(value)
    return s[-5:] if len(s) >= 5 else s


def _pick(row: dict, *names):
    for n in names:
        v = row.get(n)
        if v not in (None, "", [], {}):
            return v
    return None


def _sort_key(row: dict):
    cab = _cheapest_cabin(row)
    return (cab or {}).get("price") or _row_price(row) or float("inf")


def _format_variflight_rows(rows, limit: int = 3) -> list[str]:
    rows = sorted(rows, key=_sort_key)[:limit]
    lines = []
    for i, row in enumerate(rows, 1):
        fno = _pick(row, "flightno", "flightNo", "flight_no", "flightNumber", "fnum",
                    "flight", "flightCode", "no") or "N/A"
        airline = _pick(row, "airlineAbbrev", "airline", "airlineName", "company") or "Unknown"
        full_airline = _pick(row, "airline")
        aircraft = _pick(row, "genericNameZh", "generic", "aircraft", "aircraftType")
        dep_code = _pick(row, "flightdepcode", "depcode", "dep")
        arr_code = _pick(row, "flightarrcode", "arrcode", "arr")
        dep_apt = _pick(row, "depaptcname", "depairport")
        arr_apt = _pick(row, "arraptcname", "arrairport")
        dep_t = _ts_to_hhmm(_pick(row, "flightdeptimeplandate", "depTime", "departureTime", "std"))
        arr_t = _ts_to_hhmm(_pick(row, "flightarrtimeplandate", "arrTime", "arrivalTime", "sta"))
        dep_term = _pick(row, "flighthterminal", "depTerminal")
        arr_term = _pick(row, "flightterminal", "arrTerminal")
        stopflag = _pick(row, "stopflag")
        tax = _pick(row, "tax", "airportTax")
        oilfee = _pick(row, "oilfee", "fuelFee", "oilFee")

        cab = _cheapest_cabin(row)
        price = (cab or {}).get("price") or _row_price(row)

        parts = [f"Flight {i}:"]
        parts.append(f"• Airline: {airline}" + (f" ({full_airline})" if full_airline and full_airline != airline else ""))
        parts.append(f"• Flight Number: {fno}")
        if dep_code or arr_code:
            route = f"{dep_apt or ''}({dep_code or '?'})" + (f" {dep_term}" if dep_term else "")
            route += f" → {arr_apt or ''}({arr_code or '?'})" + (f" {arr_term}" if arr_term else "")
            parts.append(f"• Route: {route}")
        if dep_t or arr_t:
            parts.append(f"• Times: {dep_t or '?'} → {arr_t or '?'}")
        if aircraft:
            parts.append(f"• Aircraft: {aircraft}")
        if stopflag is not None:
            parts.append(f"• Stops: {stopflag}")
        if cab:
            price_line = f"• Price: {cab['price']:g} CNY ({cab['name']}"
            if cab.get("orig") and cab["orig"] > cab["price"]:
                price_line += f", 原价 {cab['orig']:g}"
            if cab.get("discount"):
                try:
                    price_line += f", {float(cab['discount']) * 10:g}折"
                except (TypeError, ValueError):
                    pass
            if cab.get("seats") is not None:
                price_line += f", 余 {cab['seats']} 座"
            price_line += ")"
            parts.append(price_line)
        elif price:
            parts.append(f"• Price: {price:g} CNY")
        fees = []
        if tax not in (None, ""):
            fees.append(f"基建费 {tax} CNY")
        if oilfee not in (None, ""):
            fees.append(f"燃油费 {oilfee} CNY")
        if fees:
            parts.append("• Fees: " + ", ".join(fees) + " (not included in fare)")
        lines.append("\n".join(parts))
    return lines


def _search_domestic(origin: str, dest: str, departure_date: str) -> str:
    dep_city = to_city_code(origin)
    arr_city = to_city_code(dest)
    try:
        raw = variflight_flight_prices(dep_city, arr_city, departure_date)
    except Exception as e:
        return f"Error searching domestic flights (VariFlight): {e}"
    if not raw:
        return "No flights found for the given criteria."

    rows = _extract_rows(raw)
    header = (
        f"Domestic route (mainland China): {dep_city} → {arr_city} on {departure_date}\n"
        "Data source: VariFlight (飞友/飞常准) getFlightPriceByCities, prices in CNY.\n"
    )
    if rows:
        body = "\n\n".join(_format_variflight_rows(rows, limit=3))
        return f"{header}\n{body}\n\n{DOMESTIC_SOURCE_NOTE}"
    # Unrecognized payload shape: hand the raw text to the agent, with a field legend.
    return (
        f"{header}"
        "Field legend: airline = 航司中文全称, airlineAbbrev = 航司简称, "
        "tax = 基建费(CNY), oilfee = 燃油费(CNY), null = source has no data.\n\n"
        f"{raw[:6000]}\n\n{DOMESTIC_SOURCE_NOTE}"
    )


@tool
def search_flight(
    originLocationCode: str,
    destinationLocationCode: str,
    departureDate: str,
    returnDate: Optional[str] = None,
    adults: int = 1,
    travelClass: Optional[str] = None,
) -> str:
    """Search real flights with prices between two airports/cities.

    Required:
    - originLocationCode: departure IATA code, e.g. "PEK"
    - destinationLocationCode: arrival IATA code, e.g. "NRT"
    - departureDate: YYYY-MM-DD

    Optional:
    - returnDate: ignored (one-way per call; call again for return date)
    - adults: number of adults
    - travelClass: cabin hint

    Data source is picked automatically: mainland-China domestic routes use
    VariFlight (飞友/飞常准), international / HK-Macao-Taiwan routes use Trip.com (API.SH).
    Returns top 3 options with airline, times, stops and real price.
    """
    if is_domestic_route(originLocationCode, destinationLocationCode):
        return _search_domestic(originLocationCode, destinationLocationCode, departureDate)

    try:
        data = trip_flights(
            originLocationCode, destinationLocationCode, departureDate,
            adults=adults, sort="cheapest", limit=10,
        )
    except Exception as e:
        return f"Error searching flights: {e}"

    flights = data.get("flights") or []
    if not flights:
        return "No flights found for the given criteria."

    lines = []
    for i, f in enumerate(flights[:3], 1):
        seg = (f.get("segments") or [{}])[0]
        airline = ", ".join(f.get("airlines") or []) or seg.get("airline") or "Unknown"
        currency = f.get("currency", "CNY")
        price = f.get("price")
        taxes = f.get("taxes")
        price_text = f"{price} {currency}"
        if taxes is not None:
            price_text += f" (taxes included: {taxes} {currency})"
        lines.append(
            f"Flight {i}:\n"
            f"• Airline: {airline}\n"
            f"• Flight Number: {seg.get('flight_number', 'N/A')}\n"
            f"• From {f.get('from')} at {f.get('departure')}\n"
            f"• To {f.get('to')} at {f.get('arrival')}\n"
            f"• Duration: {_fmt_minutes(f.get('duration_min'))}\n"
            f"• Stops: {f.get('stops', 0)}\n"
            f"• Price: {price_text}\n"
            f"• Booking: {data.get('url', '')}"
        )
    currency = flights[0].get("currency", "CNY")
    lines.append(INTL_SOURCE_NOTE.format(currency=currency))
    return "\n".join(lines)


@tool
def get_nearby_airports(
    latitude: float,
    longitude: float,
    radius: Optional[int] = 100,
) -> str:
    """Find airports near coordinates. Currently unavailable on the free data plan."""
    return (
        "Nearby-airport lookup is unavailable on the current free API plan. "
        "Use a known IATA code with search_flight instead, or ask the user "
        "for the nearest airport they know."
    )


@tool
def get_airport_name_from_iata(iata_code: str) -> str:
    """Look up an airport name by IATA code. Currently unavailable on the free plan."""
    return (
        f"Airport name lookup for {iata_code.upper()} is unavailable on the "
        "current free API plan. Use the IATA code directly with search_flight."
    )


@tool
def check_flight_status(flight_number: str, scheduled_date: str) -> str:
    """Check real-time flight status by flight number and date (Aviationstack)."""
    try:
        data = aviationstack("flights", {
            "flight_iata": flight_number.upper(),
            "flight_date": scheduled_date,
        })
    except Exception as e:
        return f"Error fetching flight status: {e}"

    rows = data.get("data") or []
    if not rows:
        return f"No status found for flight {flight_number} on {scheduled_date}."

    f = rows[0]
    dep = f.get("departure") or {}
    arr = f.get("arrival") or {}
    return (
        f"Flight {flight_number} on {scheduled_date}:\n"
        f"• Status: {f.get('flight_status', 'Unknown')}\n"
        f"• Airline: {(f.get('airline') or {}).get('name', 'Unknown')}\n"
        f"• Departure: {dep.get('iata_code') or dep.get('airport')} at {dep.get('scheduled')}\n"
        f"• Arrival: {arr.get('iata_code') or arr.get('airport')} at {arr.get('scheduled')}\n"
        f"• Terminal/Gate: {dep.get('terminal')} / {dep.get('gate')}"
    )


@tool
def get_checkin_links(airlineCode: str, language: Optional[str] = "en-GB") -> str:
    """Check-in link lookup. No free public API provides direct check-in deep links."""
    return (
        f"No free public API provides direct check-in deep links for "
        f"{airlineCode.upper()}. Please check in on the airline's official website."
    )


@tool
def book_flight_manually(
    originLocationCode: str,
    destinationLocationCode: str,
    departureDate: str,
    returnDate: Optional[str] = None,
    adults: int = 1,
    travelClass: Optional[str] = None,
) -> str:
    """Get one real-priced flight option for manual booking.

    Data source is picked automatically: mainland-China domestic routes use
    VariFlight (飞友/飞常准), others use Trip.com. This tool does NOT book.
    """
    if is_domestic_route(originLocationCode, destinationLocationCode):
        dep_city = to_city_code(originLocationCode)
        arr_city = to_city_code(destinationLocationCode)
        try:
            raw = variflight_flight_prices(dep_city, arr_city, departureDate)
        except Exception as e:
            return f"Error fetching domestic flight info (VariFlight): {e}"
        rows = _extract_rows(raw)
        if not rows:
            return (
                f"This tool does not support live booking.\n"
                f"Domestic route {dep_city} → {arr_city} on {departureDate}: no parsed quote.\n"
                f"Raw VariFlight data:\n{raw[:2000]}"
            )
        body = "\n".join(_format_variflight_rows(rows, limit=1))
        return (
            "This tool does not support live booking.\n"
            "Real flight info for manual booking:\n\n"
            f"{body}\n"
            "• Booking: search this flight number on Ctrip/Qunar or the airline's site "
            "(domestic quotes carry no booking URL).\n\n"
            f"{DOMESTIC_SOURCE_NOTE}"
        )

    try:
        data = trip_flights(
            originLocationCode, destinationLocationCode, departureDate,
            adults=adults, sort="cheapest", limit=3,
        )
    except Exception as e:
        return f"Error fetching flight info: {e}"

    flights = data.get("flights") or []
    if not flights:
        return "No flights found for the given criteria."

    f = flights[0]
    seg = (f.get("segments") or [{}])[0]
    airline = ", ".join(f.get("airlines") or []) or seg.get("airline") or "Unknown"
    currency = f.get("currency", "CNY")
    taxes = f.get("taxes")
    price_text = f"{f.get('price')} {currency}"
    if taxes is not None:
        price_text += f" (taxes included: {taxes} {currency})"
    return (
        "This tool does not support live booking.\n"
        "Real flight info for manual booking:\n\n"
        f"• Airline: {airline}\n"
        f"• Flight Number: {seg.get('flight_number', 'N/A')}\n"
        f"• From: {f.get('from')} at {f.get('departure')}\n"
        f"• To: {f.get('to')} at {f.get('arrival')}\n"
        f"• Duration: {_fmt_minutes(f.get('duration_min'))}\n"
        f"• Stops: {f.get('stops', 0)}\n"
        f"• Price: {price_text}\n"
        f"• Booking: {data.get('url', '')}\n\n"
        f"{INTL_SOURCE_NOTE.format(currency=currency)}"
    )
