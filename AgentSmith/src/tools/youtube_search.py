"""YouTube search tool for finding videos without API."""

import re
from typing import Any, List, Dict, Optional
from urllib.parse import quote_plus, unquote
import requests
from bs4 import BeautifulSoup
from langchain_community.tools import YouTubeSearchTool as LangChainYouTubeTool

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class YouTubeSearchTool(BaseTool):
    """Search YouTube videos and get video information."""
    
    def __init__(self):
        super().__init__()
        self.youtube_tool = LangChainYouTubeTool()
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="youtube_search",
            description="Search YouTube videos. Format: 'search query' or 'search query, number_of_results' (max 10)",
            category="entertainment",
            version="1.0.0",
            author="System",
            requires_api_key=False,
            tags=["youtube", "video", "search", "entertainment", "tutorial", "music"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        # Handle LangChain dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input."""
        # Handle LangChain dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        input_str = str(input_data).strip()
        
        # Check if number of results is specified
        parts = input_str.rsplit(',', 1)
        if len(parts) == 2 and parts[1].strip().isdigit():
            query = parts[0].strip()
            num_results = min(int(parts[1].strip()), 10)  # Max 10 results
        else:
            query = input_str
            num_results = 5  # Default
        
        return {
            "query": query,
            "num_results": num_results
        }
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        # Handle LangChain's dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return super().run(input_data)
    
    def _extract_video_info(self, video_url: str) -> Dict[str, str]:
        """Extract video ID and create full URL."""
        video_id = None
        
        # Handle different YouTube URL formats
        if "youtube.com/shorts/" in video_url:
            # Extract ID from shorts URL
            match = re.search(r'shorts/([a-zA-Z0-9_-]+)', video_url)
            if match:
                video_id = match.group(1)
        elif "youtube.com/watch?v=" in video_url:
            # Extract from regular watch URL
            match = re.search(r'v=([a-zA-Z0-9_-]+)', video_url)
            if match:
                video_id = match.group(1)
        elif "/watch?v=" in video_url:
            # Handle partial URLs
            video_id = video_url.replace('/watch?v=', '').split('&')[0]
        else:
            # Assume it's already a video ID
            video_id = video_url.strip('/')
        
        if not video_id:
            video_id = video_url  # Fallback
        
        return {
            "video_id": video_id,
            "url": f"https://youtube.com/watch?v={video_id}",
            "short_url": f"https://youtu.be/{video_id}",
            "thumbnail": f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg",
            "thumbnail_medium": f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg",
            "embed_url": f"https://youtube.com/embed/{video_id}"
        }
    
    def _fetch_video_metadata(self, video_id: str) -> Dict[str, str]:
        """Fetch video title and description using web scraping."""
        try:
            # Try to get title from YouTube's oEmbed endpoint (no API key needed)
            oembed_url = f"https://www.youtube.com/oembed?url=https://youtube.com/watch?v={video_id}&format=json"
            response = requests.get(oembed_url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "title": data.get("title", "Video"),
                    "author": data.get("author_name", "Unknown"),
                    "author_url": data.get("author_url", "")
                }
        except:
            pass
        
        # Fallback: Generate title from search query
        return {
            "title": f"Video: {video_id}",
            "author": "YouTube Creator",
            "author_url": ""
        }
    
    def _search_youtube_metadata(self, query: str, num_results: int) -> List[Dict[str, Any]]:
        """Search YouTube and get video metadata."""
        try:
            # Use the LangChain tool to get video URLs
            search_input = f"{query},{num_results}"
            results_str = self.youtube_tool.run(search_input)
            
            # Parse the results
            import ast
            try:
                video_urls = ast.literal_eval(results_str)
            except:
                # Fallback parsing if ast.literal_eval fails
                video_urls = re.findall(r'[^\'",\[\]]+(?:youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)[^\'",\[\]]+', results_str)
                if not video_urls:
                    # Try simpler pattern
                    video_urls = re.findall(r'/watch\?v=[a-zA-Z0-9_-]+|/shorts/[a-zA-Z0-9_-]+', results_str)
            
            videos = []
            for i, url in enumerate(video_urls[:num_results], 1):
                video_info = self._extract_video_info(url)
                metadata = self._fetch_video_metadata(video_info["video_id"])
                
                videos.append({
                    "position": i,
                    "title": metadata["title"],
                    "author": metadata["author"],
                    "author_url": metadata["author_url"],
                    "video_id": video_info["video_id"],
                    "url": video_info["url"],
                    "short_url": video_info["short_url"],
                    "thumbnail": video_info["thumbnail"],
                    "thumbnail_medium": video_info["thumbnail_medium"],
                    "embed_url": video_info["embed_url"],
                    "description": f"Search result #{i} for '{query}' - Click to watch on YouTube",
                    "search_query": query
                })
            
            return videos
            
        except Exception as e:
            print(f"[YouTubeSearchTool] Search error: {e}")
            return []
    
    def _execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute YouTube search."""
        query = params["query"]
        num_results = params["num_results"]
        
        print(f"[YouTubeSearchTool] Searching for: '{query}' (max {num_results} results)")
        
        videos = self._search_youtube_metadata(query, num_results)
        
        if videos:
            return {
                "status": "success",
                "query": query,
                "requested_results": num_results,
                "found_results": len(videos),
                "videos": videos
            }
        else:
            return {
                "status": "error",
                "message": f"No videos found for: {query}"
            }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display with embedded thumbnails and better formatting."""
        if result["status"] == "error":
            return f"❌ {result['message']}"
        
        # Create HTML-formatted output for better display
        output = []
        output.append(f"## 🎥 YouTube Search Results for '{result['query']}'")
        output.append(f"*Found {result['found_results']} videos*")
        output.append("")
        
        for video in result["videos"]:
            # Create a formatted video entry with embedded thumbnail
            output.append(f"### {video['position']}. {video['title']}")
            
            # Add author info if available
            if video['author'] != "YouTube Creator":
                output.append(f"*by {video['author']}*")
            
            output.append("")
            
            # Embed thumbnail as an image
            output.append(f"![{video['title']}]({video['thumbnail_medium']})")
            
            output.append("")
            
            # Add description
            output.append(f"📝 {video['description']}")
            
            output.append("")
            
            # Add links with icons
            output.append(f"🎬 **[Watch on YouTube]({video['url']})**")
            output.append(f"📱 **[Short Link]({video['short_url']})**")
            output.append(f"🔗 **[Embed Link]({video['embed_url']})**")
            
            output.append("")
            output.append("---")
            output.append("")
        
        output.append("💡 **Tips:**")
        output.append("- Click on any link to watch the video")
        output.append("- Right-click on thumbnails to save images")
        output.append("- Use embed links to add videos to your website")
        
        return "\n".join(output)