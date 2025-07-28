from typing import Any
import requests
from .base import BaseTool, ToolMetadata
from .registry import register_tool
import dotenv
import os

dotenv.load_dotenv()

url = "https://booking-com15.p.rapidapi.com/api/v1/meta/getExchangeRates"

headers = {
    "x-rapidapi-key": os.environ["RAPIDAPI_KEY"],
    "x-rapidapi-host": "booking-com15.p.rapidapi.com",
}


@register_tool
class CurrencyExchangeTool(BaseTool):
    """Get currency exchange rates from base currency"""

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
        return super().validate_input(input_data)

    def preprocess(self, input_data: Any) -> Any:
        # check if input_data is a currency code (3 chars)
        if isinstance(input_data, str) and len(input_data) == 3:
            return input_data.upper()
        raise ValueError("Input must be a valid 3-letter currency code.")

    def _execute(self, input_data: str) -> Any:
        """Execute the API call to get currency exchange rates."""
        params = {"base_currency": input_data}
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def postprocess(self, result: Any) -> str:
        """return raw JSON data for the LLM to format as needed."""
        return result
