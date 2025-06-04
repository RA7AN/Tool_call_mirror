import os
import requests
from typing import Any, Dict, List

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class SteamTool(BaseTool):
    """Steam search tool for games and related content."""

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("STEAM_KEY")
        if not self.api_key:
            raise ValueError("STEAM_KEY environment variable is not set.")
        self.base_url = "http://api.steampowered.com"
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="steam_search",
            description="Search Steam for games, DLC, and other content. Use this tool to find information about games, including prices, reviews, and system requirements.",
            category="search",
            version="1.0.0",
            author="Akshit Kumar",
            api_key_env_var="STEAM_KEY",
            requires_api_key=True,
            rate_limited=True,
            tags=["steam", "games", "search", "gaming", "api", "steam_api"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input data."""
        if not self.api_key:
            return False
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> Any:
        """Preprocess input if needed."""
        return input_data.strip()
    
    def _execute(self, input_data: Any) -> Any:
        """
        Search Steam store for games.
        
        Args:
            input_data: Game name to search for
            
        Returns:
            List of matching games with details
        """
        try:
            # Search for games on Steam store
            search_url = f"{self.base_url}/ISteamApps/GetAppList/v2/"
            response = requests.get(search_url)
            response.raise_for_status()
            
            apps = response.json().get('applist', {}).get('apps', [])
            query = input_data.lower()
            
            # Filter apps that match the search query
            matching_apps = [
                app for app in apps 
                if query in app['name'].lower()
            ][:10]  # Limit to top 10 results
            
            # Get detailed info for each matching app
            detailed_results = []
            for app in matching_apps:
                app_id = app['appid']
                details = self._get_app_details(app_id)
                if details:
                    detailed_results.append({
                        'name': app['name'],
                        'app_id': app_id,
                        'details': details
                    })
            
            return detailed_results
            
        except requests.RequestException as e:
            return f"Error searching Steam: {str(e)}"
    
    def _get_app_details(self, app_id: int) -> Dict:
        """Get detailed information about a specific Steam app."""
        try:
            details_url = f"https://store.steampowered.com/api/appdetails?appids={app_id}"
            response = requests.get(details_url)
            response.raise_for_status()
            
            data = response.json()
            if str(app_id) in data and data[str(app_id)]['success']:
                return data[str(app_id)]['data']
            return {}
            
        except requests.RequestException:
            return {}
    
    def postprocess(self, result: Any) -> str:
        """Format the result for display."""
        if isinstance(result, str):  # Error message
            return result
        
        if not result:
            return "No games found matching your search."
        
        formatted_results = []
        for game in result:
            details = game.get('details', {})
            
            output = f"**{game['name']}**\n"
            output += f"App ID: {game['app_id']}\n"
            
            if details:
                if 'short_description' in details:
                    output += f"Description: {details['short_description'][:200]}...\n"
                
                if 'price_overview' in details:
                    price_info = details['price_overview']
                    output += f"Price: {price_info.get('final_formatted', 'N/A')}\n"
                
                if 'genres' in details:
                    genres = [genre['description'] for genre in details['genres']]
                    output += f"Genres: {', '.join(genres)}\n"
                
                if 'release_date' in details:
                    output += f"Release Date: {details['release_date'].get('date', 'N/A')}\n"
            
            output += f"Steam URL: https://store.steampowered.com/app/{game['app_id']}\n"
            formatted_results.append(output)
        
        return "\n" + "="*50 + "\n".join(formatted_results)