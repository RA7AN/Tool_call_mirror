"""Model configurations and constants"""

# Model configurations
MODEL_CONFIGS = {
    # OpenAI Models
    "openai_gpt-4.1": {
        "vendor": "OpenAI",
        "display_name": "GPT-4.1",
        "model_id": "gpt-4.1",
        "llm_type": "openai"
    },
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
    "openai_gpt-5": {
        "vendor": "OpenAI",
        "display_name": "GPT-5",
        "model_id": "gpt-5",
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
    "claude-4-sonnet-20240307": {
        "vendor": "Anthropic",
        "display_name": "Claude 4 Sonnet",
        "model_id": "claude-4-sonnet-20250514",
        "llm_type": "claude"
    },
    
    # Google Models
    "gemini_2.5-flash": {
        "vendor": "Google",
        "display_name": "Gemini 2.5 Flash",
        "model_id": "gemini-2.5-flash-preview-05-20",
        "llm_type": "gemini"
    },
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
    },

    # Together AI Models
    "llama_4_maverick": {
        "vendor": "Together AI",
        "display_name": "Llama-4-Maverick-17B",
        "model_id": "meta-llama/llama-4-maverick-17b-128e-instruct-fp8",
        "llm_type": "together"
    },

    "qwen_2.5_vl": {
        "vendor": "Together AI",
        "display_name": "Qwen-2.5-72B",
        "model_id": "Qwen/Qwen2.5-72B-Instruct-Turbo",
        "llm_type": "together"
    },

    "kimi-k2-instruct": {
        "vendor": "Moonshot AI",
        "display_name": "Kimi-K2-Instruct",
        "model_id": "moonshotai/Kimi-K2-Instruct",
        "llm_type": "together"
    },

    # Mistral Models
    "mistral_large": {
        "vendor": "Mistral",
        "display_name": "Mistral Large",
        "model_id": "mistral-large-latest",
        "llm_type": "mistral"
    }
}

# API Key environment variable names
API_KEY_ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "claude": "CLAUDE_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "together": "TOGETHER_API_KEY",
    "mistral": "MISTRAL_API_KEY",
}

# Agent configuration
AGENT_CONFIG = {
    "temperature": 1,
    "max_iterations": 20,
    "handle_parsing_errors": True,
    "verbose": True,
    "return_intermediate_steps": True
}