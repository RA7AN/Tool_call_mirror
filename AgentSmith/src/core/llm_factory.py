"""Factory for initializing different LLM providers"""

import os
from typing import Optional, List, Any, Dict
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chat_models.base import BaseChatModel
from langchain.schema import HumanMessage, SystemMessage, AIMessage, ChatResult, ChatGeneration
from langchain.tools import BaseTool
from together import Together
from pydantic import Field, BaseModel, PrivateAttr
from .config import API_KEY_ENV_VARS, AGENT_CONFIG


class TogetherChatModel(BaseChatModel):
    """Custom chat model for Together AI"""
    
    model: str
    together_api_key: str
    temperature: float = 0.7
    tools: Optional[List[BaseTool]] = None
    _client: Together = PrivateAttr()
    
    def __init__(self, model: str, together_api_key: str, temperature: float = 0.7, tools: Optional[List[BaseTool]] = None):
        super().__init__(
            model=model,
            together_api_key=together_api_key,
            temperature=temperature,
            tools=tools
        )
        self._client = Together(api_key=together_api_key)
    
    @property
    def _llm_type(self) -> str:
        """Return the type of LLM."""
        return "together"
    
    def bind_tools(self, tools: List[BaseTool]) -> "TogetherChatModel":
        """Bind tools to the model.
        
        Args:
            tools: List of tools to bind to the model.
            
        Returns:
            A new instance of TogetherChatModel with tools bound.
        """
        # Create a new instance with the same configuration
        new_model = TogetherChatModel(
            model=self.model,
            together_api_key=self.together_api_key,
            temperature=self.temperature,
            tools=tools
        )
        
        return new_model
    
    def _generate(
        self,
        messages: List[Any],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a response from the model."""
        # Convert messages to Together AI format
        prompt = ""
        for message in messages:
            if isinstance(message, SystemMessage):
                prompt += f"System: {message.content}\n"
            elif isinstance(message, HumanMessage):
                prompt += f"Human: {message.content}\n"
            elif isinstance(message, AIMessage):
                prompt += f"Assistant: {message.content}\n"
        
        # Add final Human: prefix if not present
        if not prompt.endswith("Human: "):
            prompt += "Human: "
        
        # Call Together AI API
        response = self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=1000,
            stop=stop,
            **kwargs
        )
        
        # Create ChatGeneration
        message = AIMessage(content=response.choices[0].message.content)
        generation = ChatGeneration(message=message)
        
        # Return ChatResult
        return ChatResult(generations=[generation])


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
                return ChatGoogleGenerativeAI(
                    model=model_id,
                    google_api_key=api_key,
                    temperature=temperature
                )
            
            elif llm_type == "together":
                return TogetherChatModel(
                    model=model_id,
                    together_api_key=api_key,
                    temperature=temperature
                )
            
            else:
                raise ValueError(f"Unsupported LLM type: {llm_type}")
                
        except Exception as e:
            raise Exception(f"Failed to initialize {llm_type} LLM: {str(e)}")