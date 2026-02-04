"""Google Trends tool using LangChain's SerpApi integration."""

import os
from typing import Any, Dict
from langchain_community.tools.google_trends import GoogleTrendsQueryRun
from langchain_community.utilities.google_trends import GoogleTrendsAPIWrapper

from .base import BaseTool, ToolMetadata


class GoogleTrendsTool(BaseTool):
    """Google Trends analysis using SerpApi."""

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("SERPAPI_API_KEY")
        self.tool = None

        if self.api_key:
            try:
                # Set the API key in environment for LangChain to pick up
                os.environ["SERPAPI_API_KEY"] = self.api_key

                # Initialize without passing the key directly (it reads from env)
                api_wrapper = GoogleTrendsAPIWrapper()
                self.tool = GoogleTrendsQueryRun(api_wrapper=api_wrapper)
                print("[GoogleTrends] SerpApi tool initialized successfully")
            except Exception as e:
                print(f"[GoogleTrends] Failed to initialize: {e}")
                # Try alternative initialization
                try:
                    # Some versions might need this approach
                    self.tool = GoogleTrendsQueryRun()
                    print(
                        "[GoogleTrends] SerpApi tool initialized with alternative method"
                    )
                except Exception as e2:
                    print(
                        f"[GoogleTrends] Alternative initialization also failed: {e2}"
                    )

    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="google_trends",
            description="Analyze Google search trends. Just provide the search term or comma-separated terms to analyze trends.",
            category="analytics",
            version="2.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="SERPAPI_API_KEY",
            tags=["trends", "google", "analytics", "serpapi", "search", "marketing"],
        )

    def validate_input(self, input_data: Any) -> bool:
        """Validate input format."""
        # Handle LangChain dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]

        return isinstance(input_data, str) and len(input_data.strip()) > 0

    def preprocess(self, input_data: Any) -> str:
        """Extract the query."""
        # Handle LangChain dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]

        return str(input_data).strip()

    def run(self, input_data: Any) -> str:
        """Override run to handle LangChain's argument format."""
        # Handle LangChain's dict format
        if isinstance(input_data, dict):
            if "__arg1" in input_data:
                input_data = input_data["__arg1"]

        return super().run(input_data)

    def _parse_serpapi_result(self, result_text: str) -> Dict[str, Any]:
        """Parse the text result from SerpApi into structured data."""
        lines = result_text.split("\n")
        parsed = {
            "query": "",
            "date_range": {"from": "", "to": ""},
            "statistics": {},
            "trend_values": [],
            "related_queries": {"rising": [], "top": []},
        }

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith("Query:"):
                parsed["query"] = line.replace("Query:", "").strip()
            elif line.startswith("Date From:"):
                parsed["date_range"]["from"] = line.replace("Date From:", "").strip()
            elif line.startswith("Date To:"):
                parsed["date_range"]["to"] = line.replace("Date To:", "").strip()
            elif line.startswith("Min Value:"):
                parsed["statistics"]["min"] = line.replace("Min Value:", "").strip()
            elif line.startswith("Max Value:"):
                parsed["statistics"]["max"] = line.replace("Max Value:", "").strip()
            elif line.startswith("Average Value:"):
                parsed["statistics"]["average"] = line.replace(
                    "Average Value:", ""
                ).strip()
            elif line.startswith("Percent Change:"):
                parsed["statistics"]["percent_change"] = line.replace(
                    "Percent Change:", ""
                ).strip()
            elif line.startswith("Trend values:"):
                values_str = line.replace("Trend values:", "").strip()
                parsed["trend_values"] = [
                    v.strip() for v in values_str.split(",") if v.strip()
                ]
            elif line.startswith("Rising Related Queries:"):
                queries = line.replace("Rising Related Queries:", "").strip()
                parsed["related_queries"]["rising"] = [
                    q.strip() for q in queries.split(",") if q.strip()
                ]
            elif line.startswith("Top Related Queries:"):
                queries = line.replace("Top Related Queries:", "").strip()
                parsed["related_queries"]["top"] = [
                    q.strip() for q in queries.split(",") if q.strip()
                ]

        return parsed

    def _execute(self, query: str) -> Dict[str, Any]:
        """Execute Google Trends query using SerpApi."""
        if not self.api_key:
            return {
                "status": "error",
                "message": "SerpApi key not found. Please add SERPAPI_API_KEY to your .env file",
            }

        if not self.tool:
            # Try to reinitialize
            try:
                os.environ["SERPAPI_API_KEY"] = self.api_key
                api_wrapper = GoogleTrendsAPIWrapper()
                self.tool = GoogleTrendsQueryRun(api_wrapper=api_wrapper)
            except Exception as e:
                return {
                    "status": "error",
                    "message": f"Failed to initialize Google Trends tool: {str(e)}",
                }

        try:
            print(f"[GoogleTrends] Querying trends for: {query}")

            # Use the LangChain tool
            result = self.tool.run(query)

            # Parse the result
            parsed_data = self._parse_serpapi_result(result)

            return {
                "status": "success",
                "query": query,
                "raw_result": result,
                "parsed": parsed_data,
            }

        except Exception as e:
            error_msg = str(e)
            if "Invalid API key" in error_msg:
                return {
                    "status": "error",
                    "message": "Invalid SerpApi key. Please check your SERPAPI_API_KEY in .env file",
                }
            elif "limit" in error_msg.lower():
                return {
                    "status": "error",
                    "message": "SerpApi quota exceeded. Free tier allows 100 searches/month",
                }
            else:
                return {"status": "error", "message": f"Error: {error_msg}"}

    def postprocess(self, result: Dict[str, Any]) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json

        return json.dumps(result, indent=2)
