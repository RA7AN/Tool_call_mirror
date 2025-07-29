"""Base tool interface with metadata support."""

from abc import ABC, abstractmethod
from typing import Any, Optional, List, Type
from dataclasses import dataclass, field
from pydantic import BaseModel


@dataclass
class ToolMetadata:
    """Metadata for tools."""

    name: str
    description: str
    category: str = "general"
    version: str = "1.0.0"
    author: str = ""
    requires_api_key: bool = False
    api_key_env_var: Optional[str] = None
    rate_limited: bool = False
    max_requests_per_minute: Optional[int] = None
    tags: List[str] = field(default_factory=list)


class BaseTool(ABC):
    """Enhanced base class for all tools."""

    @property
    @abstractmethod
    def metadata(self) -> ToolMetadata:
        """Tool metadata."""
        pass

    @property
    def name(self) -> str:
        """Tool name from metadata."""
        return self.metadata.name

    @property
    def description(self) -> str:
        """Tool description from metadata."""
        return self.metadata.description

    @property
    def args_schema(self) -> Optional[Type[BaseModel]]:
        """Return the args schema for this tool. Override in subclasses if needed."""
        return getattr(self, "_args_schema", None)

    def _get_args_schema(self) -> Optional[Type[BaseModel]]:
        """Get the args schema. Can be overridden by subclasses."""
        return self.args_schema

    def validate_input(self, input_data: Any) -> bool:
        """Validate input before processing. Override for custom validation."""
        return True

    def preprocess(self, input_data: Any) -> Any:
        """Preprocess input before running. Override if needed."""
        return input_data

    def postprocess(self, result: Any) -> str:
        """Postprocess result before returning. Now returns JSON by default."""
        import json

        # If result is already a string and looks like an error message, keep it as is
        if isinstance(result, str) and (
            result.startswith("Error") or result.startswith("❌")
        ):
            return result

        # Try to return as JSON, fallback to string for backwards compatibility
        try:
            if isinstance(result, (dict, list)):
                return json.dumps(result, indent=2, default=str)
            elif hasattr(result, "__dict__"):
                return json.dumps(result.__dict__, indent=2, default=str)
            else:
                return json.dumps({"result": result}, indent=2, default=str)
        except (TypeError, ValueError):
            # If JSON serialization fails, fall back to string representation
            return str(result)

    @abstractmethod
    def _execute(self, input_data: Any) -> Any:
        """Execute the tool logic. Implement in subclasses."""
        pass

    def run(self, input_data: Any = None, **kwargs) -> str:
        """Run the tool with preprocessing and postprocessing."""
        try:
            # Handle both positional and keyword arguments
            if input_data is None and kwargs:
                # If no positional argument but kwargs provided, use kwargs as input
                input_data = kwargs
            elif input_data is None and not kwargs:
                # No input provided at all
                return f"No input provided for {self.name}"

            # Validate input
            if not self.validate_input(input_data):
                return f"Invalid input for {self.name}: {input_data}"

            # Preprocess
            processed_input = self.preprocess(input_data)

            # Execute
            result = self._execute(processed_input)

            # Postprocess
            return self.postprocess(result)

        except Exception as e:
            return f"Error in {self.name}: {str(e)}"
