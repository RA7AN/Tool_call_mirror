"""YouTube video summarization tool with enhanced robustness."""

import re
import time
import json
from typing import Any, Dict, List, Optional, Tuple
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled, 
    NoTranscriptFound,
    VideoUnavailable,
    # Remove TooManyRequests - it doesn't exist
)
import requests
from urllib.parse import parse_qs, urlparse

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class YouTubeSummarizerTool(BaseTool):
    """Summarize YouTube video content using transcripts."""
    
    def __init__(self):
        super().__init__()
        self.max_transcript_length = 10000
        self.max_retries = 3
        self.retry_delay = 2
        
        # User agent to avoid blocking
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="youtube_summarize",
            description="Summarize YouTube videos by extracting and analyzing transcripts. Provide a YouTube URL or video ID.",
            category="information",
            version="2.0.0",
            author="System",
            requires_api_key=False,
            tags=["youtube", "video", "summarize", "transcript", "content"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> Dict[str, Any]:
        """Parse the input to extract video ID."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        input_str = str(input_data).strip()
        
        # Extract video ID from various formats
        video_id = self._extract_video_id(input_str)
        
        return {
            "video_id": video_id,
            "original_input": input_str
        }
    
    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]
        
        return super().run(input_data)
    
    def _extract_video_id(self, url_or_id: str) -> str:
        """Extract video ID from YouTube URL or return ID if already provided."""
        # Remove any URL parameters first
        if '&' in url_or_id:
            url_or_id = url_or_id.split('&')[0]
        
        # Patterns for different YouTube URL formats
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/v/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/shorts/([a-zA-Z0-9_-]{11})',
            r'^([a-zA-Z0-9_-]{11})$'  # Just the ID
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)
        
        # Try parsing as URL
        try:
            parsed = urlparse(url_or_id)
            if parsed.hostname and 'youtube' in parsed.hostname:
                query_params = parse_qs(parsed.query)
                if 'v' in query_params:
                    return query_params['v'][0]
        except:
            pass
        
        # If no pattern matches, assume it's a video ID
        return url_or_id.strip()
    
    def _get_transcript_with_retry(self, video_id: str, attempt: int = 1) -> Tuple[Optional[str], str]:
        """Get transcript with retry logic."""
        try:
            print(f"[YouTubeSummarizer] Attempt {attempt} to fetch transcript for {video_id}")
            
            # Add delay between retries
            if attempt > 1:
                time.sleep(self.retry_delay * (attempt - 1))
            
            # Get list of available transcripts
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            
            # Try different language preferences
            language_preferences = [
                ['en', 'en-US', 'en-GB'],  # English variants
                ['en-*'],  # Any English
                []  # Any language
            ]
            
            transcript = None
            language = None
            
            for prefs in language_preferences:
                try:
                    if prefs:
                        # Try manual transcripts first
                        try:
                            transcript = transcript_list.find_manually_created_transcript(prefs)
                            language = f"{transcript.language} (Manual)"
                            break
                        except:
                            # Try generated transcripts
                            transcript = transcript_list.find_generated_transcript(prefs)
                            language = f"{transcript.language} (Auto-generated)"
                            break
                    else:
                        # Get any available transcript
                        for t in transcript_list:
                            transcript = t
                            language = getattr(t, 'language', 'Unknown')
                            if hasattr(t, 'is_generated'):
                                language += " (Auto-generated)" if t.is_generated else " (Manual)"
                            break
                except:
                    continue
            
            if not transcript:
                return None, "No suitable transcript found"
            
            # Fetch the transcript data
            transcript_data = transcript.fetch()
            
            if not transcript_data:
                return None, "Empty transcript data"
            
            # Combine text entries
            full_text = " ".join([
                entry.get('text', '').strip() 
                for entry in transcript_data 
                if entry.get('text', '').strip()
            ])
            
            if not full_text.strip():
                return None, "Transcript is empty"
            
            return full_text, language
            
        except VideoUnavailable:
            return None, "Video is unavailable or private"
        except TranscriptsDisabled:
            return None, "Transcripts/captions are disabled for this video"
        except NoTranscriptFound:
            return None, "No transcript available in any language"
        except Exception as e:
            error_msg = str(e)
            print(f"[YouTubeSummarizer] Error on attempt {attempt}: {error_msg}")
            
            # Check for rate limiting patterns
            if any(phrase in error_msg.lower() for phrase in ["too many", "rate limit", "429"]):
                if attempt < self.max_retries:
                    print(f"[YouTubeSummarizer] Rate limited, retrying in {self.retry_delay * attempt} seconds...")
                    return self._get_transcript_with_retry(video_id, attempt + 1)
                return None, "Too many requests - please try again later"
            
            # Check for XML parsing errors
            if "no element found" in error_msg or "xml" in error_msg.lower():
                if attempt < self.max_retries:
                    return self._get_transcript_with_retry(video_id, attempt + 1)
                return None, "YouTube returned invalid data - the video may be restricted or unavailable"
            
            if attempt < self.max_retries:
                return self._get_transcript_with_retry(video_id, attempt + 1)
            
            return None, f"Failed to fetch transcript after {attempt} attempts: {error_msg}"
    
    def _get_video_info_alternative(self, video_id: str) -> Dict[str, str]:
        """Alternative method to get video info using noembed."""
        try:
            # Try noembed as alternative to oEmbed
            noembed_url = f"https://noembed.com/embed?url=https://www.youtube.com/watch?v={video_id}"
            response = requests.get(noembed_url, headers=self.headers, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('title'):
                    return {
                        "title": data.get("title", "Unknown Video"),
                        "author": data.get("author_name", "Unknown"),
                        "thumbnail": data.get("thumbnail_url", f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg"),
                        "provider": "noembed"
                    }
        except:
            pass
        
        # Fallback to basic info
        return {
            "title": f"YouTube Video ({video_id})",
            "author": "YouTube Creator",
            "thumbnail": f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg",
            "provider": "fallback"
        }
    
    def _get_video_info(self, video_id: str) -> Dict[str, str]:
        """Get basic video information with fallback methods."""
        try:
            # Try YouTube oEmbed first
            oembed_url = f"https://www.youtube.com/oembed?url=https://youtube.com/watch?v={video_id}&format=json"
            response = requests.get(oembed_url, headers=self.headers, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "title": data.get("title", "Unknown Video"),
                    "author": data.get("author_name", "Unknown"),
                    "thumbnail": data.get("thumbnail_url", f"https://img.youtube.com/vi/{video_id}/mqdefault.jpg"),
                    "provider": "youtube_oembed"
                }
        except:
            pass
        
        # Try alternative method
        return self._get_video_info_alternative(video_id)
    
    def _validate_video_exists(self, video_id: str) -> bool:
        """Check if video exists by checking thumbnail availability."""
        try:
            # Check if thumbnail exists
            thumbnail_url = f"https://img.youtube.com/vi/{video_id}/default.jpg"
            response = requests.head(thumbnail_url, headers=self.headers, timeout=3)
            return response.status_code == 200
        except:
            return True  # Assume it exists if we can't check
    
    def _execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute YouTube video summarization with enhanced error handling."""
        video_id = params["video_id"]
        
        if not video_id:
            return {
                "status": "error",
                "message": "Could not extract video ID from input"
            }
        
        print(f"[YouTubeSummarizer] Processing video: {video_id}")
        
        # Validate video exists
        if not self._validate_video_exists(video_id):
            return {
                "status": "error",
                "message": "Video not found or invalid video ID",
                "video_id": video_id
            }
        
        # Get video info
        video_info = self._get_video_info(video_id)
        print(f"[YouTubeSummarizer] Video info retrieved via {video_info.get('provider', 'unknown')}")
        
        # Get transcript with retry logic
        transcript, language_or_error = self._get_transcript_with_retry(video_id)
        
        if not transcript:
            # Provide helpful error message with alternatives
            error_message = language_or_error
            
            suggestions = [
                "The video might not have captions/subtitles enabled",
                "The video might be private or age-restricted",
                "Try a different video with captions enabled",
                "YouTube might be temporarily blocking requests"
            ]
            
            return {
                "status": "error",
                "message": error_message,
                "video_id": video_id,
                "video_info": video_info,
                "suggestions": suggestions,
                "video_url": f"https://youtube.com/watch?v={video_id}"
            }
        
        # Successfully got transcript
        transcript_length = len(transcript)
        
        # Process transcript for summarization
        if transcript_length > self.max_transcript_length:
            # Smart chunking - prioritize beginning and end
            chunk_size = self.max_transcript_length // 3
            transcript_summary = (
                transcript[:chunk_size] + 
                "\n\n[... middle section omitted for brevity ...]\n\n" + 
                transcript[-chunk_size:]
            )
        else:
            transcript_summary = transcript
        
        return {
            "status": "success",
            "video_id": video_id,
            "video_info": video_info,
            "transcript": transcript_summary,
            "transcript_length": transcript_length,
            "language": language_or_error,
            "video_url": f"https://youtube.com/watch?v={video_id}"
        }
    
    def postprocess(self, result: Dict[str, Any]) -> str:
        """Format the result for display."""
        if result["status"] == "error":
            output = [f"❌ {result['message']}"]
            
            if result.get("suggestions"):
                output.append("\n💡 **Suggestions:**")
                for suggestion in result["suggestions"]:
                    output.append(f"• {suggestion}")
            
            if result.get("video_info"):
                output.append(f"\n**Video:** {result['video_info']['title']}")
                output.append(f"**URL:** {result.get('video_url', 'N/A')}")
            
            return "\n".join(output)
        
        output = []
        video_info = result["video_info"]
        
        # Header with video info
        output.append(f"## 📹 YouTube Video Transcript Retrieved\n")
        output.append(f"**Title:** {video_info['title']}")
        output.append(f"**Author:** {video_info['author']}")
        output.append(f"**Link:** {result['video_url']}")
        
        # Thumbnail
        if video_info.get('thumbnail'):
            output.append(f"\n![Video Thumbnail]({video_info['thumbnail']})\n")
        
        # Transcript info
        output.append(f"**Transcript Language:** {result.get('language', 'English')}")
        output.append(f"**Transcript Length:** {result['transcript_length']:,} characters")
        
        # Transcript content
        output.append("\n### 📝 Transcript Content\n")
        
        transcript = result['transcript']
        if len(transcript) > 1000:
            # Show a preview
            output.append("**Preview (first 1000 characters):**")
            output.append(f"```\n{transcript[:1000]}...\n```")
            output.append(f"\n*Full transcript is {result['transcript_length']:,} characters long. I'll now analyze and summarize the key points.*")
        else:
            output.append("**Full Transcript:**")
            output.append(f"```\n{transcript}\n```")
        
        output.append("\n---")
        output.append("*I'll now analyze this transcript and provide a comprehensive summary with key insights.*")
        
        return "\n".join(output)