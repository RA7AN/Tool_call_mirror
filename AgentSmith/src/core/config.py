"""Model configurations and constants"""

# Model configurations
MODEL_CONFIGS = {
    # OpenAI Models
    "openai_gpt-4o": {
        "vendor": "OpenAI",
        "display_name": "GPT-4o",
        "model_id": "gpt-4o",
        "llm_type": "openai"
    },
    "openai_gpt-4o-mini": {
        "vendor": "OpenAI",
        "display_name": "GPT-4o Mini",
        "model_id": "gpt-4o-mini",
        "llm_type": "openai"
    },
    "openai_gpt-4-turbo": {
        "vendor": "OpenAI",
        "display_name": "GPT-4 Turbo",
        "model_id": "gpt-4-turbo-preview",
        "llm_type": "openai"
    },
    "openai_gpt-3.5-turbo": {
        "vendor": "OpenAI",
        "display_name": "GPT-3.5 Turbo",
        "model_id": "gpt-3.5-turbo",
        "llm_type": "openai"
    },
    
    # Anthropic Models
    "claude_3.5-sonnet": {
        "vendor": "Anthropic",
        "display_name": "Claude 3.5 Sonnet",
        "model_id": "claude-3-5-sonnet-20241022",
        "llm_type": "claude"
    },
    "claude_3.5-haiku": {
        "vendor": "Anthropic",
        "display_name": "Claude 3.5 Haiku",
        "model_id": "claude-3-5-haiku-20241022",
        "llm_type": "claude"
    },
    "claude_3-opus": {
        "vendor": "Anthropic",
        "display_name": "Claude 3 Opus",
        "model_id": "claude-3-opus-20240229",
        "llm_type": "claude"
    },
    "claude_3-sonnet": {
        "vendor": "Anthropic",
        "display_name": "Claude 3 Sonnet",
        "model_id": "claude-3-sonnet-20240229",
        "llm_type": "claude"
    },
    "claude-3-7-sonnet": {
        "vendor": "Anthropic",
        "display_name": "Claude 3.7 Sonnet",
        "model_id": "claude-3-7-sonnet-latest",
        "llm_type": "claude"
    },
    
    # Google Models
    "gemini_2.0-flash": {
        "vendor": "Google",
        "display_name": "Gemini 2.0 Flash",
        "model_id": "gemini-2.0-flash-exp",
        "llm_type": "gemini"
    },
    "gemini_1.5-pro": {
        "vendor": "Google",
        "display_name": "Gemini 1.5 Pro",
        "model_id": "gemini-1.5-pro",
        "llm_type": "gemini"
    },
    "gemini_1.5-flash": {
        "vendor": "Google",
        "display_name": "Gemini 1.5 Flash",
        "model_id": "gemini-1.5-flash",
        "llm_type": "gemini"
    }
}

# API Key environment variable names
API_KEY_ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "claude": "CLAUDE_API_KEY",
    "gemini": "GEMINI_API_KEY"
}

# Agent configuration
AGENT_CONFIG = {
    "temperature": 0.7,
    "max_iterations": 10,
    "handle_parsing_errors": True,
    "verbose": True,
    "return_intermediate_steps": True
}