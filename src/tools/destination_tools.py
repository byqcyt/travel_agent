from langchain_core.tools import tool
from dotenv import load_dotenv
from typing import Optional, Dict
from pydantic import BaseModel, Field
import requests
from langchain_tavily import TavilySearch
import os

load_dotenv()


def _tavily(query: str, max_results: int = 5):
    if not os.getenv("TAVILY_API_KEY", "").strip():
        return "TAVILY_API_KEY not set"
    try:
        return TavilySearch(max_results=max_results, topic="general").invoke(query)
    except Exception as e:
        return f"Tavily search error: {e}"


class CitySearchInput(BaseModel):
    keyword: str = Field(description="Keyword that starts a city's name. Example: PARIS")
    countryCode: Optional[str] = Field(None, description="ISO 3166 Alpha-2 country code. Example: FR")
    max: Optional[int] = Field(3, description="Number of results to return")
    include: Optional[list] = Field(default_factory=lambda: ["AIRPORTS"], description="Resources to include, e.g., AIRPORTS")


@tool
def city_search_amadeus(input: CitySearchInput) -> dict:
    """Search for a city and its IATA code / coordinates via web search."""
    q = f"{input.keyword} {input.countryCode or ''} city IATA airport code latitude longitude"
    result = _tavily(q, input.max or 3)
    return {"results": result}


class ActivitiesInput(BaseModel):
    latitude: float = Field(..., description="Latitude in decimal degrees. Example: 41.397158")
    longitude: float = Field(..., description="Longitude in decimal degrees. Example: 2.160873")
    radius: Optional[int] = Field(1, description="Search radius in km (0-20). Default is 1.")
    city: Optional[str] = Field(None, description="City name, e.g. 'Bangkok'. Strongly recommended.")


@tool
def get_tours_and_activities(input: ActivitiesInput) -> dict:
    """Find real tours and activities near a location via web search (Tavily)."""
    place = input.city or f"latitude {input.latitude}, longitude {input.longitude}"
    q = f"top tours and activities in {place} near {place} within {input.radius} km"
    result = _tavily(q, 5)
    return {"place": place, "results": result}


@tool
def get_city_coordinates(input: CitySearchInput) -> Dict:
    """Get latitude and longitude for a city via web search."""
    q = f"{input.keyword} {input.countryCode or ''} city latitude longitude coordinates"
    result = _tavily(q, 3)
    return {"results": result}


@tool
def get_user_location(_: dict = {}) -> Dict:
    """Gets the user's current location using their IP address."""
    try:
        response = requests.get("http://ip-api.com/json/")
        if response.status_code == 200:
            data = response.json()
            return {
                "city": data.get("city").replace("é", "e").upper(),
                "country": data.get("countryCode"),
            }
        return {"error": f"Failed to get location: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def tavily_search_tool(query: str, max_results: int = 5):
    """General web search fallback (requires TAVILY_API_KEY)."""
    return _tavily(query, max_results)
