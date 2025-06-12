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
    
    def _execute(self, input_data: Any) -> str:
        """Execute the search with additional safety measures."""
        query = str(input_data)
        
        try:
            # Simple approach with just basic error handling
            result = self._search.run(query)
            
            # Check if result is valid
            if result is None:
                return "No search results found."
                
            return result
            
        except Exception as e:
            error_msg = str(e)
            
            # Handle specific error types
            if "timeout" in error_msg.lower():
                return f"Search timed out for query: '{query}'. Please try a different search term."
            elif "rate limit" in error_msg.lower():
                return "Search rate limit exceeded. Please try again in a moment."
            elif "network" in error_msg.lower() or "connection" in error_msg.lower():
                return "Network error during search. Please check your connection and try again."
            elif "ssl" in error_msg.lower() or "certificate" in error_msg.lower():
                return "SSL/Certificate error during search. This may be a temporary issue."
            elif "encoding" in error_msg.lower() or "decode" in error_msg.lower():
                return "Text encoding error in search results. Please try a different search term."
            else:
                # Truncate error message to prevent crashes from very long errors
                safe_error = error_msg[:300] + "..." if len(error_msg) > 300 else error_msg
                return f"Search error for query '{query}': {safe_error}"
    
    def postprocess(self, result: Any) -> str:
        """Format and sanitize search results."""
        if result is None:
            return "No search results available."
            
        result_str = str(result)
        
        # Limit result length to prevent memory issues
        max_length = 4000  # Reasonable limit for search results
        if len(result_str) > max_length:
            result_str = result_str[:max_length] + "\n\n[Results truncated due to length...]"
        
        # Clean up problematic characters that might cause issues
        result_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', result_str)
        
        # Ensure the result is properly formatted
        if not result_str.strip():
            return "Search completed but no readable results were returned."
            
        return result_str