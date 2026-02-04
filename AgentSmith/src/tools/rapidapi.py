from typing import Any
import requests
from pydantic import BaseModel, Field
from .base import BaseTool, ToolMetadata
from .registry import register_tool
import dotenv
import os

from datetime import datetime

dotenv.load_dotenv()


headers = {
    "x-rapidapi-key": os.environ["RAPIDAPI_KEY"],
    "x-rapidapi-host": "booking-com15.p.rapidapi.com",
}


class HotelDestInput(BaseModel):
    """Input schema for hotel destination tool."""

    query: str = Field(
        description="Destination city or country to search for hotels",
        min_length=1,
        max_length=100,
    )


@register_tool
class HotelDestTool(BaseTool):
    """Get hotel destination information."""

    def __init__(self):
        self.url = (
            "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchDestination"
        )

    _args_schema = HotelDestInput

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="hotel_destination",
            description="Get destination ID, to search for hotels.",
            category="Travel",
            version="1.0.0",
            author="System",
            tags=["travel", "hotels", "destination"],
        )

    def validate_input(self, input_data: Any) -> bool:
        if isinstance(input_data, str):
            return len(input_data) > 0 and len(input_data) <= 100
        elif isinstance(input_data, dict) and "query" in input_data:
            return (
                isinstance(input_data["query"], str)
                and len(input_data["query"]) > 0
                and len(input_data["query"]) <= 100
            )
        return False

    def preprocess(self, input_data: Any) -> Any:
        if isinstance(input_data, str):
            return input_data.strip()
        elif isinstance(input_data, dict) and "query" in input_data:
            return input_data["query"].strip()
        raise ValueError("Input must be a valid destination string.")

    def _execute(self, input_data: str) -> Any:
        """Execute the API call to get hotel destination information."""
        params = {"query": input_data}
        response = requests.get(self.url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def postprocess(self, result: Any) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json

        return json.dumps(result, indent=2)


class HotelSearchInput(BaseModel):
    """Input schema for hotel search tool."""

    dest_id: str = Field(
        description="dest_id to search for hotels, obtained from hotel_destination tool",
        min_length=1,
        max_length=100,
    )
    arrival_date: str = Field(
        description="Check-in date in YYYY-MM-DD format",
    )
    departure_date: str = Field(
        description="Check-out date in YYYY-MM-DD format",
    )


@register_tool
class HotelSearchTool(BaseTool):
    """Search for hotels in a specific destination."""

    def __init__(self):
        self.url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/searchHotels"

    _args_schema = HotelSearchInput

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="hotel_search",
            description="Search for hotels in a specific destination.",
            category="Travel",
            version="1.0.0",
            author="System",
            tags=["travel", "hotels", "search"],
        )

    def validate_input(self, input_data: Any) -> bool:
        if isinstance(input_data, dict):
            return (
                "dest_id" in input_data
                and "arrival_date" in input_data
                and "departure_date" in input_data
            )
        return False

    def preprocess(self, input_data: Any) -> Any:
        if isinstance(input_data, dict):
            return {
                "dest_id": input_data["dest_id"].strip(),
                "arrival_date": input_data["arrival_date"],
                "departure_date": input_data["departure_date"],
            }
        raise ValueError("Input must be a valid hotel search request.")

    def _execute(self, input_data: dict) -> Any:
        """Execute the API call to search for hotels."""
        params = {
            "dest_id": input_data["dest_id"],
            "arrival_date": input_data["arrival_date"],
            "departure_date": input_data["departure_date"],
            "search_type": "CITY",
        }
        response = requests.get(self.url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def postprocess(self, result: Any) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json

        return json.dumps(result, indent=2)


class AttractionsNearbyInput(BaseModel):
    """Input schema for attractions nearby tool."""

    hotel_id: str = Field(
        description="Hotel ID to search for nearby attractions",
        min_length=1,
        max_length=100,
    )


@register_tool
class AttractionsTool(BaseTool):
    """Get nearby attractions for a specific hotel."""

    def __init__(self):
        self.url = "https://booking-com15.p.rapidapi.com/api/v1/hotels/getPopularAttractionNearBy"

    _args_schema = AttractionsNearbyInput

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="attractions_nearby",
            description="Get nearby attractions for a specific hotel.",
            category="Travel",
            version="1.0.0",
            author="System",
            tags=["travel", "hotels", "attractions"],
        )

    def validate_input(self, input_data: Any) -> bool:
        if isinstance(input_data, str):
            return len(input_data) > 0 and len(input_data) <= 100
        elif isinstance(input_data, dict) and "hotel_id" in input_data:
            return (
                isinstance(input_data["hotel_id"], str)
                and len(input_data["hotel_id"]) > 0
                and len(input_data["hotel_id"]) <= 100
            )
        return False

    def preprocess(self, input_data: Any) -> Any:
        if isinstance(input_data, str):
            return input_data.strip()
        elif isinstance(input_data, dict) and "hotel_id" in input_data:
            return input_data["hotel_id"].strip()
        raise ValueError("Input must be a valid hotel ID.")

    def _execute(self, input_data: str) -> Any:
        """Execute the API call to get nearby attractions."""
        params = {"hotel_id": input_data}
        response = requests.get(self.url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def postprocess(self, result: Any) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json

        return json.dumps(result, indent=2)


class CurrencyExchangeInput(BaseModel):
    """Input schema for currency exchange tool."""

    base_currency: str = Field(
        description="3-letter currency code (e.g., USD, EUR, GBP) to get exchange rates from",
        min_length=3,
        max_length=3,
    )


@register_tool
class CurrencyExchangeTool(BaseTool):
    """Get currency exchange rates from base currency"""

    def __init__(self):
        self.url = "https://booking-com15.p.rapidapi.com/api/v1/meta/getCurrency"

    _args_schema = CurrencyExchangeInput

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="currency_exchange",
            description="Get current currency exchange rates from base currency",
            category="Finance",
            version="1.0.0",
            author="System",
            tags=["travel", "currency", "finance"],
        )

    def validate_input(self, input_data: Any) -> bool:
        if isinstance(input_data, str):
            return len(input_data) == 3 and input_data.isalpha()
        elif isinstance(input_data, dict) and "base_currency" in input_data:
            currency = input_data["base_currency"]
            return len(currency) == 3 and currency.isalpha()
        return False

    def preprocess(self, input_data: Any) -> Any:
        # Handle both string input and dict input
        if isinstance(input_data, str):
            return input_data.upper()
        elif isinstance(input_data, dict) and "base_currency" in input_data:
            return input_data["base_currency"].upper()
        raise ValueError("Input must be a valid 3-letter currency code.")

    def _execute(self, input_data: str) -> Any:
        """Execute the API call to get currency exchange rates."""
        params = {"base_currency": input_data}
        response = requests.get(self.url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def postprocess(self, result: Any) -> str:
        """return raw JSON data for the LLM to format as needed."""
        import json

        return json.dumps(result, indent=2)
