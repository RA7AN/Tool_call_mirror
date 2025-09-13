# Tool Configuration System

This system allows you to selectively enable/disable tools for the AI assistant using a YAML configuration file.

## Quick Start

1. **Edit the configuration file**: `tool_config.yaml`
2. **Set tools to enabled/disabled**: Change `enabled: true/false` for each tool
3. **Restart the application**: The changes will take effect immediately

## Configuration File Structure

### Individual Tool Configuration

```yaml
tool_name:
  enabled: true/false          # Whether the tool is available
  description: "Tool description"
  category: "category_name"    # Tool category
  requires_api_key: true/false # Whether an API key is required
  api_key_env_var: "API_KEY"   # Environment variable name for API key
```

### Category Configuration

```yaml
categories:
  category_name:
    name: "Display Name"
    description: "Category description"
    enabled: true/false        # Enable/disable entire category
```

### Global Settings

```yaml
global_settings:
  enable_all_tools: true/false # Override all individual settings
  show_tool_stats: true/false  # Show tool statistics in UI
  max_tools: 0                 # Maximum tools to load (0 = no limit)
  tool_load_timeout: 30        # Tool loading timeout in seconds
```

## Available Tools

### Search & Information
- `web_search`: Search the web for current information
- `wikipedia`: Search Wikipedia for information
- `arxiv_papers`: Search academic papers on arXiv
- `pubmed`: Search medical literature on PubMed

### Financial
- `yahoo_finance`: Get stock prices, market data, and financial information

### Weather & Location
- `weather`: Get current weather information for any location
- `google_places`: Search for places, restaurants, and businesses

### Entertainment & Media
- `tmdb_movies`: Search for movies, TV shows, and entertainment content
- `youtube_search`: Search for YouTube videos
- `youtube_summarizer`: Summarize YouTube video content
- `steam`: Search for Steam games and gaming information

### Travel & Transportation
- `amadeus_travel`: Search for flights, hotels, and travel information

### Food & Recipes
- `mealdb_food`: Search for recipes and food information

### Utilities
- `calculator`: Perform mathematical calculations
- `current_time`: Get current date and time information
- `time_tool`: Convert time between timezones and formats

### Communication
- `email_sender`: Send emails (requires SMTP configuration)

### Development
- `github`: Search GitHub repositories and get code information

### Analytics & Trends
- `google_trends`: Get Google Trends data for search terms

## Configuration Examples

### Minimal Setup (Only Essential Tools)
```yaml
web_search:
  enabled: true
  category: "search"
  requires_api_key: false

calculator:
  enabled: true
  category: "utility"
  requires_api_key: false

current_time:
  enabled: true
  category: "utility"
  requires_api_key: false

# Disable all other tools
wikipedia:
  enabled: false
  # ... other tools disabled
```

### Disable Entire Categories
```yaml
categories:
  finance:
    enabled: false  # Disable all financial tools
  entertainment:
    enabled: false  # Disable all entertainment tools
```

### API Key Requirements
```yaml
weather:
  enabled: true
  requires_api_key: true
  api_key_env_var: "OPENWEATHER_API_KEY"  # Must be set in .env file
```

## Environment Variables

Some tools require API keys. Set these in your `.env` file:

```bash
# Weather
OPENWEATHER_API_KEY=your_openweather_api_key

# Google Places
GOOGLE_PLACES_API_KEY=your_google_places_api_key

# TMDB Movies
TMDB_API_KEY=your_tmdb_api_key

# Amadeus Travel
AMADEUS_API_KEY=your_amadeus_api_key
```

## UI Features

The tool configuration system includes a UI in the Streamlit sidebar that shows:

- **Tool Statistics**: Number of enabled/disabled tools
- **Enabled Tools List**: Quick view of available tools
- **Category Status**: Which categories are enabled/disabled
- **Reload Button**: Refresh configuration without restarting

## Advanced Usage

### Programmatic Access

```python
from src.tools import get_tool_config, get_enabled_tools

# Get configuration loader
config = get_tool_config()

# Check if a tool is enabled
if config.is_tool_enabled("web_search"):
    print("Web search is enabled")

# Get enabled tools
enabled_tools = get_enabled_tools()

# Get tool statistics
stats = config.get_tool_stats()
print(f"Enabled tools: {stats['enabled_tools']}")
```

### Reloading Configuration

```python
from src.tools import reload_config

# Reload configuration from file
reload_config()
```

## Troubleshooting

### Tool Not Available
1. Check if the tool is enabled in `tool_config.yaml`
2. Check if the tool's category is enabled
3. Check if required API keys are set in `.env`
4. Check the application logs for error messages

### Configuration Not Loading
1. Ensure `tool_config.yaml` exists in the AgentSmith directory
2. Check YAML syntax is valid
3. Use the "Reload Config" button in the UI

### API Key Issues
1. Verify the API key is set in your `.env` file
2. Check the environment variable name matches the configuration
3. Ensure the API key is valid and has proper permissions

## File Locations

- **Configuration File**: `tool_config.yaml`
- **Example Configuration**: `example_tool_config.yaml`
- **Configuration Loader**: `src/tools/config_loader.py`
- **UI Components**: `src/ui/tool_config_ui.py`
