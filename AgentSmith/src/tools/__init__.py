"""Tools module with automatic discovery."""

from .registry import ToolRegistry, register_tool
from .base import BaseTool, ToolMetadata
from .config_loader import get_tool_config_loader, reload_tool_config
from .current_time import CurrentTimeTool  # Explicitly import the current time tool

# Auto-discover all tools in the package
ToolRegistry.auto_discover()


def get_all_tools():
    """Get all registered tools."""
    return ToolRegistry.get_all_tools()


def get_enabled_tools():
    """Get only enabled tools based on configuration."""
    return ToolRegistry.get_enabled_tools()


def get_tools_by_category(category: str):
    """Get tools filtered by category."""
    return ToolRegistry.get_tools_by_category(category)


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


def list_enabled_tools():
    """List enabled tool names and descriptions."""
    tools = []
    for tool in ToolRegistry.get_enabled_tools():
        tools.append({
            "name": tool.name,
            "description": tool.description
        })
    return tools


def get_tool_config():
    """Get tool configuration loader."""
    return get_tool_config_loader()


def reload_config():
    """Reload tool configuration."""
    reload_tool_config()


__all__ = [
    "BaseTool",
    "ToolMetadata", 
    "register_tool",
    "get_all_tools",
    "get_tool_by_name",
    "list_available_tools",
    "CurrentTimeTool"  # Add CurrentTimeTool to __all__
]