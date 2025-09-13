"""Tool configuration UI components for Streamlit."""

import streamlit as st
import yaml
from typing import Dict, List, Optional
from pathlib import Path
from src.tools import get_tool_config, list_enabled_tools, list_available_tools, reload_config


def render_tool_config_sidebar():
    """Render tool configuration in the sidebar."""
    with st.sidebar:
        st.markdown("---")
        st.subheader("🔧 Tool Configuration")
        
        # Get tool configuration
        config_loader = get_tool_config()
        
        # Show tool statistics
        stats = config_loader.get_tool_stats()
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Enabled Tools", stats["enabled_tools"])
        with col2:
            st.metric("Total Tools", stats["total_tools"])
        
        # Tool configuration options
        if st.button("🔄 Reload Config", use_container_width=True):
            reload_config()
            st.rerun()
        
        # Show enabled tools
        with st.expander("📋 Enabled Tools", expanded=False):
            enabled_tools = list_enabled_tools()
            if enabled_tools:
                for tool in enabled_tools:
                    st.write(f"• **{tool['name']}**: {tool['description']}")
            else:
                st.write("No tools enabled")
        
        # Show tool categories (simplified - no category control)
        with st.expander("📂 Tool Categories", expanded=False):
            st.info("Category-level control has been removed. Use individual tool settings for fine-grained control.")


def render_tool_config_page():
    """Render a dedicated tool configuration page."""
    st.header("🔧 Tool Configuration")
    st.markdown("Configure which tools are available to the AI assistant.")
    
    # Get tool configuration
    config_loader = get_tool_config()
    
    # Create tabs for different configuration views
    tab1, tab2 = st.tabs(["📋 Tools", "⚙️ Settings"])
    
    with tab1:
        render_tools_tab(config_loader)
    
    with tab2:
        render_settings_tab(config_loader)


def render_tools_tab(config_loader):
    """Render the tools configuration tab."""
    st.subheader("Individual Tool Settings")
    
    # Get all available tools
    all_tools = list_available_tools()
    enabled_tools = list_enabled_tools()
    enabled_names = {tool['name'] for tool in enabled_tools}
    
    # Group tools by category
    tools_by_category = {}
    for tool in all_tools:
        tool_config = config_loader.get_tool_config(tool['name'])
        if tool_config:
            category = tool_config.category
            if category not in tools_by_category:
                tools_by_category[category] = []
            tools_by_category[category].append({
                'name': tool['name'],
                'description': tool['description'],
                'enabled': tool['name'] in enabled_names,
                'requires_api_key': tool_config.requires_api_key,
                'api_key_env_var': tool_config.api_key_env_var
            })
    
    # Render tools by category
    for category, tools in tools_by_category.items():
        with st.expander(f"📂 {category.title()}", expanded=True):
            for tool in tools:
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    status = "✅" if tool['enabled'] else "❌"
                    api_info = "🔑" if tool['requires_api_key'] else ""
                    st.write(f"{status} {api_info} **{tool['name']}**")
                    st.caption(tool['description'])
                    
                    if tool['requires_api_key'] and tool['api_key_env_var']:
                        api_key = st.session_state.get('env_vars', {}).get(tool['api_key_env_var'])
                        if not api_key:
                            st.warning(f"⚠️ Requires API key: {tool['api_key_env_var']}")
                
                with col2:
                    # Note: This is a display-only version. 
                    # For actual toggling, you'd need to implement config file editing
                    st.write("🔒 Config file only")


# Categories tab removed - using individual tool control only


def render_settings_tab(config_loader):
    """Render the global settings tab."""
    st.subheader("Global Settings")
    
    global_settings = config_loader.get_global_settings()
    
    # Display current settings
    st.write("**Current Settings:**")
    for key, value in global_settings.items():
        st.write(f"• **{key}**: {value}")
    
    # Show tool statistics
    stats = config_loader.get_tool_stats()
    
    st.subheader("Tool Statistics")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Tools", stats["total_tools"])
    with col2:
        st.metric("Enabled Tools", stats["enabled_tools"])
    with col3:
        st.metric("Disabled Tools", stats["disabled_tools"])
    
    # Category breakdown
    st.subheader("Category Breakdown")
    for cat_name, cat_stats in stats["categories"].items():
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**{cat_name.title()}**")
        with col2:
            st.write(f"Enabled: {cat_stats['enabled_tools']}/{cat_stats['total_tools']}")
        with col3:
            status = "✅" if cat_stats['enabled'] else "❌"
            st.write(f"Category: {status}")


def render_config_file_editor():
    """Render a simple config file editor."""
    st.subheader("📝 Edit Configuration File")
    
    config_path = Path(__file__).parent.parent.parent / "tool_config.yaml"
    
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as file:
            config_content = file.read()
        
        # Text area for editing
        edited_content = st.text_area(
            "Configuration YAML",
            value=config_content,
            height=400,
            help="Edit the tool configuration YAML file. Be careful with the syntax!"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save Configuration"):
                try:
                    # Validate YAML syntax
                    yaml.safe_load(edited_content)
                    
                    # Save the file
                    with open(config_path, 'w', encoding='utf-8') as file:
                        file.write(edited_content)
                    
                    # Reload configuration
                    reload_config()
                    
                    st.success("✅ Configuration saved and reloaded!")
                    st.rerun()
                    
                except yaml.YAMLError as e:
                    st.error(f"❌ Invalid YAML syntax: {e}")
                except Exception as e:
                    st.error(f"❌ Error saving configuration: {e}")
        
        with col2:
            if st.button("🔄 Reset to Default"):
                st.warning("This would reset to default configuration (not implemented)")
    
    else:
        st.error(f"Configuration file not found at: {config_path}")


def get_tool_config_summary() -> Dict:
    """Get a summary of tool configuration for display."""
    config_loader = get_tool_config()
    stats = config_loader.get_tool_stats()
    
    return {
        "total_tools": stats["total_tools"],
        "enabled_tools": stats["enabled_tools"],
        "disabled_tools": stats["disabled_tools"],
        "categories": len(stats["categories"]),
        "enabled_categories": sum(1 for cat in stats["categories"].values() if cat["enabled"])
    }
