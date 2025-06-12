"""Calculator tool implementation."""

import math
import re
from typing import Any

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class CalculatorTool(BaseTool):
    """Safe calculator tool for mathematical operations."""
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="calculator",
            description="Perform mathematical calculations. Input should be a mathematical expression like '2+2' or '25*36'.",
            category="math",
            version="1.0.0",
            author="System",
            tags=["math", "calculation", "arithmetic"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate that input is a string."""
        return isinstance(input_data, str) and len(input_data.strip()) > 0
    
    def preprocess(self, input_data: Any) -> str:
        """Clean the mathematical expression."""
        # Remove any potentially dangerous characters
        safe_expression = re.sub(r'[^0-9+\-*/().\s]', '', str(input_data))
        # Replace common math notation
        safe_expression = safe_expression.replace('^', '**')
        return safe_expression
    
    def _execute(self, expression: str) -> float:
        """Execute the calculation."""
        # Evaluate the expression safely
        result = eval(expression, {"__builtins__": {}}, {"math": math})
        return result
    
    def postprocess(self, result: Any) -> str:
        """Return raw JSON data for the LLM to format as needed."""
        import json
        
        # Format result as clean number for JSON
        if isinstance(result, float) and result.is_integer():
            result_value = int(result)
        else:
            result_value = result
            
        return json.dumps({"result": result_value}, indent=2)