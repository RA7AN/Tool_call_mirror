"""Tool registry for automatic tool discovery and registration."""

from typing import Dict, List, Type, Optional
from langchain.tools import Tool, StructuredTool
import importlib
import os
from pathlib import Path

from .base import BaseTool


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
                if isinstance(attr, Tool) and hasattr(attr, "args_schema"):
                    structured_tool = attr
                    break

            if structured_tool:
                tools.append(structured_tool)
            else:
                # Try to get args schema from the tool instance
                args_schema = None
                if (
                    hasattr(tool_instance, "_args_schema")
                    and tool_instance._args_schema
                ):
                    args_schema = tool_instance._args_schema
                elif (
                    hasattr(tool_instance, "args_schema") and tool_instance.args_schema
                ):
                    args_schema = tool_instance.args_schema

                # Create StructuredTool if we have args_schema, otherwise basic Tool
                if args_schema:
                    print(
                        f"DEBUG: Creating StructuredTool for {tool_instance.name} with schema: {args_schema}"
                    )
                    langchain_tool = StructuredTool.from_function(
                        func=tool_instance.run,
                        name=tool_instance.name,
                        description=tool_instance.description,
                        args_schema=args_schema,
                    )
                else:
                    print(
                        f"DEBUG: Creating basic Tool for {tool_instance.name} (no schema)"
                    )
                    langchain_tool = Tool(
                        name=tool_instance.name,
                        description=tool_instance.description,
                        func=tool_instance.run,
                    )

                tools.append(langchain_tool)
        return tools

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
