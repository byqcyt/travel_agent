"""External travel API clients.

Flight search (international / HK-Macao-Taiwan): API.SH (Trip.com public data), 1000 credits/month.
Flight search (mainland China domestic): VariFlight (飞友/飞常准) Aviation MCP.
Flight status: Aviationstack free tier (only /v1/flights is available on free).
All reachable via direct connection from mainland China.
"""
import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

APISH_BASE = "https://api.api.sh/tripcom/v1"
AVIATIONSTACK_BASE = "http://api.aviationstack.com/v1"
TIMEOUT = 60


def _key(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing API key: {name}. Set it in .env")
    return value


def _get(url: str, params: dict | None = None, headers: dict | None = None) -> dict:
    s = requests.Session()
    s.trust_env = False  # bypass stale HTTPS_PROXY in environment
    resp = s.get(url, params=params, headers=headers, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def apish(endpoint: str, params: dict | None = None) -> dict:
    return _get(
        f"{APISH_BASE}/{endpoint}",
        params,
        headers={"x-api-key": _key("APISH_API_KEY")},
    )


def trip_flights(dep: str, arr: str, date: str, adults: int = 1,
                 currency: str | None = None, sort: str = "cheapest",
                 limit: int = 10) -> dict:
    # Trip.com data defaults to USD; use CNY for Chinese users (override via FLIGHT_CURRENCY).
    currency = currency or os.getenv("FLIGHT_CURRENCY", "").strip() or "CNY"
    return apish("flights", {
        "from": dep, "to": arr, "date": date, "adults": adults,
        "currency": currency, "sort": sort, "limit": limit,
    })


def aviationstack(endpoint: str, params: dict | None = None) -> dict:
    params = dict(params or {})
    params["access_key"] = _key("AVIATIONSTACK_API_KEY")
    return _get(f"{AVIATIONSTACK_BASE}/{endpoint}", params)


# ---------------------------------------------------------------------------
# VariFlight (飞友/飞常准) Aviation MCP — used for mainland-China domestic routes
# Docs: https://ai.variflight.com/zh/docs/aviation
# Streamable HTTP, stateless JSON-RPC; auth via X-API-Key header.
# ---------------------------------------------------------------------------

VARIFLIGHT_MCP = "https://ai.variflight.com/servers/aviation/mcp"
MCP_PROTOCOL_VERSION = "2025-03-26"


def _variflight_post(payload: dict, session_id: str | None = None):
    s = requests.Session()
    s.trust_env = False  # avoid stale proxy env
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "X-API-Key": _key("VARIFLIGHT_API_KEY"),
        "MCP-Protocol-Version": MCP_PROTOCOL_VERSION,
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    return s.post(VARIFLIGHT_MCP, json=payload, headers=headers, timeout=45)


def _parse_mcp_body(resp) -> dict:
    ctype = (resp.headers.get("content-type") or "").lower()
    if "text/event-stream" in ctype:
        for line in reversed(resp.text.splitlines()):
            if line.startswith("data:"):
                raw = line[5:].strip()
                try:
                    return json.loads(raw)
                except ValueError:
                    continue
        raise RuntimeError("Empty SSE response from VariFlight MCP")
    return resp.json()


def variflight_tool_call(tool_name: str, arguments: dict) -> str:
    """Call a VariFlight Aviation MCP tool and return its text payload."""
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    resp = _variflight_post(payload)

    # Stateless servers usually accept tools/call directly; if a stateful
    # server asks for a session, do the initialize handshake once and retry.
    if resp.status_code == 400 and "session" in resp.text.lower():
        init = _variflight_post({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "travel-agent", "version": "1.0"},
            },
        })
        sid = init.headers.get("Mcp-Session-Id") or init.headers.get("mcp-session-id")
        if sid:
            _variflight_post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
        resp = _variflight_post(payload, sid)

    if resp.status_code == 401:
        raise RuntimeError(
            "VariFlight API key missing or invalid. Set VARIFLIGHT_API_KEY in .env "
            "(create one at https://ai.variflight.com/keys)."
        )
    if resp.status_code == 403:
        raise RuntimeError(
            "VariFlight quota exhausted or account disabled (create a key / top up at "
            "https://ai.variflight.com/keys)."
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"VariFlight MCP HTTP {resp.status_code}: {resp.text[:300]}")

    body = _parse_mcp_body(resp)
    if "error" in body:
        err = body["error"]
        raise RuntimeError(f"VariFlight MCP error: {err.get('message', err)}")

    result = body.get("result") or {}
    parts = []
    for item in result.get("content") or []:
        if item.get("type") == "text":
            parts.append(item.get("text") or "")
    text = "\n".join(p for p in parts if p).strip()
    if result.get("isError"):
        raise RuntimeError(f"VariFlight tool error: {text[:300]}")
    return text


def variflight_flight_prices(dep_city: str, arr_city: str, dep_date: str) -> str:
    """getFlightPriceByCities — cabin fares per flight (CNY, tax + oilfee included separately)."""
    return variflight_tool_call(
        "getFlightPriceByCities",
        {"dep_city": dep_city, "arr_city": arr_city, "dep_date": dep_date},
    )
