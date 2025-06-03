# Adding New Tools

## Quick Start

1. Copy `tool_template.py.template` to `your_tool.py`
2. Implement your tool logic
3. Register with `@register_tool` decorator
4. That's it! The tool will be auto-discovered

## Step-by-Step Guide

### 1. Create a new file in `src/tools/`

```python
# src/tools/my_new_tool.py
from .base import BaseTool, ToolMetadata
from .registry import register_tool

@register_tool
class MyNewTool(BaseTool):
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="my_tool",
            description="What my tool does",
            category="utility"
        )
    
    def _execute(self, input_data):
        # Your tool logic here
        return f"Result: {input_data}"
2. Tool Categories

search: Web search, data lookup
math: Calculations, statistics
utility: General utilities
api: External API integrations
finance: Financial tools
weather: Weather related
time: Time/date utilities

3. Testing Your Tool
pythonCopy# test_my_tool.py
from src.tools import get_tool_by_name

tool_class = get_tool_by_name("my_tool")
tool = tool_class()
result = tool.run("test input")
print(result)
4. Advanced Features

API Keys: Set requires_api_key=True and api_key_env_var
Rate Limiting: Set rate_limited=True and max_requests_per_minute
Validation: Override validate_input()
Pre/Post Processing: Override preprocess() and postprocess()