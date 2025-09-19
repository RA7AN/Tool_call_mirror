"""Tool for opening and extracting content from search results."""

import requests
import json
from typing import Any, Dict, List, Union, Optional
from pydantic import BaseModel, Field
from langchain.tools import StructuredTool, Tool
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse

from .base import BaseTool, ToolMetadata
from .registry import register_tool


class OpenSearchResultsInput(BaseModel):
    """Input schema for opening search results."""
    keys: List[str] = Field(description="List of result keys/indices to open (e.g., ['1', '7', '8', '6'])")
    search_results: str = Field(description="JSON string of search results from web_search or gnews tools", default="")
    tool_name: str = Field(description="Name of the tool whose results to use (e.g., 'web_search', 'gnews')", default="latest")


@register_tool
class OpenSearchResultsTool(BaseTool):
    """Tool for opening and extracting content from search results."""
    
    # Class-level cache to store search results from web_search and gnews tools
    _search_results_cache = {}

    def __init__(self):
        super().__init__()
        
        # Create a simpler tool that can handle individual parameters
        self.open_search_results = Tool(
            name="open_search_results",
            description="ALWAYS use this tool to open URLs from web_search or gnews results. Use keys like ['1', '2'] to specify which results to open. CRITICAL: Always specify tool_name to indicate which tool's results you're opening (e.g., 'web_search' or 'gnews'). Do NOT use open_url for search results - use this tool instead. Format: keys as JSON array string like \"['1', '2', '3']\" with tool_name.",
            func=self._execute_simple
        )
        
        print("[OpenSearchResults] ✅ Initialized")

    @classmethod
    def store_search_results(cls, tool_name: str, search_results: dict):
        """Store search results in the cache for later use by open_search_results."""
        cls._search_results_cache[tool_name] = search_results

    @classmethod
    def get_latest_search_results(cls):
        """Get the most recent search results from the cache."""
        if not cls._search_results_cache:
            return None
        
        # Return the most recent search results (last added)
        return list(cls._search_results_cache.values())[-1]
    
    @classmethod
    def get_search_results_by_tool(cls, tool_name: str):
        """Get search results from cache by tool name."""
        return cls._search_results_cache.get(tool_name)

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="open_search_results",
            description="ALWAYS use this tool to open URLs from web_search or gnews results. Use keys like ['1', '2'] to specify which results to open. Do NOT use open_url for search results - use this tool instead.",
            category="content",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["content", "extraction", "search", "articles", "urls", "web"]
        )

    def _execute_simple(self, input_str: str) -> str:
        """Simple execution method that handles string input."""
        try:
            # Parse the input string as JSON
            try:
                # Try to parse as a JSON array first (just keys)
                keys = json.loads(input_str)
                if isinstance(keys, list):
                    # Simple list of keys, use latest search results
                    input_data = OpenSearchResultsInput(
                        keys=keys,
                        search_results="",
                        tool_name="latest"
                    )
                    return self._execute(input_data)
                else:
                    # Try to parse as a JSON object with keys and optional tool_name
                    data = keys  # it's actually a dict at this point
                    input_data = OpenSearchResultsInput(
                        keys=data.get("keys", []),
                        search_results=data.get("search_results", ""),
                        tool_name=data.get("tool_name", "latest")
                    )
                    return self._execute(input_data)
            except json.JSONDecodeError:
                # Try to handle as simple comma-separated values
                if "," in input_str:
                    keys = [k.strip().strip("'\"") for k in input_str.split(",")]
                    input_data = OpenSearchResultsInput(
                        keys=keys,
                        search_results="",
                        tool_name="latest"
                    )
                    return self._execute(input_data)
                else:
                    # Single key
                    input_data = OpenSearchResultsInput(
                        keys=[input_str.strip().strip("'\"")],
                        search_results="",
                        tool_name="latest"
                    )
                    return self._execute(input_data)
                    
        except Exception as e:
            return self.postprocess({
                "status": "error",
                "message": f"Error parsing input: {str(e)}. Expected format: ['1', '2', '3'] or {{\"keys\": ['1', '2'], \"tool_name\": \"web_search\"}}",
                "opened_results": []
            })

    def _execute(self, input_data: Union[str, OpenSearchResultsInput]) -> str:
        """Execute opening of search results."""
        try:
            # Handle both string and OpenSearchResultsInput types
            if isinstance(input_data, OpenSearchResultsInput):
                keys = input_data.keys
                search_results_str = input_data.search_results
                tool_name = getattr(input_data, 'tool_name', 'latest')
            else:
                # Parse string input
                data = json.loads(input_data)
                
                # Check if input is just a list of keys (e.g., '["1", "2"]')
                if isinstance(data, list):
                    keys = data
                    tool_name = 'latest'
                    # Try to get search results from cache
                    cached_results = self.get_latest_search_results()
                    if cached_results:
                        search_results_str = json.dumps(cached_results)
                    else:
                        search_results_str = "{}"  # Empty search results - will show error
                else:
                    # Input is a dictionary with keys and search_results
                    keys = data.get("keys", [])
                    search_results_str = data.get("search_results", "{}")
                    tool_name = data.get("tool_name", "latest")
            
            # If no explicit search results provided, try to get from cache
            if not search_results_str or search_results_str == "{}":
                if tool_name == "latest":
                    cached_results = self.get_latest_search_results()
                else:
                    cached_results = self.get_search_results_by_tool(tool_name)
                
                if cached_results:
                    search_results_str = json.dumps(cached_results)
                else:
                    search_results_str = "{}"  # Empty search results - will show error
            
            # Parse search results
            try:
                search_results = json.loads(search_results_str) if isinstance(search_results_str, str) else search_results_str
            except json.JSONDecodeError:
                return self.postprocess({
                    "status": "error",
                    "message": "Invalid search results JSON format",
                    "opened_results": []
                })
            
            # Extract results array
            results = search_results.get("results", [])
            
            if not results:
                return self.postprocess({
                    "status": "error",
                    "message": f"No search results found for tool '{tool_name}'. Please run web_search or gnews first to get search results, then use open_search_results with the result keys and specify the correct tool_name (e.g., 'web_search' or 'gnews').",
                    "opened_results": []
                })
            
            opened_results = []
            
            for key in keys:
                try:
                    # Convert key to index (assuming 1-based indexing)
                    index = int(key) - 1
                    if 0 <= index < len(results):
                        result = results[index]
                        url = result.get("url", "")
                        
                        if url:
                            content = self._extract_content_from_url(url)
                            opened_results.append({
                                "key": key,
                                "index": index,
                                "url": url,
                                "title": result.get("title", ""),
                                "description": result.get("description", ""),
                                "content": content,
                                "status": "success"
                            })
                        else:
                            opened_results.append({
                                "key": key,
                                "index": index,
                                "url": "",
                                "title": result.get("title", ""),
                                "description": result.get("description", ""),
                                "content": "",
                                "status": "error",
                                "error": "No URL found for this result"
                            })
                    else:
                        opened_results.append({
                            "key": key,
                            "index": index,
                            "url": "",
                            "title": "",
                            "description": "",
                            "content": "",
                            "status": "error",
                            "error": f"Invalid index: {index + 1} (max: {len(results)})"
                        })
                except ValueError:
                    opened_results.append({
                        "key": key,
                        "index": -1,
                        "url": "",
                        "title": "",
                        "description": "",
                        "content": "",
                        "status": "error",
                        "error": f"Invalid key format: {key}"
                    })
            
            return self.postprocess({
                "status": "success",
                "message": f"Opened {len([r for r in opened_results if r['status'] == 'success'])} out of {len(keys)} requested results",
                "opened_results": opened_results
            })
            
        except Exception as e:
            return self.postprocess({
                "status": "error",
                "message": f"Error opening search results: {str(e)}",
                "opened_results": []
            })

    def _extract_content_from_url(self, url: str) -> str:
        """Extract content from a URL."""
        try:
            # Validate URL
            parsed_url = urlparse(url)
            if not parsed_url.scheme or not parsed_url.netloc:
                return "Invalid URL format"
            
            # Set headers to mimic a real browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            # Make request with timeout
            response = requests.get(url, headers=headers, timeout=30, allow_redirects=True)
            response.raise_for_status()
            
            # Parse HTML content
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
                script.decompose()
            
            # Try to find main content areas
            content_selectors = [
                'article',
                'main',
                '[role="main"]',
                '.content',
                '.post-content',
                '.entry-content',
                '.article-content',
                '.story-content',
                '#content',
                '#main-content'
            ]
            
            content_text = ""
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    content_text = content_elem.get_text(separator=' ', strip=True)
                    break
            
            # If no specific content area found, get body text
            if not content_text:
                body = soup.find('body')
                if body:
                    content_text = body.get_text(separator=' ', strip=True)
                else:
                    content_text = soup.get_text(separator=' ', strip=True)
            
            # Clean up the text
            content_text = re.sub(r'\s+', ' ', content_text)  # Normalize whitespace
            content_text = content_text.strip()
            
            # Limit content length to prevent memory issues
            if len(content_text) > 10000:
                content_text = content_text[:10000] + "... [Content truncated]"
            
            return content_text if content_text else "No content could be extracted from this URL"
            
        except requests.exceptions.Timeout:
            return "Error: Request timed out while fetching content"
        except requests.exceptions.RequestException as e:
            return f"Error fetching content: {str(e)}"
        except Exception as e:
            return f"Error extracting content: {str(e)}"

    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result as JSON."""
        return json.dumps(result, indent=2, default=str, ensure_ascii=False)
