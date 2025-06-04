"""Google Places tool for location-based searches with photos and distance calculation."""

import os
from typing import Any, Optional, List, Union, Dict
import json
import googlemaps
from datetime import datetime

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class GooglePlacesTool(BaseTool):
    """Search for places, businesses, and location information using Google Places."""
    
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("GOOGLE_PLACES_API_KEY")
        self.gmaps = None
        if self.api_key:
            self.gmaps = googlemaps.Client(key=self.api_key)
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="google_places",
            description="Search for places and businesses using text queries. Get details, reviews, photos, and calculate distances. Format: 'search_type | query | location'. \n\nSearch Types:\n- 'search' or ANY_TERM: General text search (e.g., 'search | restaurants | New York' or 'cycling routes | Bangalore')\n- 'details': Get full info for a place\n- 'reviews': Get user reviews\n- 'photos': Get place images\n- 'distance': Calculate travel distance/time between two places\n\nExamples:\n- 'search | coffee shops | Times Square'\n- 'cycling routes | Bangalore'\n- 'parks | Hyderabad'\n- 'details | Central Park New York'\n- 'distance | Times Square | Central Park'",
            category="location",
            version="1.3.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="GOOGLE_PLACES_API_KEY",
            tags=["places", "location", "business", "restaurant", "maps", "google", "search", "reviews", "photos", "distance", "text-search"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        # Handle both string and dict inputs from LangChain
        if isinstance(input_data, dict):
            # Extract the actual input from LangChain's format
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
            elif "input" in input_data:
                input_data = input_data["input"]
            else:
                # Try to get the first value if it's a simple dict
                values = list(input_data.values())
                if values:
                    input_data = values[0]
        
        if not isinstance(input_data, str):
            return False
        parts = input_data.split('|')
        return len(parts) >= 2
    
    def preprocess(self, input_data: Any) -> dict:
        """Parse the input."""
        # Handle both string and dict inputs from LangChain
        if isinstance(input_data, dict):
            # Extract the actual input from LangChain's format
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
            elif "input" in input_data:
                input_data = input_data["input"]
            else:
                # Try to get the first value if it's a simple dict
                values = list(input_data.values())
                if values:
                    input_data = values[0]
        
        parts = [p.strip() for p in str(input_data).split('|')]
        
        search_type = parts[0].lower() if parts else "search"
        query = parts[1] if len(parts) > 1 else ""
        location = parts[2] if len(parts) > 2 else None
        
        return {
            "search_type": search_type,
            "query": query,
            "location": location
        }
    
    def run(self, input_data: Union[str, Dict[str, Any]]) -> str:
        """Override run to handle LangChain's argument format."""
        # Handle LangChain's dict format
        if isinstance(input_data, dict):
            # Extract the actual input
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
            elif "input" in input_data:
                input_data = input_data["input"]
            else:
                # Try to get the first value
                values = list(input_data.values())
                if values:
                    input_data = values[0]
        
        # Now call the parent's run method with the extracted string
        return super().run(input_data)
    
    def _get_place_photos(self, place_id: str, max_photos: int = 3) -> List[str]:
        """Get photo URLs for a place."""
        try:
            place = self.gmaps.place(place_id, fields=['photos'])
            photos = []
            
            photo_refs = place.get('result', {}).get('photos', [])[:max_photos]
            for photo in photo_refs:
                photo_ref = photo.get('photo_reference')
                if photo_ref:
                    # Generate photo URL with API key
                    url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=800&photoreference={photo_ref}&key={self.api_key}"
                    photos.append(url)
            
            return photos
        except Exception:
            return []
    
    def _calculate_distance(self, origin: str, destination: str) -> dict:
        """Calculate distance and duration between two places."""
        try:
            result = self.gmaps.distance_matrix(
                origins=[origin],
                destinations=[destination],
                mode="driving",
                units="metric"
            )
            
            if result['status'] == 'OK' and result['rows'][0]['elements'][0]['status'] == 'OK':
                element = result['rows'][0]['elements'][0]
                return {
                    "distance": element['distance']['text'],
                    "distance_value": element['distance']['value'],  # in meters
                    "duration": element['duration']['text'],
                    "duration_value": element['duration']['value'],  # in seconds
                    "origin": result['origin_addresses'][0],
                    "destination": result['destination_addresses'][0]
                }
            else:
                return None
        except Exception as e:
            print(f"[GooglePlacesTool] Distance calculation error: {e}")
            return None
    
    def _execute(self, search_data: dict) -> dict:
        """Execute Google Places search."""
        if not self.gmaps:
            return {
                "status": "error",
                "message": "Google Places API key not configured. Please set GOOGLE_PLACES_API_KEY in .env file"
            }
        
        try:
            search_type = search_data["search_type"]
            query = search_data["query"]
            location = search_data["location"]
            
            # Debug output
            print(f"[GooglePlacesTool] Executing: type={search_type}, query={query}, location={location}")
            
            if search_type in ["nearby", "search"]:
                # Use text-based search like the working test
                if location:
                    # Combine query with location for text search
                    full_query = f"{query} {location}"
                else:
                    full_query = query
                
                # Use simple text search instead of nearby search
                results = self.gmaps.places(query=full_query)
                
                places = []
                for place in results.get('results', [])[:5]:  # Top 5 results
                    place_info = {
                        "name": place.get('name'),
                        "address": place.get('vicinity', place.get('formatted_address', 'N/A')),
                        "rating": place.get('rating', 'N/A'),
                        "user_ratings": place.get('user_ratings_total', 0),
                        "price_level": self._get_price_level(place.get('price_level')),
                        "open_now": self._get_open_status(place),
                        "types": place.get('types', [])[:3],
                        "place_id": place.get('place_id'),
                        "photos": self._get_place_photos(place.get('place_id'))[:1]  # Get 1 photo for search results
                    }
                    places.append(place_info)
                
                return {
                    "status": "success",
                    "search_type": "search",
                    "query": query,
                    "location": location or "Not specified",
                    "results_count": len(places),
                    "places": places
                }
            
            elif search_type == "details":
                # Get detailed information about a specific place
                search_results = self.gmaps.places(query=query)
                if search_results['results']:
                    place_id = search_results['results'][0]['place_id']
                    
                    # Get detailed info
                    details = self.gmaps.place(
                        place_id=place_id,
                        fields=['name', 'formatted_address', 'formatted_phone_number', 
                               'opening_hours', 'website', 'rating', 'reviews', 
                               'price_level', 'types', 'url', 'geometry']
                    )
                    
                    place = details.get('result', {})
                    photos = self._get_place_photos(place_id, max_photos=3)
                    
                    return {
                        "status": "success",
                        "search_type": "details",
                        "place": {
                            "name": place.get('name'),
                            "address": place.get('formatted_address'),
                            "phone": place.get('formatted_phone_number', 'N/A'),
                            "website": place.get('website', 'N/A'),
                            "rating": place.get('rating', 'N/A'),
                            "price_level": self._get_price_level(place.get('price_level')),
                            "hours": self._format_hours(place.get('opening_hours', {})),
                            "google_maps_url": place.get('url'),
                            "types": place.get('types', [])[:5],
                            "photos": photos,
                            "coordinates": {
                                "lat": place.get('geometry', {}).get('location', {}).get('lat'),
                                "lng": place.get('geometry', {}).get('location', {}).get('lng')
                            }
                        }
                    }
                else:
                    return {
                        "status": "error",
                        "message": f"No place found for: {query}"
                    }
            
            elif search_type == "reviews":
                # Get reviews for a place
                search_results = self.gmaps.places(query=query)
                if search_results['results']:
                    place_id = search_results['results'][0]['place_id']
                    place_name = search_results['results'][0]['name']
                    
                    # Get place with reviews
                    details = self.gmaps.place(place_id=place_id, fields=['reviews', 'rating'])
                    reviews = details.get('result', {}).get('reviews', [])[:3]  # Top 3 reviews
                    
                    formatted_reviews = []
                    for review in reviews:
                        formatted_reviews.append({
                            "author": review.get('author_name'),
                            "rating": review.get('rating'),
                            "text": review.get('text', '')[:200] + "...",
                            "time": review.get('relative_time_description')
                        })
                    
                    return {
                        "status": "success",
                        "search_type": "reviews",
                        "place": place_name,
                        "overall_rating": details.get('result', {}).get('rating', 'N/A'),
                        "reviews": formatted_reviews
                    }
                else:
                    return {
                        "status": "error",
                        "message": f"No place found for: {query}"
                    }
            
            elif search_type == "photos":
                # Get photos for a place
                search_results = self.gmaps.places(query=query)
                if search_results['results']:
                    place_id = search_results['results'][0]['place_id']
                    place_name = search_results['results'][0]['name']
                    
                    photos = self._get_place_photos(place_id, max_photos=5)
                    
                    return {
                        "status": "success",
                        "search_type": "photos",
                        "place": place_name,
                        "photos": photos,
                        "photo_count": len(photos)
                    }
                else:
                    return {
                        "status": "error",
                        "message": f"No place found for: {query}"
                    }
            
            elif search_type == "distance":
                # Calculate distance between two places (working in test)
                if not location:
                    return {
                        "status": "error",
                        "message": "Distance calculation requires both origin and destination. Format: 'distance | origin | destination'"
                    }
                
                print(f"[GooglePlacesTool] Calculating distance from '{query}' to '{location}'")
                distance_info = self._calculate_distance(query, location)
                
                if distance_info:
                    return {
                        "status": "success",
                        "search_type": "distance",
                        "distance_info": distance_info
                    }
                else:
                    return {
                        "status": "error",
                        "message": "Could not calculate distance between the specified locations"
                    }
            
            else:
                # Treat any unknown search type as a general search
                print(f"[GooglePlacesTool] Unknown search type '{search_type}', treating as general search")
                
                if location:
                    # If search_type is actually a category, use it as part of the query
                    full_query = f"{search_type} {query} {location}"
                else:
                    full_query = f"{search_type} {query}"
                
                # Use simple text search
                results = self.gmaps.places(query=full_query)
                
                places = []
                for place in results.get('results', [])[:5]:  # Top 5 results
                    place_info = {
                        "name": place.get('name'),
                        "address": place.get('vicinity', place.get('formatted_address', 'N/A')),
                        "rating": place.get('rating', 'N/A'),
                        "user_ratings": place.get('user_ratings_total', 0),
                        "price_level": self._get_price_level(place.get('price_level')),
                        "open_now": self._get_open_status(place),
                        "types": place.get('types', [])[:3],
                        "place_id": place.get('place_id'),
                        "photos": self._get_place_photos(place.get('place_id'))[:1]
                    }
                    places.append(place_info)
                
                return {
                    "status": "success",
                    "search_type": "search",
                    "query": f"{search_type} {query}",
                    "location": location or "Not specified",
                    "results_count": len(places),
                    "places": places
                }
                
        except googlemaps.exceptions.ApiError as e:
            return {
                "status": "error",
                "message": f"Google Places API error: {str(e)}"
            }
        except Exception as e:
            print(f"[GooglePlacesTool] Error in _execute: {e}")
            import traceback
            traceback.print_exc()
            return {
                "status": "error", 
                "message": f"Error: {str(e)}"
            }
    
    def _get_price_level(self, level: Optional[int]) -> str:
        """Convert price level to symbols."""
        if level is None:
            return "N/A"
        return "$" * level
    
    def _get_open_status(self, place: dict) -> str:
        """Get open/closed status."""
        opening_hours = place.get('opening_hours', {})
        if 'open_now' in opening_hours:
            return "Open" if opening_hours['open_now'] else "Closed"
        return "Hours not available"
    
    def _format_hours(self, hours: dict) -> str:
        """Format opening hours."""
        if 'weekday_text' in hours:
            # Return today's hours
            today = datetime.now().weekday()
            weekday_text = hours['weekday_text']
            if today < len(weekday_text):
                return weekday_text[today]
        return "Hours not available"
    
    def postprocess(self, result: dict) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        output = []
        
        if result["search_type"] in ["nearby", "search"]:
            output.append(f"📍 Found {result['results_count']} places for '{result['query']}'")
            if result["location"] != "Not specified":
                output.append(f"Near: {result['location']}")
            output.append("")
            
            for i, place in enumerate(result["places"], 1):
                output.append(f"{i}. {place['name']}")
                output.append(f"   📍 {place['address']}")
                if place['rating'] != 'N/A':
                    output.append(f"   ⭐ {place['rating']} ({place['user_ratings']} reviews)")
                if place['price_level'] != 'N/A':
                    output.append(f"   💰 {place['price_level']}")
                output.append(f"   🕒 {place['open_now']}")
                if place['types']:
                    output.append(f"   🏷️ {', '.join(place['types'][:2])}")
                if place['photos']:
                    output.append(f"   📸 Photo: {place['photos'][0]}")
                output.append("")
        
        elif result["search_type"] == "details":
            place = result["place"]
            output.append(f"📍 {place['name']}")
            output.append(f"Address: {place['address']}")
            output.append(f"Phone: {place['phone']}")
            output.append(f"Website: {place['website']}")
            if place['rating'] != 'N/A':
                output.append(f"Rating: ⭐ {place['rating']}")
            if place['price_level'] != 'N/A':
                output.append(f"Price: {place['price_level']}")
            output.append(f"Hours: {place['hours']}")
            output.append(f"Google Maps: {place['google_maps_url']}")
            if place['coordinates']['lat'] and place['coordinates']['lng']:
                output.append(f"Coordinates: {place['coordinates']['lat']}, {place['coordinates']['lng']}")
            if place['photos']:
                output.append(f"\n📸 Photos ({len(place['photos'])}): ")
                for idx, photo_url in enumerate(place['photos'], 1):
                    output.append(f"   Photo {idx}: {photo_url}")
        
        elif result["search_type"] == "reviews":
            output.append(f"📍 Reviews for {result['place']}")
            output.append(f"Overall Rating: ⭐ {result['overall_rating']}")
            output.append("")
            
            for review in result["reviews"]:
                output.append(f"👤 {review['author']} - ⭐ {review['rating']}")
                output.append(f"   \"{review['text']}\"")
                output.append(f"   📅 {review['time']}")
                output.append("")
        
        elif result["search_type"] == "photos":
            output.append(f"📸 Photos for {result['place']} ({result['photo_count']} photos)")
            output.append("")
            for idx, photo_url in enumerate(result['photos'], 1):
                output.append(f"Photo {idx}: {photo_url}")
        
        elif result["search_type"] == "distance":
            info = result["distance_info"]
            output.append("🚗 Distance Calculation:")
            output.append(f"From: {info['origin']}")
            output.append(f"To: {info['destination']}")
            output.append(f"Distance: {info['distance']} ({info['distance_value']} meters)")
            output.append(f"Duration: {info['duration']} ({info['duration_value']} seconds)")
        
        return "\n".join(output)