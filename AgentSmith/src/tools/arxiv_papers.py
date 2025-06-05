"""ArXiv scientific papers search tool."""

from typing import Any, Dict, List
import arxiv
from datetime import datetime

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class ArxivPapersTool(BaseTool):
    """Search and retrieve scientific papers from ArXiv."""
    
    def __init__(self):
        super().__init__()
        print("[ArXiv] ✅ Initialized (no API key required)")
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="arxiv_search",
            description="Search ArXiv for scientific papers on physics, math, computer science, etc. Just provide your search query.",
            category="research",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["arxiv", "research", "papers", "scientific", "academic", "physics", "math", "cs"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Extract the query."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return str(input_data).strip()
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        return super().run(input_data)
    
    def _execute(self, query: str) -> Dict[str, Any]:
        """Execute ArXiv search."""
        try:
            print(f"[ArXiv] Searching for: '{query}'")
            
            # Use the arxiv package directly
            search = arxiv.Search(
                query=query,
                max_results=5,
                sort_by=arxiv.SortCriterion.Relevance
            )
            
            papers = []
            for result in search.results():
                paper = {
                    "title": result.title,
                    "authors": ", ".join(author.name for author in result.authors),
                    "summary": result.summary,
                    "published": result.published.strftime("%Y-%m-%d"),
                    "arxiv_id": result.entry_id.split('/')[-1],
                    "pdf_url": result.pdf_url,
                    "categories": result.categories
                }
                papers.append(paper)
            
            if not papers:
                return {
                    "status": "no_results",
                    "query": query,
                    "message": "No papers found matching your query."
                }
            
            return {
                "status": "success",
                "query": query,
                "count": len(papers),
                "papers": papers
            }
            
        except Exception as e:
            print(f"[ArXiv] Error: {e}")
            return {
                "status": "error",
                "message": f"Error searching ArXiv: {str(e)}"
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        if result["status"] == "no_results":
            return f"📚 No ArXiv papers found for: '{result['query']}'\n\nTry different keywords or more specific scientific terms."
        
        output = []
        output.append(f"## 📚 ArXiv Search Results")
        output.append(f"**Query:** {result['query']}")
        
        if result.get("papers"):
            output.append(f"**Found:** {result['count']} papers\n")
            
            for i, paper in enumerate(result["papers"], 1):
                output.append(f"### {i}. {paper['title']}")
                
                if paper.get("authors"):
                    output.append(f"**Authors:** {paper['authors']}")
                
                if paper.get("published"):
                    output.append(f"**Published:** {paper['published']}")
                
                if paper.get("arxiv_id"):
                    # Make links more prominent and add direct links
                    output.append(f"**Links:**")
                    output.append(f"- [View on ArXiv](https://arxiv.org/abs/{paper['arxiv_id']})")
                
                if paper.get("summary"):
                    output.append(f"\n**Abstract:** {paper['summary']}")
                
                output.append("")
        else:
            # Show raw results if parsing failed
            output.append("\n### Raw Results:")
            output.append("```")
            raw_text = result.get("raw_results", "")
            if len(raw_text) > 2000:
                raw_text = raw_text[:2000] + "\n...[truncated]..."
            output.append(raw_text)
            output.append("```")
        
        output.append("---")
        output.append("*Source: ArXiv.org - Open access to 2+ million scholarly articles*")
        
        return "\n".join(output)