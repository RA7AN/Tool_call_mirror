from langchain_community.tools.pubmed.tool import PubmedQueryRun
from .registry import register_tool
from .base import BaseTool, ToolMetadata
from typing import Any

@register_tool
class PubMedTool(BaseTool):
    """PubMed search tool."""
    
    def __init__(self):
        super().__init__()
        self._search = PubmedQueryRun()
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="PubMedSearch",
            description="Search PubMed for scientific articles and medical research. Use this tool to find peer-reviewed studies, clinical trials, and other medical literature.",
            category="search",
            version="1.0.0",
            author="System",
            tags=["search", "pubmed", "medical", "research", "articles", "literature"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate search query."""
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Clean the search query."""
        return str(input_data).strip()
    
    def _execute(self, input_data: str) -> str:
        """Execute the search."""
        return self._search.run(input_data)
    
    def postprocess(self, result: Any) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json
        return json.dumps(result, indent=2)
        """Format search results."""
        return str(result)