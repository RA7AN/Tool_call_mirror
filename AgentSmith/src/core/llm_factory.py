"""Factory for initializing different LLM providers"""

import os
from typing import Optional, List, Any, Dict
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_together import ChatTogether
from langchain_mistralai import ChatMistralAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage, ChatResult, ChatGeneration
from langchain.tools import BaseTool
from pydantic import Field, BaseModel, PrivateAttr
from .config import API_KEY_ENV_VARS, AGENT_CONFIG


class LLMFactory:
    """Factory class for creating LLM instances"""
    
    @staticmethod
    def create_llm(llm_type: str, model_id: str, api_key: Optional[str] = None):
        """Create and return the appropriate LLM instance"""
        
        # Get API key from environment if not provided
        if not api_key:
            env_var = API_KEY_ENV_VARS.get(llm_type)
            if env_var:
                api_key = os.getenv(env_var)
        
        if not api_key:
            raise ValueError(f"No API key found for {llm_type}")
        
        temperature = AGENT_CONFIG.get("temperature", 0.7)
        
        try:
            if llm_type == "openai":
                return ChatOpenAI(
                    model=model_id,
                    api_key=api_key,
                    temperature=temperature
                )
            
            elif llm_type == "claude":
                return ChatAnthropic(
                    model=model_id,
                    api_key=api_key,
                    temperature=temperature,
                    anthropic_api_key=api_key
                )
            
            elif llm_type == "gemini":
                print(f"[Gemini] Initializing with model: {model_id}")
                print(f"[Gemini] API Key length: {len(api_key)}")
                print(f"[Gemini] Temperature: {temperature}")
                
                # Add retry configuration and detailed logging
                try:
                    gemini_llm = ChatGoogleGenerativeAI(
                        model=model_id,
                        google_api_key=api_key,
                        temperature=temperature,
                        max_retries=10,
                        timeout=30
                    )
                    print(f"[Gemini] Successfully created LLM instance: {type(gemini_llm)}")
                    print(f"[Gemini] LLM model attribute: {getattr(gemini_llm, 'model', 'N/A')}")
                    return gemini_llm
                except Exception as gemini_e:
                    print(f"[Gemini] Error during LLM creation: {str(gemini_e)}")
                    print(f"[Gemini] Error type: {type(gemini_e).__name__}")
                    raise
            
            elif llm_type == "together":
                return ChatTogether(
                    model=model_id,
                    temperature=temperature,
                    max_tokens=None,
                    timeout=None,
                    max_retries=3,
                    together_api_key=api_key,
                )
            
            elif llm_type == "mistral":
                return ChatMistralAI(
                    model=model_id,
                    mistral_api_key=api_key,
                    temperature=temperature,
                    max_retries=3
                )
            
            else:
                raise ValueError(f"Unsupported LLM type: {llm_type}")
                
        except Exception as e:
            print(f"[LLMFactory] Error initializing {llm_type}: {str(e)}")
            print(f"[LLMFactory] Model ID: {model_id}")
            print(f"[LLMFactory] API Key present: {bool(api_key)}")
            raise Exception(f"Failed to initialize {llm_type} LLM: {str(e)}")