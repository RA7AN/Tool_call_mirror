"""Tool registry for automatic tool discovery and registration."""

from typing import Dict, List, Type, Optional
from langchain.tools import Tool
import importlib
import os
from pathlib import Path

from .base import BaseTool
from .config_loader import get_tool_config_loader


class ToolRegistry:
    """Registry for managing and discovering tools."""
    
    _instance = None
    _tools: Dict[str, Type[BaseTool]] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def register(cls, tool_class: Type[BaseTool]) -> Type[BaseTool]:
        """Register a tool class."""
        tool_instance = tool_class()
        tool_name = tool_instance.name
        cls._tools[tool_name] = tool_class
        return tool_class
    
    @classmethod
    def get_tool(cls, name: str) -> Optional[Type[BaseTool]]:
        """Get a tool class by name."""
        return cls._tools.get(name)
    
    @classmethod
    def get_all_tools(cls) -> List[Tool]:
        """Get all registered tools as LangChain Tool instances."""
        tools = []
        for tool_class in cls._tools.values():
            tool_instance = tool_class()
            
            # Look for StructuredTool wrapper in the instance
            structured_tool = None
            for attr_name in dir(tool_instance):
                attr = getattr(tool_instance, attr_name)
                if isinstance(attr, Tool) and hasattr(attr, 'args_schema'):
                    structured_tool = attr
                    break
            
            if structured_tool:
                tools.append(structured_tool)
            else:
                # Fall back to base Tool if no StructuredTool wrapper found
                langchain_tool = Tool(
                    name=tool_instance.name,
                    description=tool_instance.description,
                    func=tool_instance.run
                )
                tools.append(langchain_tool)
        return tools
    
    @classmethod
    def get_enabled_tools(cls) -> List[Tool]:
        """Get only enabled tools based on configuration."""
        config_loader = get_tool_config_loader()
        tools = []
        
        for tool_class in cls._tools.values():
            tool_instance = tool_class()
            tool_name = tool_instance.name
            
            # Check if tool is enabled in configuration
            if not config_loader.is_tool_enabled(tool_name):
                continue
            
            # Look for StructuredTool wrapper in the instance
            structured_tool = None
            for attr_name in dir(tool_instance):
                attr = getattr(tool_instance, attr_name)
                if isinstance(attr, Tool) and hasattr(attr, 'args_schema'):
                    structured_tool = attr
                    break
            
            if structured_tool:
                tools.append(structured_tool)
            else:
                # Fall back to base Tool if no StructuredTool wrapper found
                langchain_tool = Tool(
                    name=tool_instance.name,
                    description=tool_instance.description,
                    func=tool_instance.run
                )
                tools.append(langchain_tool)
        
        return tools
    
    @classmethod
    def get_tools_by_category(cls, category: str) -> List[Tool]:
        """Get tools filtered by category (deprecated - use individual tool control)."""
        # This method is kept for backward compatibility but now just returns enabled tools
        # since category-level control has been removed
        return cls.get_enabled_tools()
    
    @classmethod
    def auto_discover(cls):
        """Automatically discover and register tools in the tools directory."""
        tools_dir = Path(__file__).parent
        
        for file in tools_dir.glob("*.py"):
            if file.name.startswith("_") or file.name in ["base.py", "registry.py"]:
                continue
            
            module_name = file.stem
            try:
                module = importlib.import_module(f"src.tools.{module_name}")
                # The module should auto-register tools when imported
            except Exception as e:
                print(f"Failed to import tool module {module_name}: {e}")


# Decorator for easy tool registration
def register_tool(cls: Type[BaseTool]) -> Type[BaseTool]:
    """Decorator to register a tool class."""
    return ToolRegistry.register(cls)