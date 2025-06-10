"""The Movie Database (TMDB) tool for movie and TV show information."""

import os
import requests
from typing import Any, Dict, List, Optional
from datetime import datetime
from urllib.parse import quote
from dotenv import load_dotenv
from langchain.tools import StructuredTool

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class TMDBMoviesTool(BaseTool):
    """Movie and TV show information tool using TMDB API."""
    
    def __init__(self):
        super().__init__()
        
        # Load environment variables
        load_dotenv(override=True)
        
        self.api_key = os.getenv("TMDB_API_KEY")
        self.base_url = "https://api.themoviedb.org/3"
        self.image_base_url = "https://image.tmdb.org/t/p/"
        self._initialized = False
        
        if self.api_key:
            self._initialized = True
            print("[TMDB] ✅ Initialized successfully")
        else:
            print("[TMDB] ❌ No API key found")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="tmdb_movies",
            description="Search movies, TV shows, get details, trending content. Format: 'action | query'. Actions: search, movie, show, trending, popular, person",
            category="entertainment",
            version="1.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="TMDB_API_KEY",
            tags=["movies", "tv", "entertainment", "actors", "tmdb", "films", "shows"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        # Accept any non-empty input
        return bool(str(input_data).strip())
    
    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input with better handling for multiple arguments."""
        # Convert input to string first
        input_str = self._convert_to_string(input_data)
        
        # Check if it's a structured command
        if '|' in input_str:
            parts = [p.strip() for p in input_str.split('|', 1)]
            action = parts[0].lower()
            query = parts[1] if len(parts) > 1 else ""
        else:
            # Natural language parsing
            input_lower = input_str.lower()
            
            # Handle special cases
            if "movie trending" in input_lower or "trending movie" in input_lower:
                action = "trending"
                query = "movie"
            elif "show trending" in input_lower or "trending show" in input_lower or "trending tv" in input_lower:
                action = "trending"
                query = "tv"
            elif any(word in input_lower for word in ["trending", "popular now", "hot"]):
                action = "trending"
                query = "all"
            elif any(word in input_lower for word in ["popular", "top rated", "best"]):
                action = "popular"
                query = input_str
            elif any(word in input_lower for word in ["movie details", "about movie"]):
                action = "movie"
                query = input_str
            elif any(word in input_lower for word in ["tv show", "series", "show details"]):
                action = "show"
                query = input_str
            elif any(word in input_lower for word in ["actor", "actress", "director", "person"]):
                action = "person"
                query = input_str
            else:
                action = "search"
                query = input_str
        
        return {
            "action": action,
            "query": query
        }
    
    def _convert_to_string(self, input_data: Any) -> str:
        """Convert various input formats to string."""
        if isinstance(input_data, dict):
            # Handle dict with multiple keys/values
            if len(input_data) > 1:
                # Multiple arguments passed - try to intelligently combine them
                parts = []
                for key, value in input_data.items():
                    if not key.startswith("_") and not key.startswith("__"):
                        parts.append(str(value))
                return " ".join(parts)
            elif "__arg1" in input_data:
                return str(input_data["__arg1"])
            else:
                # Get the first value
                values = list(input_data.values())
                return str(values[0]) if values else ""
        elif isinstance(input_data, (list, tuple)):
            # Multiple arguments as list/tuple
            return " ".join(str(item) for item in input_data)
        else:
            return str(input_data).strip()
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        # Convert input to string using our robust converter
        input_str = self._convert_to_string(input_data)
        
        # Now process as normal through the parent class
        return super().run(input_str)
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make API request to TMDB."""
        if not params:
            params = {}
        params["api_key"] = self.api_key
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"[TMDB] API error: {response.status_code}")
                return None
        except Exception as e:
            print(f"[TMDB] Request error: {e}")
            return None
    
    def _search_multi(self, query: str) -> Dict[str, Any]:
        """Search for movies, TV shows, and people."""
        # Clean the query
        query = query.replace("search", "").replace("find", "").strip()
        
        data = self._make_request("/search/multi", {"query": query})
        
        if not data or not data.get("results"):
            return {"success": False, "error": "No results found"}
        
        # Organize results by type
        movies = []
        shows = []
        people = []
        
        for item in data["results"][:10]:  # Top 10 results
            media_type = item.get("media_type")
            
            if media_type == "movie":
                movies.append({
                    "id": item["id"],
                    "title": item["title"],
                    "release_date": item.get("release_date", ""),
                    "overview": item.get("overview", "")[:200] + "..." if item.get("overview") else "No overview available",
                    "poster": f"{self.image_base_url}w200{item['poster_path']}" if item.get("poster_path") else None,
                    "rating": item.get("vote_average", 0),
                    "popularity": item.get("popularity", 0)
                })
            elif media_type == "tv":
                shows.append({
                    "id": item["id"],
                    "name": item["name"],
                    "first_air_date": item.get("first_air_date", ""),
                    "overview": item.get("overview", "")[:200] + "..." if item.get("overview") else "No overview available",
                    "poster": f"{self.image_base_url}w200{item['poster_path']}" if item.get("poster_path") else None,
                    "rating": item.get("vote_average", 0),
                    "popularity": item.get("popularity", 0)
                })
            elif media_type == "person":
                people.append({
                    "id": item["id"],
                    "name": item["name"],
                    "known_for_department": item.get("known_for_department", ""),
                    "profile": f"{self.image_base_url}w200{item['profile_path']}" if item.get("profile_path") else None,
                    "known_for": [kf.get("title", kf.get("name", "")) for kf in item.get("known_for", [])][:3]
                })
        
        return {
            "success": True,
            "query": query,
            "movies": movies,
            "shows": shows,
            "people": people
        }
    
    def _get_movie_details(self, movie_id: str) -> Dict[str, Any]:
        """Get detailed movie information."""
        # Get basic details with credits
        data = self._make_request(f"/movie/{movie_id}", {"append_to_response": "credits,videos"})
        
        if not data:
            return {"success": False, "error": "Movie not found"}
        
        # Extract key information
        movie = {
            "id": data["id"],
            "title": data["title"],
            "tagline": data.get("tagline", ""),
            "overview": data["overview"],
            "release_date": data.get("release_date", ""),
            "runtime": data.get("runtime", 0),
            "rating": data.get("vote_average", 0),
            "vote_count": data.get("vote_count", 0),
            "budget": data.get("budget", 0),
            "revenue": data.get("revenue", 0),
            "poster": f"{self.image_base_url}w500{data['poster_path']}" if data.get("poster_path") else None,
            "backdrop": f"{self.image_base_url}original{data['backdrop_path']}" if data.get("backdrop_path") else None,
            "genres": [g["name"] for g in data.get("genres", [])],
            "production_companies": [pc["name"] for pc in data.get("production_companies", [])][:3],
            "homepage": data.get("homepage", ""),
            "imdb_id": data.get("imdb_id", "")
        }
        
        # Add cast and crew
        if "credits" in data:
            movie["cast"] = [{
                "name": person["name"],
                "character": person["character"],
                "profile": f"{self.image_base_url}w200{person['profile_path']}" if person.get("profile_path") else None
            } for person in data["credits"].get("cast", [])[:5]]
            
            # Find director
            crew = data["credits"].get("crew", [])
            directors = [p["name"] for p in crew if p.get("job") == "Director"]
            movie["director"] = directors[0] if directors else "Unknown"
        
        # Add trailer
        if "videos" in data:
            videos = data["videos"].get("results", [])
            trailers = [v for v in videos if v.get("type") == "Trailer" and v.get("site") == "YouTube"]
            if trailers:
                movie["trailer"] = f"https://youtube.com/watch?v={trailers[0]['key']}"
        
        return {"success": True, "movie": movie}
    
    def _get_show_details(self, show_id: str) -> Dict[str, Any]:
        """Get detailed TV show information."""
        data = self._make_request(f"/tv/{show_id}", {"append_to_response": "credits"})
        
        if not data:
            return {"success": False, "error": "TV show not found"}
        
        show = {
            "id": data["id"],
            "name": data["name"],
            "overview": data["overview"],
            "first_air_date": data.get("first_air_date", ""),
            "last_air_date": data.get("last_air_date", ""),
            "status": data.get("status", ""),
            "rating": data.get("vote_average", 0),
            "vote_count": data.get("vote_count", 0),
            "poster": f"{self.image_base_url}w500{data['poster_path']}" if data.get("poster_path") else None,
            "backdrop": f"{self.image_base_url}original{data['backdrop_path']}" if data.get("backdrop_path") else None,
            "genres": [g["name"] for g in data.get("genres", [])],
            "number_of_seasons": data.get("number_of_seasons", 0),
            "number_of_episodes": data.get("number_of_episodes", 0),
            "episode_runtime": data.get("episode_run_time", []),
            "networks": [n["name"] for n in data.get("networks", [])],
            "created_by": [c["name"] for c in data.get("created_by", [])],
            "homepage": data.get("homepage", "")
        }
        
        # Add cast
        if "credits" in data:
            show["cast"] = [{
                "name": person["name"],
                "character": person["character"],
                "profile": f"{self.image_base_url}w200{person['profile_path']}" if person.get("profile_path") else None
            } for person in data["credits"].get("cast", [])[:5]]
        
        return {"success": True, "show": show}
    
    def _get_trending(self, media_type: str = "all", time_window: str = "day") -> Dict[str, Any]:
        """Get trending content."""
        # Clean media type from query words
        media_type = media_type.lower().replace("trending", "").strip()
        
        # Map common terms
        if "movie" in media_type:
            media_type = "movie"
        elif "tv" in media_type or "show" in media_type:
            media_type = "tv"
        elif not media_type or media_type in ["all", ""]:
            media_type = "all"
        
        data = self._make_request(f"/trending/{media_type}/{time_window}")
        
        if not data:
            return {"success": False, "error": "Could not fetch trending content"}
        
        results = []
        for item in data.get("results", [])[:10]:
            if item.get("media_type") == "movie" or (media_type == "movie" and "title" in item):
                results.append({
                    "type": "movie",
                    "id": item["id"],
                    "title": item["title"],
                    "release_date": item.get("release_date", ""),
                    "overview": item.get("overview", "")[:200] + "..." if item.get("overview") else "No overview available",
                    "poster": f"{self.image_base_url}w200{item['poster_path']}" if item.get("poster_path") else None,
                    "rating": item.get("vote_average", 0)
                })
            elif item.get("media_type") == "tv" or (media_type == "tv" and "name" in item):
                results.append({
                    "type": "tv",
                    "id": item["id"],
                    "name": item["name"],
                    "first_air_date": item.get("first_air_date", ""),
                    "overview": item.get("overview", "")[:200] + "..." if item.get("overview") else "No overview available",
                    "poster": f"{self.image_base_url}w200{item['poster_path']}" if item.get("poster_path") else None,
                    "rating": item.get("vote_average", 0)
                })
        
        return {
            "success": True,
            "media_type": media_type,
            "time_window": time_window,
            "results": results
        }
    
    def _get_person_details(self, person_id: str) -> Dict[str, Any]:
        """Get person details."""
        data = self._make_request(f"/person/{person_id}", {"append_to_response": "movie_credits,tv_credits"})
        
        if not data:
            return {"success": False, "error": "Person not found"}
        
        person = {
            "id": data["id"],
            "name": data["name"],
            "biography": data.get("biography", "")[:500] + "..." if data.get("biography") else "No biography available",
            "birthday": data.get("birthday", ""),
            "deathday": data.get("deathday", ""),
            "place_of_birth": data.get("place_of_birth", ""),
            "profile": f"{self.image_base_url}w500{data['profile_path']}" if data.get("profile_path") else None,
            "known_for_department": data.get("known_for_department", ""),
            "popularity": data.get("popularity", 0)
        }
        
        # Add filmography
        if "movie_credits" in data:
            movies = data["movie_credits"].get("cast", []) + data["movie_credits"].get("crew", [])
            # Sort by popularity and get unique
            seen = set()
            unique_movies = []
            for m in sorted(movies, key=lambda x: x.get("popularity", 0), reverse=True):
                if m["id"] not in seen and len(unique_movies) < 5:
                    seen.add(m["id"])
                    unique_movies.append({
                        "title": m.get("title", ""),
                        "release_date": m.get("release_date", ""),
                        "character": m.get("character", m.get("job", ""))
                    })
            person["known_for"] = unique_movies
        
        return {"success": True, "person": person}
    
    def _execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute TMDB API query."""
        if not self._initialized:
            return {
                "status": "error",
                "message": "TMDB API not initialized. Please check your API key."
            }
        
        # Handle both single string input and structured input
        if isinstance(params, str):
            # Single string input - parse it
            parsed = self.preprocess(params)
            action = parsed["action"]
            query = parsed["query"]
        else:
            # Structured input
            action = params.get("action", "").lower()
            query = params.get("query", "")
            
            # If action contains the query (e.g. "trending | movie"), split it
            if "|" in action:
                parts = [p.strip() for p in action.split("|", 1)]
                action = parts[0]
                query = parts[1] if len(parts) > 1 else query
        
        print(f"[TMDB] Action: {action}, Query: {query}")
        
        try:
            if action == "search":
                result = self._search_multi(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "search",
                    "data": result
                }
            
            elif action == "movie":
                # Try to extract movie ID or search first
                movie_id = ''.join(filter(str.isdigit, query))
                if not movie_id:
                    # Search for movie first
                    search_result = self._search_multi(query)
                    if search_result["success"] and search_result["movies"]:
                        movie_id = str(search_result["movies"][0]["id"])
                    else:
                        return {
                            "status": "error",
                            "message": "Movie not found"
                        }
                
                result = self._get_movie_details(movie_id)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "movie",
                    "data": result
                }
            
            elif action == "show":
                # Try to extract show ID or search first
                show_id = ''.join(filter(str.isdigit, query))
                if not show_id:
                    # Search for show first
                    search_result = self._search_multi(query)
                    if search_result["success"] and search_result["shows"]:
                        show_id = str(search_result["shows"][0]["id"])
                    else:
                        return {
                            "status": "error",
                            "message": "TV show not found"
                        }
                
                result = self._get_show_details(show_id)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "show",
                    "data": result
                }
            
            elif action == "trending":
                result = self._get_trending(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "trending",
                    "data": result
                }
            
            elif action == "person":
                # Search for person first
                search_result = self._search_multi(query)
                if search_result["success"] and search_result["people"]:
                    person_id = str(search_result["people"][0]["id"])
                    result = self._get_person_details(person_id)
                    return {
                        "status": "success" if result["success"] else "error",
                        "type": "person",
                        "data": result
                    }
                else:
                    return {
                        "status": "error",
                        "message": "Person not found"
                    }
            
            else:
                # Default to search
                result = self._search_multi(query)
                return {
                    "status": "success" if result["success"] else "error",
                    "type": "search",
                    "data": result
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"Error: {str(e)}"
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        output = []
        data = result["data"]
        
        if result["type"] == "search":
            output.append(f"## 🔍 Search Results for '{data['query']}'")
            
            if data["movies"]:
                output.append("\n### 🎬 Movies")
                for movie in data["movies"][:5]:
                    output.append(f"\n**{movie['title']}** ({movie['release_date'][:4] if movie['release_date'] else 'N/A'})")
                    output.append(f"⭐ Rating: {movie['rating']}/10")
                    output.append(f"{movie['overview']}")
                    if movie['poster']:
                        output.append(f"[Poster]({movie['poster']})")
            
            if data["shows"]:
                output.append("\n### 📺 TV Shows")
                for show in data["shows"][:5]:
                    output.append(f"\n**{show['name']}** ({show['first_air_date'][:4] if show['first_air_date'] else 'N/A'})")
                    output.append(f"⭐ Rating: {show['rating']}/10")
                    output.append(f"{show['overview']}")
                    if show['poster']:
                        output.append(f"[Poster]({show['poster']})")
            
            if data["people"]:
                output.append("\n### 👥 People")
                for person in data["people"][:5]:
                    output.append(f"\n**{person['name']}** - {person['known_for_department']}")
                    if person['known_for']:
                        output.append(f"Known for: {', '.join(person['known_for'])}")
        
        elif result["type"] == "movie":
            movie = data["movie"]
            output.append(f"# 🎬 {movie['title']}")
            if movie['tagline']:
                output.append(f"*{movie['tagline']}*")
            
            output.append(f"\n⭐ **Rating:** {movie['rating']}/10 ({movie['vote_count']:,} votes)")
            output.append(f"📅 **Release Date:** {movie['release_date']}")
            output.append(f"⏱️ **Runtime:** {movie['runtime']} minutes")
            output.append(f"🎭 **Genres:** {', '.join(movie['genres'])}")
            output.append(f"🎬 **Director:** {movie.get('director', 'Unknown')}")
            
            if movie['budget'] > 0:
                output.append(f"💰 **Budget:** ${movie['budget']:,}")
            if movie['revenue'] > 0:
                output.append(f"💵 **Revenue:** ${movie['revenue']:,}")
            
            output.append(f"\n## Overview")
            output.append(movie['overview'])
            
            if movie.get('cast'):
                output.append(f"\n## Cast")
                for actor in movie['cast']:
                    output.append(f"• **{actor['name']}** as {actor['character']}")
            
            if movie.get('trailer'):
                output.append(f"\n🎥 **[Watch Trailer]({movie['trailer']})**")
            
            if movie['homepage']:
                output.append(f"🌐 **[Official Website]({movie['homepage']})**")
            
            if movie['imdb_id']:
                output.append(f"🎬 **[IMDb Page](https://www.imdb.com/title/{movie['imdb_id']})**")
        
        elif result["type"] == "show":
            show = data["show"]
            output.append(f"# 📺 {show['name']}")
            
            output.append(f"\n⭐ **Rating:** {show['rating']}/10 ({show['vote_count']:,} votes)")
            output.append(f"📅 **First Aired:** {show['first_air_date']}")
            output.append(f"📊 **Status:** {show['status']}")
            output.append(f"🎭 **Genres:** {', '.join(show['genres'])}")
            output.append(f"📺 **Network:** {', '.join(show['networks'])}")
            output.append(f"🎬 **Seasons:** {show['number_of_seasons']} ({show['number_of_episodes']} episodes)")
            
            if show['created_by']:
                output.append(f"✍️ **Created by:** {', '.join(show['created_by'])}")
            
            output.append(f"\n## Overview")
            output.append(show['overview'])
            
            if show.get('cast'):
                output.append(f"\n## Cast")
                for actor in show['cast']:
                    output.append(f"• **{actor['name']}** as {actor['character']}")
            
            if show['homepage']:
                output.append(f"\n🌐 **[Official Website]({show['homepage']})**")
        
        elif result["type"] == "trending":
            output.append(f"## 🔥 Trending {data['media_type'].title()}")
            output.append(f"*{data['time_window'].title()} trends*\n")
            
            for i, item in enumerate(data["results"], 1):
                if item["type"] == "movie":
                    output.append(f"### {i}. 🎬 {item['title']} ({item['release_date'][:4] if item['release_date'] else 'N/A'})")
                else:
                    output.append(f"### {i}. 📺 {item['name']} ({item['first_air_date'][:4] if item['first_air_date'] else 'N/A'})")
                
                output.append(f"⭐ Rating: {item['rating']}/10")
                output.append(f"{item['overview']}")
                output.append("")
        
        elif result["type"] == "person":
            person = data["person"]
            output.append(f"# 👤 {person['name']}")
            
            output.append(f"\n🎭 **Known for:** {person['known_for_department']}")
            if person['birthday']:
                output.append(f"🎂 **Born:** {person['birthday']}")
            if person['place_of_birth']:
                output.append(f"📍 **Birthplace:** {person['place_of_birth']}")
            
            output.append(f"\n## Biography")
            output.append(person['biography'])
            
            if person['known_for']:
                output.append(f"\n## Known For")
                for work in person['known_for']:
                    output.append(f"• **{work['title']}** ({work['release_date'][:4] if work['release_date'] else 'N/A'}) - {work['character']}")
        
        output.append("\n---")
        output.append("*🎬 Powered by The Movie Database (TMDB)*")
        
        return "\n".join(output)

# Create structured tool
tmdb_movies = StructuredTool.from_function(
    func=TMDBMoviesTool()._execute,
    name="tmdb_movies",
    description="Search movies, TV shows, get details, trending content. Format: 'action | query'. Actions: search, movie, show, trending, popular, person",
    args_schema={
        "action": str,
        "query": str
    }
)