"""Tool for opening URLs and extracting their content."""

import requests
import json
from typing import Any, Dict, Union
from pydantic import BaseModel, Field
from langchain.tools import StructuredTool
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse

from .base import BaseTool, ToolMetadata
from .registry import register_tool


class OpenUrlInput(BaseModel):
    """Input schema for opening a URL."""
    url: str = Field(description="The URL to open and extract content from")


@register_tool
class OpenUrlTool(BaseTool):
    """Tool for opening URLs and extracting their content."""

    def __init__(self):
        super().__init__()
        
        # Create the StructuredTool wrapper
        self.open_url = StructuredTool.from_function(
            func=self._execute,
            name="open_url",
            description="Use this tool for: (1) URLs provided directly by the user, (2) URLs found in content returned by open_search_results. NEVER use this for URLs directly from web_search or gnews results - use open_search_results instead.",
            args_schema=OpenUrlInput
        )
        
        print("[OpenUrl] ✅ Initialized")

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="open_url",
            description="Use this tool for: (1) URLs provided directly by the user, (2) URLs found in content returned by open_search_results. NEVER use this for URLs directly from web_search or gnews results - use open_search_results instead.",
            category="content",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["content", "extraction", "url", "web", "articles"]
        )

    def _execute(self, input_data: Union[str, OpenUrlInput]) -> str:
        """Execute opening of a URL."""
        try:
            # Handle both string and OpenUrlInput types
            if isinstance(input_data, OpenUrlInput):
                url = input_data.url
            else:
                # Parse string input
                if isinstance(input_data, str):
                    url = input_data.strip()
                else:
                    data = json.loads(input_data) if isinstance(input_data, (str, dict)) else input_data
                    url = data.get("url", "") if isinstance(data, dict) else str(input_data)
            
            if not url:
                return self.postprocess({
                    "status": "error",
                    "message": "No URL provided",
                    "url": "",
                    "title": "",
                    "content": ""
                })
            
            # Validate URL format
            parsed_url = urlparse(url)
            if not parsed_url.scheme or not parsed_url.netloc:
                # Try adding https if no scheme
                if not parsed_url.scheme:
                    url = f"https://{url}"
                    parsed_url = urlparse(url)
                    if not parsed_url.netloc:
                        return self.postprocess({
                            "status": "error",
                            "message": "Invalid URL format",
                            "url": url,
                            "title": "",
                            "content": ""
                        })
                else:
                    return self.postprocess({
                        "status": "error",
                        "message": "Invalid URL format",
                        "url": url,
                        "title": "",
                        "content": ""
                    })
            
            # Extract content from URL
            content_result = self._extract_content_from_url(url)
            
            if content_result["status"] == "success":
                return self.postprocess({
                    "status": "success",
                    "message": "Successfully extracted content from URL",
                    "url": url,
                    "title": content_result["title"],
                    "content": content_result["content"],
                    "metadata": content_result.get("metadata", {})
                })
            else:
                return self.postprocess({
                    "status": "error",
                    "message": content_result["error"],
                    "url": url,
                    "title": "",
                    "content": ""
                })
            
        except Exception as e:
            return self.postprocess({
                "status": "error",
                "message": f"Error opening URL: {str(e)}",
                "url": url if 'url' in locals() else "",
                "title": "",
                "content": ""
            })

    def _extract_content_from_url(self, url: str) -> Dict[str, Any]:
        """Extract content from a URL."""
        try:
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
            
            # Extract title
            title = ""
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)
            
            # If no title tag, try meta title
            if not title:
                meta_title = soup.find('meta', property='og:title')
                if meta_title:
                    title = meta_title.get('content', '').strip()
            
            # Extract description
            description = ""
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc:
                description = meta_desc.get('content', '').strip()
            
            # If no meta description, try og:description
            if not description:
                og_desc = soup.find('meta', property='og:description')
                if og_desc:
                    description = og_desc.get('content', '').strip()
            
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
            if len(content_text) > 15000:
                content_text = content_text[:15000] + "... [Content truncated]"
            
            # Extract additional metadata
            metadata = {
                "description": description,
                "content_length": len(content_text),
                "response_status": response.status_code,
                "final_url": response.url if response.url != url else None
            }
            
            return {
                "status": "success",
                "title": title,
                "content": content_text if content_text else "No content could be extracted from this URL",
                "metadata": metadata
            }
            
        except requests.exceptions.Timeout:
            return {
                "status": "error",
                "error": "Request timed out while fetching content"
            }
        except requests.exceptions.RequestException as e:
            return {
                "status": "error",
                "error": f"Error fetching content: {str(e)}"
            }
        except Exception as e:
            return {
                "status": "error",
                "error": f"Error extracting content: {str(e)}"
            }

    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result as JSON."""
        return json.dumps(result, indent=2, default=str, ensure_ascii=False)
