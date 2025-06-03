"""Core agent class that integrates all components"""

from typing import Dict, Any, List, Tuple
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from .config import MODEL_CONFIGS, AGENT_CONFIG
from .llm_factory import LLMFactory
from src.tools import get_all_tools
from src.utils.parsing import parse_llm_output


class LangChainAgent:
    """Main agent class that handles different LLMs and tools"""
    
    def __init__(self, model_key: str):
        if model_key not in MODEL_CONFIGS:
            raise ValueError(f"Unknown model key: {model_key}")
        
        self.model_config = MODEL_CONFIGS[model_key]
        self.model_key = model_key
        self.llm_type = self.model_config["llm_type"]
        self.model_id = self.model_config["model_id"]
        
        # Initialize components
        self.llm = LLMFactory.create_llm(self.llm_type, self.model_id)
        self.tools = get_all_tools()
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True
        )
        
        # Create agent
        self.agent_executor = self._create_agent()
    
    def _create_agent(self):
        """Create the agent executor"""
        # Get tool descriptions
        tool_descriptions = "\n".join([f"- {tool.name}: {tool.description}" for tool in self.tools])
        
        # Create system message
        system_message = f"""You are a helpful AI assistant powered by {self.model_config['vendor']} {self.model_config['display_name']}.
        
        You have access to the following tools:
        {tool_descriptions}
        
        Always use the appropriate tools when needed. Be conversational and helpful.
        When presenting mathematical results, use plain text formatting only (no LaTeX).
        """
        
        # Create prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        # Create agent
        agent = create_tool_calling_agent(self.llm, self.tools, prompt)
        
        # Create agent executor with configuration
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            **AGENT_CONFIG
        )
        
        return agent_executor
    
    def chat(self, message: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Chat with the agent and return response with tool usage info"""
        try:
            response = self.agent_executor.invoke({"input": message})
            output_text, tool_calls = parse_llm_output(response, self.llm_type)
            return output_text, tool_calls
        except Exception as e:
            error_msg = str(e)
            if "API" in error_msg or "api" in error_msg:
                return f"API connection error. Please check your {self.model_config['vendor']} API key.", []
            else:
                return f"Error: {error_msg}", []
    
    def clear_memory(self):
        """Clear the conversation memory"""
        self.memory.clear()
    
    def load_memory(self, messages: List[Dict[str, str]]):
        """Load conversation history into memory"""
        self.memory.clear()
        for msg in messages:
            if msg.get("role") == "user":
                self.memory.chat_memory.add_user_message(msg["content"])
            elif msg.get("role") == "assistant":
                self.memory.chat_memory.add_ai_message(msg["content"])