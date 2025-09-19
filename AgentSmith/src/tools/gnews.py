"""GNews API tool for news search and top headlines."""

import os
import requests
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import re

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class GNewsTool(BaseTool):
    """GNews API tool for searching news and getting top headlines."""

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("GNEWS_API_KEY")
        #self.base_url = "https://gnews.io/api/v4"
        self.base_url = "https:// .org/v2/"
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="gnews",
            description="Search news articles and get top headlines using GNews API. ALWAYS pair this with web_search for comprehensive coverage. Use: 'search AI technology', 'headlines technology', 'search politics lang=en country=us'",
            category="news",
            version="1.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="GNEWS_API_KEY",
            rate_limited=True,
            max_requests_per_minute=100,
            tags=["news", "search", "headlines", "gnews", "articles", "current-events"]
        )

    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return isinstance(input_data, str) and len(input_data.strip()) > 0

    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input to determine action and parameters."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        input_str = str(input_data).strip()
        input_lower = input_str.lower()
        
        # Determine action
        if input_lower.startswith("headlines") or input_lower.startswith("top"):
            action = "top-headlines"
            params_str = input_str[input_str.find(" ") + 1:] if " " in input_str else ""
        else:
            action = "everything"
            params_str = input_str
        
        # Parse parameters
        params = self._parse_parameters(params_str)
        
        return {
            "action": action,
            "params": params
        }

    def _parse_parameters(self, params_str: str) -> Dict[str, Any]:
        """Parse parameters from input string."""
        params = {}
        
        if not params_str:
            return params
            
        # Split by spaces but preserve quoted strings
        parts = re.findall(r'"[^"]*"|\S+', params_str)
        
        # First part is usually the query
        if parts:
            params["query"] = parts[0].strip('"')
        
        # Parse key=value pairs
        for part in parts[1:]:
            if "=" in part:
                key, value = part.split("=", 1)
                key = key.strip()
                value = value.strip('"')
                
                # Convert numeric values
                if key in ["max", "page"]:
                    try:
                        value = int(value)
                    except ValueError:
                        continue
                elif key in ["from", "to"]:
                    # Date parsing - basic support for YYYY-MM-DD
                    try:
                        value = datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
                    except ValueError:
                        continue
                
                params[key] = value
        
        return params

    def _store_in_cache(self, search_result: dict):
        """Store search results in the open_search_results cache."""
        try:
            from .open_search_results import OpenSearchResultsTool
            OpenSearchResultsTool.store_search_results("gnews", search_result)
        except ImportError:
            # If open_search_results is not available, silently continue
            pass

    def _execute(self, input_data: Any) -> Dict[str, Any]:
        """Execute the GNews API request."""
        if not self.api_key:
            return {
                "status": "error",
                "message": "GNews API key not found. Please set GNEWS_API_KEY environment variable.",
                "results": []
            }
        
        action = input_data["action"]
        params = input_data["params"]
        
        try:
            if action == "everything":
                return self._search_news(params)
            elif action == "top-headlines":
                return self._get_headlines(params)
            else:
                return {
                    "status": "error",
                    "message": f"Unknown action: {action}. Use 'everything' or 'top-headlines'.",
                    "results": []
                }
        except Exception as e:
            return {
                "status": "error",
                "message": f"GNews API error: {str(e)}",
                "results": []
            }

    def _search_news(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search for news articles."""
        if "query" not in params or not params["query"]:
            return {
                "status": "error",
                "message": "Search query is required. Use: 'search your query here'",
                "results": []
            }
        
        # Build API URL
        url = f"{self.base_url}/everything"
        api_params = {
            "q": params["query"],
            "apikey": self.api_key
        }
        
        # Add optional parameters
        if "lang" in params:
            api_params["lang"] = params["lang"]
        if "country" in params:
            api_params["country"] = params["country"]
        if "max" in params:
            api_params["max"] = min(params["max"], 100)  # GNews max is 100
        if "page" in params:
            api_params["page"] = params["page"]
        if "from" in params:
            api_params["from"] = params["from"]
        if "to" in params:
            api_params["to"] = params["to"]
        if "sortby" in params:
            api_params["sortby"] = params["sortby"]
        
        # Make API request
        response = requests.get(url, params=api_params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if "articles" not in data:
            return {
                "status": "error",
                "message": "Invalid response from GNews API",
                "results": []
            }
        
        # Format results
        articles = []
        for article in data["articles"]:
            articles.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "image": article.get("image", ""),
                "publishedAt": article.get("publishedAt", ""),
                "source": article.get("source", {}).get("name", ""),
                "content": article.get("content", "")
            })
        
        search_result = {
            "status": "success",
            "action": "search",
            "query": params["query"],
            "totalArticles": data.get("totalArticles", len(articles)),
            "message": f"Found {len(articles)} news articles",
            "results": articles
        }
        
        # Store results in cache for open_search_results
        self._store_in_cache(search_result)
        return search_result

    def _get_headlines(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get top headlines."""
        # Build API URL
        url = f"{self.base_url}/top-headlines"
        api_params = {
            "apikey": self.api_key
        }
        
        # Add optional parameters
        if "category" in params:
            valid_categories = ["general", "world", "nation", "business", "technology", 
                              "entertainment", "sports", "science", "health"]
            if params["category"] in valid_categories:
                api_params["category"] = params["category"]
        if "lang" in params:
            api_params["lang"] = params["lang"]
        if "country" in params:
            api_params["country"] = params["country"]
        if "max" in params:
            api_params["max"] = min(params["max"], 100)  # GNews max is 100
        
        # Make API request
        response = requests.get(url, params=api_params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if "articles" not in data:
            return {
                "status": "error",
                "message": "Invalid response from GNews API",
                "results": []
            }
        
        # Format results
        articles = []
        for article in data["articles"]:
            articles.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "image": article.get("image", ""),
                "publishedAt": article.get("publishedAt", ""),
                "source": article.get("source", {}).get("name", ""),
                "content": article.get("content", "")
            })
        
        category = params.get("category", "general")
        search_result = {
            "status": "success",
            "action": "headlines",
            "category": category,
            "totalArticles": data.get("totalArticles", len(articles)),
            "message": f"Found {len(articles)} top headlines in {category} category",
            "results": articles
        }
        
        # Store results in cache for open_search_results
        self._store_in_cache(search_result)
        return search_result

    def postprocess(self, result: Any) -> str:
        """Format the result as JSON."""
        import json
        return json.dumps(result, indent=2, default=str, ensure_ascii=False)
