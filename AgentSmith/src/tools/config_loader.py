"""Tool configuration loader for managing tool availability."""

import yaml
import os
from typing import Dict, List, Optional, Set
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ToolConfig:
    """Configuration for a single tool."""
    name: str
    enabled: bool
    description: str
    category: str
    requires_api_key: bool = False
    api_key_env_var: Optional[str] = None


@dataclass
class CategoryConfig:
    """Configuration for a tool category."""
    name: str
    description: str
    enabled: bool


class ToolConfigLoader:
    """Loads and manages tool configuration from YAML file."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize the configuration loader."""
        if config_path is None:
            # Default to tool_config.yaml in the AgentSmith directory
            config_path = Path(__file__).parent.parent.parent / "tool_config.yaml"
        
        self.config_path = Path(config_path)
        self._config_cache: Optional[Dict] = None
        self._tool_configs: Dict[str, ToolConfig] = {}
        self._category_configs: Dict[str, CategoryConfig] = {}
        self._global_settings: Dict = {}
        
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from YAML file."""
        try:
            if not self.config_path.exists():
                print(f"Warning: Tool config file not found at {self.config_path}")
                self._load_default_config()
                return
            
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self._config_cache = yaml.safe_load(file)
            
            self._parse_config()
            print(f"Loaded tool configuration from {self.config_path}")
            
        except Exception as e:
            print(f"Error loading tool configuration: {e}")
            self._load_default_config()
    
    def _load_default_config(self) -> None:
        """Load default configuration when file is not found."""
        print("Loading default tool configuration (all tools enabled)")
        self._config_cache = {
            "global_settings": {"enable_all_tools": True},
            "categories": {},
            # Add all tools as enabled by default
        }
        self._parse_config()
    
    def _parse_config(self) -> None:
        """Parse the loaded configuration."""
        if not self._config_cache:
            return
        
        # Parse global settings
        self._global_settings = self._config_cache.get("global_settings", {})
        
        # Parse categories
        categories = self._config_cache.get("categories", {})
        for cat_name, cat_data in categories.items():
            if isinstance(cat_data, dict):
                self._category_configs[cat_name] = CategoryConfig(
                    name=cat_data.get("name", cat_name),
                    description=cat_data.get("description", ""),
                    enabled=cat_data.get("enabled", True)
                )
        
        # Parse tool configurations
        for tool_name, tool_data in self._config_cache.items():
            if tool_name in ["global_settings", "categories"]:
                continue
            
            if isinstance(tool_data, dict) and "enabled" in tool_data:
                self._tool_configs[tool_name] = ToolConfig(
                    name=tool_name,
                    enabled=tool_data.get("enabled", True),
                    description=tool_data.get("description", ""),
                    category=tool_data.get("category", "utility"),
                    requires_api_key=tool_data.get("requires_api_key", False),
                    api_key_env_var=tool_data.get("api_key_env_var")
                )
    
    def is_tool_enabled(self, tool_name: str) -> bool:
        """Check if a tool is enabled."""
        # Check global setting first
        if not self._global_settings.get("enable_all_tools", True):
            return False
        
        # Check tool-specific setting
        tool_config = self._tool_configs.get(tool_name)
        if tool_config is None:
            # If tool not in config, default to enabled
            return True
        
        if not tool_config.enabled:
            return False
        
        # Check API key requirement
        if tool_config.requires_api_key and tool_config.api_key_env_var:
            api_key = os.getenv(tool_config.api_key_env_var)
            if not api_key:
                print(f"Warning: Tool '{tool_name}' requires API key '{tool_config.api_key_env_var}' but it's not set")
                return False
        
        return True
    
    def get_enabled_tools(self, all_tool_names: List[str]) -> List[str]:
        """Get list of enabled tool names from a list of all available tools."""
        enabled_tools = []
        
        for tool_name in all_tool_names:
            if self.is_tool_enabled(tool_name):
                enabled_tools.append(tool_name)
        
        return enabled_tools
    
    def get_tool_config(self, tool_name: str) -> Optional[ToolConfig]:
        """Get configuration for a specific tool."""
        return self._tool_configs.get(tool_name)
    
    def get_category_config(self, category_name: str) -> Optional[CategoryConfig]:
        """Get configuration for a specific category."""
        return self._category_configs.get(category_name)
    
    def get_all_categories(self) -> Dict[str, CategoryConfig]:
        """Get all category configurations."""
        return self._category_configs.copy()
    
    def get_global_settings(self) -> Dict:
        """Get global settings."""
        return self._global_settings.copy()
    
    def reload_config(self) -> None:
        """Reload configuration from file."""
        self._config_cache = None
        self._tool_configs.clear()
        self._category_configs.clear()
        self._global_settings.clear()
        self.load_config()
    
    def get_tool_stats(self) -> Dict:
        """Get statistics about tool configuration."""
        total_tools = len(self._tool_configs)
        enabled_tools = sum(1 for config in self._tool_configs.values() if config.enabled)
        disabled_tools = total_tools - enabled_tools
        
        category_stats = {}
        for category, config in self._category_configs.items():
            category_tools = [t for t in self._tool_configs.values() if t.category == category]
            category_stats[category] = {
                "enabled": config.enabled,
                "total_tools": len(category_tools),
                "enabled_tools": sum(1 for t in category_tools if t.enabled)
            }
        
        return {
            "total_tools": total_tools,
            "enabled_tools": enabled_tools,
            "disabled_tools": disabled_tools,
            "categories": category_stats,
            "global_settings": self._global_settings
        }


# Global instance
_tool_config_loader: Optional[ToolConfigLoader] = None


def get_tool_config_loader() -> ToolConfigLoader:
    """Get the global tool configuration loader instance."""
    global _tool_config_loader
    if _tool_config_loader is None:
        _tool_config_loader = ToolConfigLoader()
    return _tool_config_loader


def reload_tool_config() -> None:
    """Reload the tool configuration."""
    global _tool_config_loader
    if _tool_config_loader:
        _tool_config_loader.reload_config()
    else:
        _tool_config_loader = ToolConfigLoader()
