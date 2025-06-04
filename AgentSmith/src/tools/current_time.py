"""Time and timezone tool for getting current time in different locations."""

from datetime import datetime
from typing import Any, Dict, Optional
import pytz
from timezonefinder import TimezoneFinder
import requests

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class CurrentTimeTool(BaseTool):
    """Current time and date tool with timezone support."""
    
    def __init__(self):
        super().__init__()
        self.tf = TimezoneFinder()
        
        # Common city to timezone mappings as fallback
        self.city_timezones = {
            # US Cities
            "new york": "America/New_York",
            "los angeles": "America/Los_Angeles",
            "chicago": "America/Chicago",
            "houston": "America/Chicago",
            "phoenix": "America/Phoenix",
            "san francisco": "America/Los_Angeles",
            "seattle": "America/Los_Angeles",
            "denver": "America/Denver",
            "boston": "America/New_York",
            "miami": "America/New_York",
            
            # International Cities
            "london": "Europe/London",
            "paris": "Europe/Paris",
            "berlin": "Europe/Berlin",
            "madrid": "Europe/Madrid",
            "rome": "Europe/Rome",
            "amsterdam": "Europe/Amsterdam",
            "moscow": "Europe/Moscow",
            "tokyo": "Asia/Tokyo",
            "beijing": "Asia/Shanghai",
            "shanghai": "Asia/Shanghai",
            "hong kong": "Asia/Hong_Kong",
            "singapore": "Asia/Singapore",
            "dubai": "Asia/Dubai",
            "mumbai": "Asia/Kolkata",
            "delhi": "Asia/Kolkata",
            "bangalore": "Asia/Kolkata",
            "sydney": "Australia/Sydney",
            "melbourne": "Australia/Melbourne",
            "toronto": "America/Toronto",
            "vancouver": "America/Vancouver",
            "mexico city": "America/Mexico_City",
            "sao paulo": "America/Sao_Paulo",
            "buenos aires": "America/Argentina/Buenos_Aires",
            "cairo": "Africa/Cairo",
            "johannesburg": "Africa/Johannesburg",
            "istanbul": "Europe/Istanbul",
            "bangkok": "Asia/Bangkok",
            "seoul": "Asia/Seoul",
            
            # Countries (as fallback)
            "india": "Asia/Kolkata",
            "japan": "Asia/Tokyo",
            "china": "Asia/Shanghai",
            "usa": "America/New_York",
            "uk": "Europe/London",
            "france": "Europe/Paris",
            "germany": "Europe/Berlin",
            "australia": "Australia/Sydney",
            "canada": "America/Toronto",
            "brazil": "America/Sao_Paulo"
        }
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="current_time",
            description="Get current date and time. Specify a location for local time (e.g., 'time in Tokyo' or 'current time in London')",
            category="time",
            version="2.0.0",
            author="System",
            tags=["time", "date", "datetime", "timezone", "world clock"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Time tool accepts any input or no input."""
        return True
    
    def preprocess(self, input_data: Any) -> str:
        """Extract location if provided."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return str(input_data).strip() if input_data else ""
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return super().run(input_data)
    
    def _get_timezone_for_location(self, location: str) -> Optional[str]:
        """Get timezone for a location."""
        location_lower = location.lower().strip()
        
        # Check direct mapping first
        if location_lower in self.city_timezones:
            return self.city_timezones[location_lower]
        
        # Check partial matches
        for city, tz in self.city_timezones.items():
            if city in location_lower or location_lower in city:
                return tz
        
        # Try to geocode the location using Nominatim (free service)
        try:
            # Use Nominatim for geocoding
            url = "https://nominatim.openstreetmap.org/search"
            params = {
                "q": location,
                "format": "json",
                "limit": 1
            }
            headers = {"User-Agent": "AI-Assistant-TimezoneApp/1.0"}
            
            response = requests.get(url, params=params, headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data:
                    lat = float(data[0]["lat"])
                    lon = float(data[0]["lon"])
                    
                    # Get timezone from coordinates
                    timezone = self.tf.timezone_at(lat=lat, lng=lon)
                    if timezone:
                        return timezone
        except:
            pass
        
        return None
    
    def _format_time_for_location(self, location: str, timezone_str: str) -> Dict[str, Any]:
        """Format time information for a specific location."""
        tz = pytz.timezone(timezone_str)
        local_time = datetime.now(tz)
        utc_time = datetime.now(pytz.UTC)
        
        # Calculate offset
        offset = local_time.strftime('%z')
        offset_hours = int(offset[:3]) if offset else 0
        offset_formatted = f"UTC{offset[:3]}:{offset[3:]}" if offset else "UTC"
        
        return {
            "location": location.title(),
            "timezone": timezone_str,
            "local_time": local_time,
            "utc_time": utc_time,
            "offset": offset_formatted,
            "date": local_time.strftime("%Y-%m-%d"),
            "time": local_time.strftime("%H:%M:%S"),
            "day_of_week": local_time.strftime("%A"),
            "is_dst": bool(local_time.dst()),
            "unix_timestamp": int(local_time.timestamp())
        }
    
    def _execute(self, location: str) -> Dict[str, Any]:
        """Get current time, optionally for a specific location."""
        if location:
            # Extract location from common phrases
            location_lower = location.lower()
            for prefix in ["time in", "current time in", "what time is it in", "time at", "time for"]:
                if location_lower.startswith(prefix):
                    location = location[len(prefix):].strip()
                    break
            
            # Get timezone for location
            timezone_str = self._get_timezone_for_location(location)
            
            if timezone_str:
                time_info = self._format_time_for_location(location, timezone_str)
                return {
                    "status": "success",
                    "type": "location_time",
                    "data": time_info
                }
            else:
                # Couldn't find timezone, return error with current UTC time
                return {
                    "status": "partial",
                    "message": f"Could not determine timezone for '{location}'",
                    "type": "utc_time",
                    "data": self._format_time_for_location("UTC", "UTC")
                }
        else:
            # No location specified, return local system time
            local_tz = datetime.now().astimezone().tzinfo
            local_tz_name = str(local_tz)
            
            return {
                "status": "success",
                "type": "local_time",
                "data": self._format_time_for_location("Local", local_tz_name)
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format time data nicely."""
        output = []
        data = result["data"]
        
        if result["status"] == "partial":
            output.append(f"⚠️ {result['message']}")
            output.append("")
        
        # Main time display
        if result["type"] == "location_time":
            output.append(f"## 🌍 Current Time in {data['location']}")
        elif result["type"] == "local_time":
            output.append("## 🕐 Current Local Time")
        else:
            output.append("## 🌐 Current UTC Time")
        
        output.append("")
        
        # Large time display
        output.append(f"# {data['time']}")
        output.append(f"**{data['day_of_week']}, {data['date']}**")
        output.append("")
        
        # Details table
        output.append("| | |")
        output.append("|---|---|")
        output.append(f"| **Timezone** | {data['timezone']} |")
        output.append(f"| **Offset** | {data['offset']} |")
        output.append(f"| **UTC Time** | {data['utc_time'].strftime('%Y-%m-%d %H:%M:%S')} |")
        
        if data.get('is_dst') is not None:
            dst_status = "Yes" if data['is_dst'] else "No"
            output.append(f"| **Daylight Saving** | {dst_status} |")
        
        output.append(f"| **Unix Timestamp** | {data['unix_timestamp']} |")
        
        # Add comparison with other major cities if showing location time
        if result["type"] == "location_time" and result["status"] == "success":
            output.append("")
            output.append("### 🌐 Time in Other Cities")
            
            # Show a few major city times
            comparison_cities = {
                "New York": "America/New_York",
                "London": "Europe/London",
                "Tokyo": "Asia/Tokyo",
                "Sydney": "Australia/Sydney"
            }
            
            # Remove the current location if it's in the comparison list
            current_city = data['location'].lower()
            comparison_cities = {k: v for k, v in comparison_cities.items() 
                               if k.lower() != current_city}
            
            for city, tz_name in list(comparison_cities.items())[:4]:
                try:
                    tz = pytz.timezone(tz_name)
                    city_time = datetime.now(tz)
                    output.append(f"**{city}**: {city_time.strftime('%H:%M')} ({city_time.strftime('%a')})")
                except:
                    pass
        
        return "\n".join(output)