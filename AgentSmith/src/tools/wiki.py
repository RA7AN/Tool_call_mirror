from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from typing import Any

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class WikiTool(BaseTool):
    """Search Wikipedia for information."""

    def __init__(self):
        super().__init__()
        self._search = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper())
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="wikipedia_search",
            description="Search Wikipedia for information. Use this tool to find articles, summaries, and other content from Wikipedia. Use the exact name of the article.",
            category="search",  # e.g., "search", "math", "utility", "api"
            version="1.0.0",
            author="Akshit Kumar",
            requires_api_key=False,  # Set to True if API key needed
            rate_limited=False,  # Set to True if rate limited
            tags=["wikipedia", "search", "knowledge", "information"]  # Relevant tags
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input data."""
        # Add your validation logic
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> Any:
        """Preprocess input if needed."""
        # Add preprocessing logic if needed
        return input_data.strip()
    
    def _execute(self, input_data: Any) -> Any:
        """
        Main tool logic goes here.
        
        Args:
            input_data: Preprocessed input data
            
        Returns:
            Raw result (will be postprocessed)
        """
        # Implement your tool logic here
        return self._search.run(input_data)
    
    def postprocess(self, result: Any) -> str:
        """Format the result for display."""
        # Format your result nicely
        return str(result).strip() if result else "No results found."