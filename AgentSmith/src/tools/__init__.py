"""Tools module with automatic discovery."""

from .registry import ToolRegistry, register_tool
from .base import BaseTool, ToolMetadata
from .current_time import CurrentTimeTool  # Explicitly import the current time tool

# Auto-discover all tools in the package
ToolRegistry.auto_discover()


def get_all_tools():
    """Get all registered tools."""
    return ToolRegistry.get_all_tools()


def get_tool_by_name(name: str):
    """Get a specific tool by name."""
    return ToolRegistry.get_tool(name)


def list_available_tools():
    """List all available tool names and descriptions."""
    tools = []
    for tool in ToolRegistry.get_all_tools():
        tools.append({
            "name": tool.name,
            "description": tool.description
        })
    return tools


__all__ = [
    "BaseTool",
    "ToolMetadata", 
    "register_tool",
    "get_all_tools",
    "get_tool_by_name",
    "list_available_tools",
    "CurrentTimeTool"  # Add CurrentTimeTool to __all__
]