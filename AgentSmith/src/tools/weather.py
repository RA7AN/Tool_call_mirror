"""Weather tool implementation."""

import os
import random
import requests
from typing import Any

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class WeatherTool(BaseTool):
    """Weather information tool."""
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="weather",
            description="Get current weather information for any city or location. Input should be a city name.",
            category="weather",
            version="1.0.0",
            author="System",
            requires_api_key=False,  # Set to True if you have OpenWeather API
            api_key_env_var="OPENWEATHER_API_KEY",
            tags=["weather", "temperature", "forecast"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate location input."""
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Clean the location string."""
        return str(input_data).strip()
    
    def _execute(self, location: str) -> dict:
        """Get weather data."""
        # Check if we have an API key
        api_key = os.getenv(self.metadata.api_key_env_var)
        
        if api_key:
            try:
                # OpenWeatherMap API call
                url = "http://api.openweathermap.org/data/2.5/weather"
                params = {
                    "q": location,
                    "appid": api_key,
                    "units": "metric"  # Use Celsius
                }
                
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                return {
                    "location": data["name"],
                    "condition": data["weather"][0]["description"].title(),
                    "temperature": round(data["main"]["temp"]),
                    "humidity": data["main"]["humidity"],
                    "wind_speed": round(data["wind"]["speed"] * 3.6)  # Convert m/s to km/h
                }
                
            except requests.RequestException as e:
                # Fall back to simulated data if API fails
                print(f"Weather API error: {e}. Using simulated data.")
            except KeyError as e:
                # Handle unexpected API response format
                print(f"Unexpected API response format: {e}. Using simulated data.")
        
        # Simulated weather data (fallback)
        temps = list(range(15, 30))
        conditions = ["Sunny", "Partly Cloudy", "Cloudy", "Clear", "Rainy", "Foggy"]
        humidity = list(range(40, 80))
        wind_speed = list(range(5, 25))
        
        return {
            "location": location,
            "condition": random.choice(conditions),
            "temperature": random.choice(temps),
            "humidity": random.choice(humidity),
            "wind_speed": random.choice(wind_speed)
        }
    
    def postprocess(self, result: dict) -> str:
        """Format weather data nicely."""
        return (
            f"Weather in {result['location']}: {result['condition']}, "
            f"{result['temperature']}°C, "
            f"Humidity: {result['humidity']}%, "
            f"Wind: {result['wind_speed']} km/h"
        )