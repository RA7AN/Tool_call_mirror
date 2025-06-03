"""Web search tool implementation."""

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
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Clean the search query."""
        return str(input_data).strip()
    
    def _execute(self, query: str) -> str:
        """Execute the search."""
        return self._search.run(query)
    
    def postprocess(self, result: Any) -> str:
        """Format search results."""
        # The DuckDuckGo tool already returns formatted text
        return str(result)