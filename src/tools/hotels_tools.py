from langchain_core.tools import tool
from dotenv import load_dotenv
from typing import Optional, Dict, List
from pydantic import BaseModel, Field
from langchain_tavily import TavilySearch
import os

load_dotenv()


def _tavily(query: str, max_results: int = 5):
    """Run Tavily search and return a flat list of {title,url,content} dicts."""
    if not os.getenv("TAVILY_API_KEY", "").strip():
        return []
    try:
        result = TavilySearch(max_results=max_results, topic="general").invoke(query)
    except Exception:
        return []
    if isinstance(result, dict):
        return result.get("results") or []
    return result if isinstance(result, list) else []


class HotelSearchInput(BaseModel):
    city_code: str = Field(..., description="City name, e.g., 'Paris' or 'Tokyo'")
    radius: str | int = Field(description="Unused; kept for compatibility.", default="5")


class HotelOffer(BaseModel):
    hotelids: str = Field(default="", description="City or hotel name to search, e.g. 'Paris'.")
    adults: int = Field(default=2, description="Number of adult guests per room.")
    checkInDate: str = Field(default="", description="Check-in date YYYY-MM-DD.")
    checkOutDate: str = Field(default="", description="Check-out date YYYY-MM-DD.")
    countryOfResidence: Optional[str] = Field(default=None, description="ISO country code of residence.")
    roomQuantity: int = Field(default=1, description="Number of rooms.")
    priceRange: str = Field(default="200-300", description="Nightly price range, e.g. '200-300'.")
    currency: str = Field(default="CNY", description="ISO 4217 currency code; default CNY, override when the user asks for another currency.")


@tool
def search_hotels(input_data: HotelSearchInput) -> List[dict]:
    """Search real hotels in a city with prices via web search (Tavily)."""
    q = f"best hotels in {input_data.city_code} prices nightly rating neighborhoods booking"
    rows = _tavily(q, 10)
    out = []
    for r in rows[:10]:
        out.append({
            "name": r.get("title") or r.get("name") or "Unknown",
            "url": r.get("url"),
            "description": r.get("content"),
        })
    return out


@tool
def get_hotel_offers(input_data: HotelOffer) -> List[Dict]:
    """Get real hotel offers/prices via web search (Tavily)."""
    dates = ""
    if input_data.checkInDate and input_data.checkOutDate:
        dates = f" for {input_data.checkInDate} to {input_data.checkOutDate}"
    q = (
        f"{input_data.hotelids} hotel room prices{dates} "
        f"{input_data.priceRange} {input_data.currency} official site"
    )
    rows = _tavily(q, 5)
    out = []
    for r in rows:
        out.append({
            "hotel_name": input_data.hotelids,
            "title": r.get("title"),
            "url": r.get("url"),
            "description": r.get("content"),
            "source": "web search (Tavily) - verify price on official site",
        })
    return out


def tavily_search_tool(query: str, max_results: int = 5):
    """General web search fallback (requires TAVILY_API_KEY)."""
    if not os.getenv("TAVILY_API_KEY", "").strip():
        return "TAVILY_API_KEY not set"
    try:
        return TavilySearch(max_results=max_results, topic="general").invoke(query)
    except Exception as e:
        return f"Tavily search error: {e}"
