"""Web search tool implementation."""

import re
from typing import Any
from langchain_community.tools import DuckDuckGoSearchRun

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class SearchTool(BaseTool):
    """Web search tool using DuckDuckGo."""
    
    def __init__(self):
        super().__init__()
        self._search = DuckDuckGoSearchRun()
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="web_search",
            description="Search the internet for current information, news, and facts. Use this when you need up-to-date information.",
            category="search",
            version="1.0.0",
            author="System",
            tags=["search", "web", "internet", "news", "information"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate search query."""
        if not isinstance(input_data, str):
            return False
        
        query = input_data.strip()
        if len(query) == 0:
            return False
            
        # Limit query length to prevent issues
        if len(query) > 500:
            return False
            
        return True
    
    def preprocess(self, input_data: Any) -> str:
        """Clean and sanitize the search query."""
        query = str(input_data).strip()
        
        # Remove potentially problematic characters
        query = re.sub(r'[<>"\'\x00-\x1f\x7f-\x9f]', ' ', query)
        
        # Normalize whitespace
        query = ' '.join(query.split())
        
        # Limit length
        if len(query) > 200:
            query = query[:200]
            
        return query
    
    def _execute(self, input_data: Any) -> dict:
        """Execute the search with additional safety measures."""
        query = str(input_data)
        
        try:
            # Simple approach with just basic error handling
            result = self._search.run(query)
            
            # Check if result is valid
            if result is None:
                return {
                    "status": "error",
                    "query": query,
                    "message": "No search results found.",
                    "results": []
                }
                
            # Return structured JSON response
            return {
                "status": "success",
                "query": query,
                "message": "Search completed successfully",
                "results": result
            }
            
        except Exception as e:
            error_msg = str(e)
            
            # Handle specific error types
            if "timeout" in error_msg.lower():
                error_type = "timeout"
                message = f"Search timed out for query: '{query}'. Please try a different search term."
            elif "rate limit" in error_msg.lower():
                error_type = "rate_limit"
                message = "Search rate limit exceeded. Please try again in a moment."
            elif "network" in error_msg.lower() or "connection" in error_msg.lower():
                error_type = "network_error"
                message = "Network error during search. Please check your connection and try again."
            elif "ssl" in error_msg.lower() or "certificate" in error_msg.lower():
                error_type = "ssl_error"
                message = "SSL/Certificate error during search. This may be a temporary issue."
            elif "encoding" in error_msg.lower() or "decode" in error_msg.lower():
                error_type = "encoding_error"
                message = "Text encoding error in search results. Please try a different search term."
            else:
                error_type = "unknown_error"
                # Truncate error message to prevent crashes from very long errors
                safe_error = error_msg[:300] + "..." if len(error_msg) > 300 else error_msg
                message = f"Search error for query '{query}': {safe_error}"
            
            return {
                "status": "error",
                "query": query,
                "error_type": error_type,
                "message": message,
                "results": []
            }
    
    def postprocess(self, result: Any) -> str:
        """Return JSON formatted data consistently."""
        import json
        
        # Convert the structured result to JSON
        return json.dumps(result, indent=2, default=str, ensure_ascii=False)