import os
import re
from typing import Any, List, Dict
from .base import BaseTool, ToolMetadata
from .registry import register_tool
from langchain_community.tools import BraveSearch, DuckDuckGoSearchRun

@register_tool
class SearchBraveTool(BaseTool):
    """Web search tool using Brave Search API, with DuckDuckGo fallback."""

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("BRAVE_SEARCH_API_KEY")
        self._brave = None
        if self.api_key:
            self._brave = BraveSearch(api_key=self.api_key)
        self._duckduckgo = DuckDuckGoSearchRun()

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="web_search",
            description="Search the internet for current information using Brave Search API, with fallback to DuckDuckGo if needed. Can be used independently or paired with gnews for comprehensive coverage.",
            category="search",
            version="1.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="BRAVE_SEARCH_API_KEY",
            tags=["search", "web", "internet", "news", "information", "brave", "duckduckgo", "fallback"]
        )

    def validate_input(self, input_data: Any) -> bool:
        if not isinstance(input_data, str):
            return False
        query = input_data.strip()
        if len(query) == 0 or len(query) > 500:
            return False
        return True

    def preprocess(self, input_data: Any) -> str:
        query = str(input_data).strip()
        query = re.sub(r'[<>"\'\x00-\x1f\x7f-\x9f]', ' ', query)
        query = ' '.join(query.split())
        if len(query) > 200:
            query = query[:200]
        return query

    def _store_in_cache(self, search_result: dict):
        """Store search results in the open_search_results cache."""
        try:
            from .open_search_results import OpenSearchResultsTool
            OpenSearchResultsTool.store_search_results("web_search", search_result)
        except ImportError:
            # If open_search_results is not available, silently continue
            pass

    def _execute(self, input_data: Any) -> dict:
        query = str(input_data)
        # Try Brave Search first
        if self._brave:
            try:
                result = self._brave.run(query)
                # Ensure result is a list of dicts with title, url, description
                results = self._normalize_results(result)
                if results:
                    search_result = {
                        "status": "success",
                        "query": query,
                        "message": "Brave Search completed successfully",
                        "results": results
                    }
                    # Store results in cache for open_search_results
                    self._store_in_cache(search_result)
                    return search_result
                else:
                    return {
                        "status": "error",
                        "query": query,
                        "message": "No Brave search results found.",
                        "results": []
                    }
            except Exception as e:
                error_msg = str(e)
                error_type = "rate_limit" if "rate limit" in error_msg.lower() else "brave_error"
                message = f"Brave Search error: {error_msg}. Falling back to DuckDuckGo."
                # Fallback to DuckDuckGo
                ddg_result = self._search_duckduckgo(query)
                ddg_result["fallback"] = "duckduckgo"
                ddg_result["brave_error_type"] = error_type
                ddg_result["brave_error_message"] = message
                # Store results in cache for open_search_results
                self._store_in_cache(ddg_result)
                return ddg_result
        else:
            # No API key, fallback to DuckDuckGo
            ddg_result = self._search_duckduckgo(query)
            # Store results in cache for open_search_results
            self._store_in_cache(ddg_result)
            return ddg_result

    def _normalize_results(self, result: Any) -> List[Dict[str, str]]:
        """Normalize search results to a consistent format."""
        import json
        
        # If result is a string, try to parse as JSON first
        if isinstance(result, str):
            try:
                # Try to parse as JSON
                parsed_result = json.loads(result)
                return self._normalize_results(parsed_result)
            except json.JSONDecodeError:
                # If not JSON, treat as plain text
                lines = [line.strip() for line in result.split('\n') if line.strip()]
                return [
                    {"title": line, "url": line, "description": line}
                    for line in lines
                ] if lines else []
        
        # If result is a list of dicts with title/url/description, return as is
        if isinstance(result, list) and all(isinstance(item, dict) for item in result):
            normalized = []
            for item in result:
                # Handle different possible field names
                title = item.get("title") or item.get("name") or item.get("headline") or "Result"
                url = item.get("url") or item.get("link") or item.get("href") or ""
                description = item.get("description") or item.get("snippet") or item.get("summary") or ""
                
                # Ensure we have a valid URL
                if not url or not isinstance(url, str):
                    continue
                    
                normalized.append({
                    "title": str(title),
                    "url": str(url),
                    "description": str(description)
                })
            return normalized
        
        # If result is a list of strings (urls)
        if isinstance(result, list) and all(isinstance(item, str) for item in result):
            return [
                {"title": item, "url": item, "description": item}
                for item in result
            ]
        
        # If result is a dict, try to extract results array
        if isinstance(result, dict):
            # Look for common result array keys
            results_array = None
            for key in ["results", "items", "articles", "data", "web", "news"]:
                if key in result and isinstance(result[key], list):
                    results_array = result[key]
                    break
            
            if results_array:
                return self._normalize_results(results_array)
            
            # If no results array found, try to extract single result
            title = result.get("title") or result.get("name") or "Result"
            url = result.get("url") or result.get("link") or ""
            description = result.get("description") or result.get("snippet") or ""
            
            if url:
                return [{"title": str(title), "url": str(url), "description": str(description)}]
        
        # Otherwise, return empty
        return []

    def _search_duckduckgo(self, query: str) -> dict:
        try:
            result = self._duckduckgo.run(query)
            results = self._normalize_results(result)
            if not results:
                return {
                    "status": "error",
                    "query": query,
                    "message": "No DuckDuckGo search results found.",
                    "results": []
                }
            return {
                "status": "success",
                "query": query,
                "message": "DuckDuckGo Search completed successfully",
                "results": results
            }
        except Exception as e:
            error_msg = str(e)
            return {
                "status": "error",
                "query": query,
                "error_type": "duckduckgo_error",
                "message": f"DuckDuckGo Search error: {error_msg}",
                "results": []
            }

    def postprocess(self, result: Any) -> str:
        import json
        return json.dumps(result, indent=2, default=str, ensure_ascii=False) 


