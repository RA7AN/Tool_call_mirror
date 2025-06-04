"""GitHub search tool for finding repositories, issues, users, and code."""

import requests
import os
from typing import Any, Dict, List, Optional
from datetime import datetime

from .base import BaseTool, ToolMetadata
from .registry import register_tool
from dotenv import load_dotenv

@register_tool
class GitHubSearchTool(BaseTool):
    """Search GitHub for repositories, issues, users, and code."""
    
    def __init__(self):
        super().__init__()
        load_dotenv()  # Load environment variables from .env file
        self.api_key = os.getenv("GITHUB_TOKEN")
        if not self.api_key:
            raise ValueError("Invalid or missing GITHUB_TOKEN environment variable.")
        
        self.verify_token()
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="github_search",
            description="Search GitHub for repositories, issues, users, code, and other content",
            category="search",
            version="1.0.0",
            author="AgentSmith",
            requires_api_key=True,
            api_key_env_var="GITHUB_TOKEN",
            rate_limited=True,
            max_requests_per_minute=60,
            tags=["github", "search", "repositories", "code", "api"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate input data."""
        # Handle string input (convert to dict)
        if isinstance(input_data, str):
            return bool(input_data.strip())
        
        if not isinstance(input_data, dict):
            return False
        
        # Check for query in dict
        if "query" not in input_data:
            return False
        
        # Validate search type if provided
        search_type = input_data.get("type", "repositories")
        valid_types = ["repositories", "issues", "users", "code", "commits", "topics"]
        if search_type not in valid_types:
            return False
        
        return True
    
    def preprocess(self, input_data: Any) -> Any:
        """Preprocess input if needed."""
        # Convert string input to dict
        if isinstance(input_data, str):
            input_data = {"query": input_data.strip()}
        
        processed = {
            "query": input_data["query"],
            "type": input_data.get("type", "repositories"),
            "sort": input_data.get("sort", "stars"),  # Changed default to "stars" for better results
            "order": input_data.get("order", "desc"),
            "per_page": min(input_data.get("per_page", 10), 100),
            "page": input_data.get("page", 1)
        }
        
        # Add language filter if specified
        if "language" in input_data:
            processed["language"] = input_data["language"]
        
        # Add additional filters
        if "user" in input_data:
            processed["user"] = input_data["user"]
        if "org" in input_data:
            processed["org"] = input_data["org"]
        if "repo" in input_data:
            processed["repo"] = input_data["repo"]
            
        return processed
    
    def _execute(self, input_data: Any) -> Any:
        """
        Search GitHub using the REST API.
        
        Args:
            input_data: Preprocessed search parameters
            
        Returns:
            Search results from GitHub API (structured data for agent analysis)
        """
        base_url = "https://api.github.com/search"
        search_type = input_data["type"]
        
        # Build query string
        query_parts = [input_data["query"]]
        
        # Add filters to query
        if "language" in input_data:
            query_parts.append(f"language:{input_data['language']}")
        if "user" in input_data:
            query_parts.append(f"user:{input_data['user']}")
        if "org" in input_data:
            query_parts.append(f"org:{input_data['org']}")
        if "repo" in input_data:
            query_parts.append(f"repo:{input_data['repo']}")
        
        query_string = " ".join(query_parts)
        
        # Build request parameters
        params = {
            "q": query_string,
            "sort": input_data["sort"],
            "order": input_data["order"],
            "per_page": input_data["per_page"],
            "page": input_data["page"]
        }
        
        # Set up headers
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "AgentSmith-GitHub-Tool"
        }
        
        # Add auth token if available
        if self.api_key:
            headers["Authorization"] = f"token {self.api_key}"
        
        try:
            response = requests.get(
                f"{base_url}/{search_type}",
                params=params,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            raw_result = response.json()
            
            # Return structured data instead of formatted string
            return {
                "search_type": search_type,
                "query": query_string,
                "total_count": raw_result.get("total_count", 0),
                "results": self._extract_relevant_fields(raw_result.get("items", []), search_type),
                "metadata": {
                    "page": input_data["page"],
                    "per_page": input_data["per_page"],
                    "sort": input_data["sort"],
                    "order": input_data["order"]
                }
            }
            
        except requests.RequestException as e:
            raise Exception(f"GitHub API request failed: {str(e)}")
    
    def _extract_relevant_fields(self, items: List[Dict], search_type: str) -> List[Dict]:
        """Extract only relevant fields from GitHub API response."""
        extracted = []
        
        for item in items:
            if search_type == "repositories":
                extracted.append({
                    "name": item.get("full_name"),
                    "description": item.get("description"),
                    "stars": item.get("stargazers_count", 0),
                    "forks": item.get("forks_count", 0),
                    "language": item.get("language"),
                    "url": item.get("html_url"),
                    "topics": item.get("topics", []),
                    "updated_at": item.get("updated_at")
                })
            elif search_type == "users":
                extracted.append({
                    "username": item.get("login"),
                    "name": item.get("name"),
                    "bio": item.get("bio"),
                    "url": item.get("html_url"),
                    "public_repos": item.get("public_repos"),
                    "followers": item.get("followers")
                })
            elif search_type == "issues":
                extracted.append({
                    "title": item.get("title"),
                    "state": item.get("state"),
                    "author": item.get("user", {}).get("login"),
                    "url": item.get("html_url"),
                    "created_at": item.get("created_at"),
                    "labels": [label.get("name") for label in item.get("labels", [])]
                })
            elif search_type == "code":
                extracted.append({
                    "filename": item.get("name"),
                    "path": item.get("path"),
                    "repository": item.get("repository", {}).get("full_name"),
                    "url": item.get("html_url")
                })
            else:
                # Generic extraction
                extracted.append({
                    "name": item.get("name") or item.get("title"),
                    "url": item.get("html_url"),
                    "raw_item": item  # Fallback to full item
                })
        
        return extracted
    
    def postprocess(self, result: Any) -> str:
        """
        Convert structured result to human-readable format.
        This method is now primarily for debugging/logging purposes.
        The agent should work with the structured data from _execute.
        """
        if not result or not result.get("results"):
            return "No results found."
        
        results = result["results"]
        total_count = result.get("total_count", 0)
        search_type = result.get("search_type", "items")
        
        output = [f"GitHub search returned {total_count:,} {search_type} (showing top {len(results)})"]
        
        for i, item in enumerate(results[:5], 1):  # Limit to top 5 for summary
            if search_type == "repositories":
                output.append(f"{i}. {item['name']} ({item['stars']:,} ⭐) - {item.get('description', 'No description')[:100]}...")
            elif search_type == "users":
                output.append(f"{i}. {item['username']} - {item.get('bio', 'No bio')[:100]}...")
            else:
                name = item.get('name') or item.get('title') or 'Unknown'
                output.append(f"{i}. {name}")
        
        if len(results) > 5:
            output.append(f"... and {len(results) - 5} more results")
        
        return "\n".join(output)
    
    def verify_token(self):
        """Verify the GitHub API token by calling the /user endpoint."""
        try:
            response = requests.get(
                "https://api.github.com/user",
                headers={"Authorization": f"token {self.api_key}"},
                timeout=10
            )
            response.raise_for_status()
        except requests.RequestException:
            raise ValueError("Invalid or revoked GITHUB_TOKEN. Please re-check your credentials.")
    
    @property
    def returns_final_answer(self) -> bool:
        """Indicate this tool provides intermediate results for agent analysis."""
        return False


# Example usage:
# String input: "tensorflow"
# Dict input: {"query": "machine learning", "type": "repositories", "language": "python"}