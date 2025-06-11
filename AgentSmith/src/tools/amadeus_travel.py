"""Comprehensive Amadeus travel tool with improved parsing."""

import os
from typing import Any, Dict, Tuple, Optional
from datetime import datetime, timedelta
from dotenv import load_dotenv
from amadeus import Client, ResponseError
import re
from pydantic import BaseModel, Field

from .base import BaseTool, ToolMetadata
from .registry import register_tool
from langchain.tools import StructuredTool


class FlightSearchInput(BaseModel):
    """Input schema for flight search."""
    origin: str = Field(description="Origin city or airport code")
    destination: str = Field(description="Destination city or airport code")
    departure_date: str = Field(
        description="Departure date in YYYY-MM-DD format",
        pattern=r"^\d{4}-\d{2}-\d{2}$"
    )


class HotelSearchInput(BaseModel):
    """Input schema for hotel search."""
    city: str = Field(description="City name for hotel search")


class AirportSearchInput(BaseModel):
    """Input schema for airport search."""
    location: str = Field(description="Location or city for airport search")


@register_tool
class AmadeusComprehensiveTool(BaseTool):
    """Comprehensive Amadeus API tool for flights, hotels, and travel information."""
    
    def __init__(self):
        super().__init__()
        
        # Force reload environment variables
        load_dotenv(override=True)
        
        self.client_id = os.getenv("AMADEUS_CLIENT_ID")
        self.client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
        self.hostname = os.getenv("AMADEUS_HOSTNAME", "test")
        
        self.amadeus = None
        self._initialized = False
        
        if self.client_id and self.client_secret:
            try:
                self.amadeus = Client(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    hostname=self.hostname
                )
                self._initialized = True
                print("[Amadeus] ✅ Initialized successfully")
            except Exception as e:
                print(f"[Amadeus] ❌ Failed to initialize: {e}")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="amadeus_travel",
            description=(
                "Search for flights, hotels, or airports using the Amadeus API.\n\n"
                "For **flights**, provide either a natural language query (e.g., 'flights from NYC to London on 2024-07-01') "
                "or a structured object with keys: `origin`, `destination`, and (optionally) `departure_date` in YYYY-MM-DD format.\n"
                "For **hotels**, use queries like 'hotels in Paris'.\n"
                "For **airports**, use queries like 'airports near Tokyo'."
            ),
            category="travel",
            version="2.1.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="AMADEUS_CLIENT_ID",
            tags=["travel", "flights", "hotels", "airports", "booking", "amadeus"]
        )
    
    @property
    def parameter_schema(self) -> dict:
        """Schema for LLMs to use structured input for robust flight search."""
        return {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["flight", "hotel", "airport"],
                    "description": "Type of search: 'flight', 'hotel', or 'airport'."
                },
                "origin": {
                    "type": "string",
                    "description": "Origin city or airport (for flights)."
                },
                "destination": {
                    "type": "string",
                    "description": "Destination city or airport (for flights)."
                },
                "departure_date": {
                    "type": "string",
                    "pattern": r"^\d{4}-\d{2}-\d{2}$",
                    "description": "Departure date in YYYY-MM-DD format (for flights)."
                },
                "city": {
                    "type": "string",
                    "description": "City name for hotel search."
                },
                "location": {
                    "type": "string",
                    "description": "Location or city for airport search."
                }
            },
            "required": [],
            "oneOf": [
                {"required": ["type", "origin", "destination", "departure_date"], "properties": {"type": {"const": "flight"}}},
                {"required": ["type", "city"], "properties": {"type": {"const": "hotel"}}},
                {"required": ["type", "location"], "properties": {"type": {"const": "airport"}}}
            ]
        }
    
    @property
    def llm_instructions(self) -> str:
        """Instructions for LLMs to use this tool robustly."""
        return (
            "To search for flights, use the structured input format:\n"
            "{\n"
            '  "type": "flight",\n'
            '  "origin": "<origin city or airport>",\n'
            '  "destination": "<destination city or airport>",\n'
            '  "departure_date": "<YYYY-MM-DD>"\n'
            "}\n"
            "For hotels, use:\n"
            "{\n"
            '  "type": "hotel",\n'
            '  "city": "<city name>"\n'
            "}\n"
            "For airports, use:\n"
            "{\n"
            '  "type": "airport",\n'
            '  "location": "<city or location>"\n'
            "}\n"
            "Always prefer structured input for robust results. The `departure_date` for flights must be in the future and in YYYY-MM-DD format."
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format for both string and structured dict."""
        if not self._initialized:
            return False
            
        if isinstance(input_data, dict):
            # Accept structured input for flights, hotels, airports
            if "type" in input_data:
                t = input_data["type"]
                if t == "flight":
                    return all(k in input_data for k in ("origin", "destination", "departure_date"))
                if t == "hotel":
                    return "city" in input_data
                if t == "airport":
                    return "location" in input_data
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Extract the query, or pass through structured dict."""
        if isinstance(input_data, dict):
            if "type" in input_data:
                # Pass through for structured input
                return input_data
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return str(input_data).strip()
    
    def run(self, input_data: Any) -> str:
        """Override run to handle both structured and natural language input."""
        if isinstance(input_data, dict) and "type" in input_data:
            # Structured input
            t = input_data["type"]
            if t == "flight":
                flight_params = {
                    "origin": input_data.get("origin", ""),
                    "destination": input_data.get("destination", ""),
                    "departure_date": input_data.get("departure_date", None)
                }
                if not (flight_params["origin"] and flight_params["destination"] and flight_params["departure_date"]):
                    return self.postprocess({
                        "status": "error",
                        "message": "Missing required fields for flight search. Provide origin, destination, and departure_date."
                    })
                result = self._search_flights(
                    flight_params["origin"],
                    flight_params["destination"],
                    flight_params["departure_date"]
                )
                return self.postprocess({
                    "status": "success",
                    "type": "flight",
                    "data": result
                })
            elif t == "hotel":
                city = input_data.get("city", "")
                if not city:
                    return self.postprocess({
                        "status": "error",
                        "message": "Missing city for hotel search."
                    })
                result = self._search_hotels(city)
                return self.postprocess({
                    "status": "success",
                    "type": "hotel",
                    "data": result
                })
            elif t == "airport":
                location = input_data.get("location", "")
                if not location:
                    return self.postprocess({
                        "status": "error",
                        "message": "Missing location for airport search."
                    })
                result = self._search_airports(location)
                return self.postprocess({
                    "status": "success",
                    "type": "airport",
                    "data": result
                })
        # Fallback to original logic for string queries
        if isinstance(input_data, dict) and "__arg1" in input_data:
            input_data = input_data["__arg1"]
        return super().run(input_data)
    
    def _get_airport_code(self, city_name: str) -> Tuple[str, str]:
        """Get the best airport code for a city name."""
        try:
            # Clean city name
            city_name = city_name.strip().lower()
            
            # Common airport codes mapping
            airport_map = {
                "paris": "CDG",
                "rome": "FCO",
                "london": "LHR",
                "new york": "JFK",
                "nyc": "JFK",
                "los angeles": "LAX",
                "tokyo": "NRT",
                "dubai": "DXB",
                "singapore": "SIN",
                "hong kong": "HKG",
                "bangkok": "BKK",
                "mumbai": "BOM",
                "delhi": "DEL",
                "hyderabad": "HYD",
                "bangalore": "BLR",
                "san francisco": "SFO",
                "chicago": "ORD",
                "miami": "MIA",
                "boston": "BOS",
                "seattle": "SEA",
                "amsterdam": "AMS",
                "frankfurt": "FRA",
                "madrid": "MAD",
                "barcelona": "BCN"
            }
            
            # Check if we have a direct mapping
            if city_name in airport_map:
                return airport_map[city_name], city_name.title()
            
            # Otherwise, search using API
            response = self.amadeus.reference_data.locations.get(
                keyword=city_name,
                subType='CITY,AIRPORT'
            )
            
            if response.data:
                # Prefer airports over cities
                for loc in response.data:
                    if loc.get('subType') == 'AIRPORT':
                        return loc['iataCode'], loc['name']
                
                # Fall back to first result
                return response.data[0]['iataCode'], response.data[0]['name']
            
            # If all else fails, return uppercase of first 3 letters
            return city_name[:3].upper(), city_name.title()
            
        except Exception as e:
            print(f"[Amadeus] Error getting airport code for {city_name}: {e}")
            return city_name[:3].upper(), city_name.title()
    
    def _parse_flight_query(self, query: str) -> Dict[str, Any]:
        """Improved flight query parsing."""
        query_lower = query.lower()
        result = {
            "origin": "",
            "destination": "",
            "departure_date": None,
            "return_date": None
        }
        
        # First, extract date(s) from the query
        # Look for YYYY-MM-DD format
        date_pattern = r'\d{4}-\d{2}-\d{2}'
        dates = re.findall(date_pattern, query)
        if dates:
            result["departure_date"] = dates[0]
            if len(dates) > 1:
                result["return_date"] = dates[1]
            # Remove dates from query for easier parsing
            for date in dates:
                query_lower = query_lower.replace(date, "")
        
        # Look for date keywords
        if "tomorrow" in query_lower:
            result["departure_date"] = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            query_lower = query_lower.replace("tomorrow", "")
        elif "next week" in query_lower:
            result["departure_date"] = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
            query_lower = query_lower.replace("next week", "")
        
        # Remove common words that might interfere
        query_lower = query_lower.replace(" on ", " ")
        query_lower = query_lower.replace(" departing ", " ")
        query_lower = query_lower.replace(" leaving ", " ")
        
        # Parse origin and destination
        # Try different patterns
        patterns = [
            (r"from\s+(.+?)\s+to\s+(.+?)(?:\s|$)", 1, 2),
            (r"(.+?)\s+to\s+(.+?)(?:\s|$)", 1, 2),
            (r"between\s+(.+?)\s+and\s+(.+?)(?:\s|$)", 1, 2)
        ]
        
        for pattern, origin_group, dest_group in patterns:
            match = re.search(pattern, query_lower.strip())
            if match:
                result["origin"] = match.group(origin_group).strip()
                result["destination"] = match.group(dest_group).strip()
                break
        
        # Clean up extracted cities
        for key in ["origin", "destination"]:
            if result[key]:
                # Remove trailing words like "airport", "city", etc.
                result[key] = re.sub(r'\s*(airport|city|international|intl).*$', '', result[key])
                result[key] = result[key].strip()
        
        # If no date specified, default to next week
        if not result["departure_date"]:
            result["departure_date"] = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        
        return result
    
    def _search_flights(self, origin: str, destination: str, departure_date: str = None) -> Dict[str, Any]:
        """Search for flight offers with better error handling."""
        try:
            # Get airport codes
            origin_code, origin_name = self._get_airport_code(origin)
            dest_code, dest_name = self._get_airport_code(destination)
            
            print(f"[Amadeus] Searching flights: {origin} ({origin_code}) → {destination} ({dest_code}) on {departure_date}")
            
            # Search for flights
            response = self.amadeus.shopping.flight_offers_search.get(
                originLocationCode=origin_code,
                destinationLocationCode=dest_code,
                departureDate=departure_date,
                adults=1,
                max=5,
                currencyCode="USD"
            )
            
            flights = []
            for offer in response.data:
                flight_info = self._parse_flight_offer(offer)
                flights.append(flight_info)
            
            return {
                "success": True,
                "origin": f"{origin_name} ({origin_code})",
                "destination": f"{dest_name} ({dest_code})",
                "departure_date": departure_date,
                "flights": flights
            }
            
        except ResponseError as e:
            error_msg = str(e)
            if "PAST_DATE" in error_msg:
                return {
                    "success": False,
                    "error": "Cannot search for flights in the past. Please use a future date."
                }
            elif "INVALID" in error_msg:
                return {
                    "success": False,
                    "error": f"Invalid search parameters. Please check city names and date format (YYYY-MM-DD)."
                }
            else:
                return {
                    "success": False,
                    "error": f"Flight search error: {error_msg}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error searching flights: {str(e)}"
            }
    
    def _parse_flight_offer(self, offer: Dict) -> Dict[str, Any]:
        """Parse flight offer details."""
        try:
            itinerary = offer['itineraries'][0]
            segments = itinerary['segments']
            first_segment = segments[0]
            last_segment = segments[-1]
            
            # Get airline names
            airlines = list(set(seg['carrierCode'] for seg in segments))
            
            # Parse duration
            duration = itinerary.get('duration', 'N/A')
            if duration.startswith('PT'):
                duration = duration[2:].replace('H', 'h ').replace('M', 'm')
            
            # Parse times
            departure_time = first_segment['departure']['at']
            arrival_time = last_segment['arrival']['at']
            
            # Format times nicely
            try:
                dep_dt = datetime.fromisoformat(departure_time.replace('T', ' '))
                arr_dt = datetime.fromisoformat(arrival_time.replace('T', ' '))
                departure_time = dep_dt.strftime("%Y-%m-%d %H:%M")
                arrival_time = arr_dt.strftime("%Y-%m-%d %H:%M")
            except:
                pass
            
            return {
                "airlines": ', '.join(airlines),
                "departure": {
                    "airport": first_segment['departure']['iataCode'],
                    "time": departure_time,
                    "terminal": first_segment['departure'].get('terminal', '')
                },
                "arrival": {
                    "airport": last_segment['arrival']['iataCode'],
                    "time": arrival_time,
                    "terminal": last_segment['arrival'].get('terminal', '')
                },
                "duration": duration,
                "stops": len(segments) - 1,
                "price": {
                    "total": offer['price']['total'],
                    "currency": offer['price'].get('currency', 'USD')
                },
                "cabin": segments[0].get('cabin', 'ECONOMY')
            }
        except Exception as e:
            print(f"[Amadeus] Error parsing flight offer: {e}")
            return {
                "airlines": "Unknown",
                "departure": {"airport": "N/A", "time": "N/A"},
                "arrival": {"airport": "N/A", "time": "N/A"},
                "duration": "N/A",
                "stops": 0,
                "price": {"total": "N/A", "currency": "N/A"},
                "cabin": "N/A"
            }
    
    def _search_hotels(self, city: str) -> Dict[str, Any]:
        """Search for hotels in a city."""
        try:
            # Get city code
            city_code, city_name = self._get_airport_code(city)
            
            print(f"[Amadeus] Searching hotels in {city} ({city_code})")
            
            # For hotels, we need actual city codes, not airport codes
            # Some mappings
            city_code_map = {
                "CDG": "PAR", "ORY": "PAR", "LHR": "LON", "LGW": "LON",
                "JFK": "NYC", "EWR": "NYC", "LGA": "NYC"
            }
            
            if city_code in city_code_map:
                city_code = city_code_map[city_code]
            
            # Search for hotels
            response = self.amadeus.reference_data.locations.hotels.by_city.get(
                cityCode=city_code
            )
            
            hotels = []
            for hotel in response.data[:20]:
                hotel_info = {
                    "name": hotel.get('name', 'Unknown Hotel'),
                    "id": hotel.get('hotelId', ''),
                    "chain": hotel.get('chainCode', ''),
                    "address": ', '.join(hotel.get('address', {}).get('lines', [])),
                    "distance": hotel.get('distance', {})
                }
                hotels.append(hotel_info)
            
            return {
                "success": True,
                "city": f"{city_name} ({city_code})",
                "total": len(response.data),
                "hotels": hotels
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Hotel search error: {str(e)}",
                "city": city
            }
    
    def _search_airports(self, location: str) -> Dict[str, Any]:
        """Search for airports."""
        try:
            response = self.amadeus.reference_data.locations.get(
                keyword=location,
                subType='AIRPORT'
            )
            
            airports = []
            for loc in response.data:
                airports.append({
                    "code": loc.get('iataCode', ''),
                    "name": loc.get('name', ''),
                    "city": loc.get('address', {}).get('cityName', ''),
                    "country": loc.get('address', {}).get('countryName', '')
                })
            
            return {
                "success": True,
                "location": location,
                "airports": airports
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "location": location
            }
    
    def _execute(self, query: str) -> Dict[str, Any]:
        """Execute travel query with improved routing."""
        if not self._initialized:
            return {
                "status": "error",
                "message": "Amadeus API not initialized. Check your credentials."
            }
        
        query_lower = query.lower()
        
        # Determine query type
        if any(word in query_lower for word in ["flight", "fly", "flights"]):
            # Parse flight query
            flight_params = self._parse_flight_query(query)
            print(f"[Amadeus] Parsed flight params: {flight_params}")
            
            if flight_params["origin"] and flight_params["destination"]:
                result = self._search_flights(
                    flight_params["origin"],
                    flight_params["destination"],
                    flight_params["departure_date"]
                )
                return {
                    "status": "success",
                    "type": "flight",
                    "data": result
                }
            else:
                return {
                    "status": "error",
                    "message": "Could not parse flight search. Please use format: 'flights from [origin] to [destination]'"
                }
        
        elif any(word in query_lower for word in ["hotel", "hotels", "accommodation"]):
            # Extract city for hotel search
            city_match = re.search(r'hotels?\s+in\s+([a-zA-Z\s]+)', query_lower)
            if city_match:
                city = city_match.group(1).strip()
            else:
                # Try to extract any city name after "hotel"
                parts = query_lower.split()
                if "hotel" in parts or "hotels" in parts:
                    idx = parts.index("hotel") if "hotel" in parts else parts.index("hotels")
                    if idx + 1 < len(parts):
                        city = " ".join(parts[idx + 1:])
                    else:
                        return {
                            "status": "error",
                            "message": "Please specify a city. Example: 'hotels in Paris'"
                        }
                else:
                    city = query
            
            result = self._search_hotels(city)
            return {
                "status": "success",
                "type": "hotel",
                "data": result
            }
        
        elif any(word in query_lower for word in ["airport", "airports"]):
            # Extract location for airport search
            location = query_lower
            for word in ["airports", "airport", "near", "in", "at"]:
                location = location.replace(word, " ")
            location = " ".join(location.split()).strip()
            
            result = self._search_airports(location)
            return {
                "status": "success",
                "type": "airport",
                "data": result
            }
        
        else:
            # Default message for unclear queries
            return {
                "status": "error",
                "message": "Please specify what you're looking for:\n- Flights: 'flights from [city] to [city]'\n- Hotels: 'hotels in [city]'\n- Airports: 'airports near [city]'"
            }
    
    def postprocess(self, result: Dict[str, Any], as_markdown: bool = False) -> Any:
        """
        Return results as structured data (dict/JSON) by default.
        If as_markdown=True, returns a Markdown-formatted string for UI display.
        """
        if not as_markdown:
            # Return the raw result for LLMs to reason over
            return result

        # --- Markdown formatting for UI (unchanged logic) ---
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        output = []
        data = result["data"]
        
        if result["type"] == "flight":
            if data["success"]:
                output.append(f"# ✈️ Flight Search Results\n")
                output.append(f"## {data['origin']} → {data['destination']}")
                output.append(f"**Date:** {data['departure_date']}\n")
                output.append("---\n")
                if data["flights"]:
                    output.append(f"### 🎫 Found {len(data['flights'])} flights\n")
                    for i, flight in enumerate(data["flights"], 1):
                        output.append(f"### Option {i}: {flight['airlines']}")
                        output.append(f"# 💵 {flight['price']['currency']} {flight['price']['total']}\n")
                        output.append("| | |")
                        output.append("|---|---|")
                        output.append(f"| **Departure** | 🛫 `{flight['departure']['time']}` from **{flight['departure']['airport']}** |")
                        output.append(f"| **Arrival** | 🛬 `{flight['arrival']['time']}` at **{flight['arrival']['airport']}** |")
                        output.append(f"| **Duration** | ⏱️ {flight['duration']} |")
                        output.append(f"| **Stops** | {self._format_stops(flight['stops'])} |")
                        output.append(f"| **Class** | {flight['cabin']} |")
                        output.append("\n---\n")
                else:
                    output.append("### ℹ️ No flights found\n")
                    output.append("**Tips for finding flights:**")
                    output.append("- The test environment has limited flight data")
                    output.append("- Try popular routes (e.g., LON-NYC, PAR-LON)")
                    output.append("- Use dates within the next 3-6 months")
                    output.append("- Check that your departure date is in the future")
            else:
                output.append(f"### ❌ Flight Search Error\n")
                output.append(f"{data.get('error', 'Unable to search flights')}")
        
        elif result["type"] == "hotel":
            if data["success"]:
                output.append(f"# 🏨 Hotels in {data['city']}\n")
                output.append(f"**Total Results:** {data['total']} hotels found\n")
                output.append("---\n")
                if data["hotels"]:
                    for i, hotel in enumerate(data["hotels"][:10], 1):
                        output.append(f"### {i}. {hotel['name']}")
                        details = []
                        if hotel['chain']:
                            details.append(f"**Chain:** {hotel['chain']}")
                        if hotel['address']:
                            details.append(f"**📍 Address:** {hotel['address']}")
                        if details:
                            output.append("\n".join(details))
                        output.append("\n")
                else:
                    output.append("### ℹ️ No hotels found")
            else:
                output.append(f"### ❌ Hotel Search Error\n")
                output.append(f"{data.get('error', 'Unable to search hotels')}")
        
        elif result["type"] == "airport":
            if data["success"]:
                output.append(f"# 🛩️ Airports near {data['location']}\n")
                output.append("---\n")
                if data["airports"]:
                    output.append("| Code | Airport Name | Location |")
                    output.append("|------|--------------|----------|")
                    for airport in data["airports"]:
                        city_country = []
                        if airport['city']:
                            city_country.append(airport['city'])
                        if airport['country']:
                            city_country.append(airport['country'])
                        location = ", ".join(city_country) if city_country else "N/A"
                        output.append(f"| **{airport['code']}** | {airport['name']} | {location} |")
                    output.append("")
                else:
                    output.append("### ℹ️ No airports found")
            else:
                output.append(f"### ❌ Airport Search Error\n")
                output.append(f"{data.get('error', 'Unable to search airports')}")
        
        output.append("\n---")
        output.append("*🔍 Data from Amadeus Travel API (Test Environment)*")
        return "\n".join(output)

    def _format_stops(self, stops: int) -> str:
        """Format stops information."""
        if stops == 0:
            return "✅ Direct"
        elif stops == 1:
            return "🔄 1 Stop"
        else:
            return f"🔄 {stops} Stops"

# Create structured tools for each search type
amadeus_flight_search = StructuredTool.from_function(
    func=lambda origin, destination, departure_date: AmadeusComprehensiveTool()._search_flights(origin, destination, departure_date),
    name="amadeus_flight_search",
    description="Search for flights using origin, destination, and departure date.",
    args_schema=FlightSearchInput
)

amadeus_hotel_search = StructuredTool.from_function(
    func=lambda city: AmadeusComprehensiveTool()._search_hotels(city),
    name="amadeus_hotel_search",
    description="Search for hotels in a specific city.",
    args_schema=HotelSearchInput
)

amadeus_airport_search = StructuredTool.from_function(
    func=lambda location: AmadeusComprehensiveTool()._search_airports(location),
    name="amadeus_airport_search",
    description="Search for airports near a location.",
    args_schema=AirportSearchInput
)