#
#         """Web search tool implementation using DUckDuckGo (Deprecated due to rate limiting)"""

# import re
# from typing import Any
# from langchain_community.tools import DuckDuckGoSearchRun

# from .base import BaseTool, ToolMetadata
# from .registry import register_tool


# @register_tool
# class SearchTool(BaseTool):
#     """Web search tool using DuckDuckGo."""
    
#     def __init__(self):
#         super().__init__()
#         self._search = DuckDuckGoSearchRun()
    
#     @property
#     def metadata(self) -> ToolMetadata:
#         return ToolMetadata(
#             name="old_search",
#             description="Search the internet for current information, news, and facts. Use this when you need up-to-date information.",
#             category="search",
#             version="1.0.0",
#             author="System",
#             tags=["search", "web", "internet", "news", "information"]
#         )
    
#     def validate_input(self, input_data: Any) -> bool:
#         """Validate search query."""
#         if not isinstance(input_data, str):
#             return False
        
#         query = input_data.strip()
#         if len(query) == 0:
#             return False
            
#         # Limit query length to prevent issues
#         if len(query) > 500:
#             return False
            
#         return True
    
#     def preprocess(self, input_data: Any) -> str:
#         """Clean and sanitize the search query."""
#         query = str(input_data).strip()
        
#         # Remove potentially problematic characters
#         query = re.sub(r'[<>"\'\x00-\x1f\x7f-\x9f]', ' ', query)
        
#         # Normalize whitespace
#         query = ' '.join(query.split())
        
#         # Limit length
#         if len(query) > 200:
#             query = query[:200]
            
#         return query
    
#     def _execute(self, input_data: Any) -> dict:
#         """Execute the search with additional safety measures."""
#         query = str(input_data)
        
#         try:
#             # Simple approach with just basic error handling
#             result = self._search.run(query)
            
#             # Check if result is valid
#             if result is None:
#                 return {
#                     "status": "error",
#                     "query": query,
#                     "message": "No search results found.",
#                     "results": []
#                 }
                
#             # Return structured JSON response
#             return {
#                 "status": "success",
#                 "query": query,
#                 "message": "Search completed successfully",
#                 "results": result
#             }
            
#         except Exception as e:
#             error_msg = str(e)
            
#             # Handle specific error types
#             if "timeout" in error_msg.lower():
#                 error_type = "timeout"
#                 message = f"Search timed out for query: '{query}'. Please try a different search term."
#             elif "rate limit" in error_msg.lower():
#                 error_type = "rate_limit"
#                 message = "Search rate limit exceeded. Please try again in a moment."
#             elif "network" in error_msg.lower() or "connection" in error_msg.lower():
#                 error_type = "network_error"
#                 message = "Network error during search. Please check your connection and try again."
#             elif "ssl" in error_msg.lower() or "certificate" in error_msg.lower():
#                 error_type = "ssl_error"
#                 message = "SSL/Certificate error during search. This may be a temporary issue."
#             elif "encoding" in error_msg.lower() or "decode" in error_msg.lower():
#                 error_type = "encoding_error"
#                 message = "Text encoding error in search results. Please try a different search term."
#             else:
#                 error_type = "unknown_error"
#                 # Truncate error message to prevent crashes from very long errors
#                 safe_error = error_msg[:300] + "..." if len(error_msg) > 300 else error_msg
#                 message = f"Search error for query '{query}': {safe_error}"
            
#             return {
#                 "status": "error",
#                 "query": query,
#                 "error_type": error_type,
#                 "message": message,
#                 "results": []
#             }
    
#     def postprocess(self, result: Any) -> str:
#         """Return JSON formatted data consistently."""
#         import json
        
#         # Convert the structured result to JSON
#         return json.dumps(result, indent=2, default=str, ensure_ascii=False)
#