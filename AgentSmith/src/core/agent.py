"""Core agent class that integrates all components"""

from typing import Dict, Any, List, Tuple
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
import logging
from datetime import datetime

from .config import MODEL_CONFIGS, AGENT_CONFIG
from .llm_factory import LLMFactory
from src.tools import get_all_tools
from src.utils.parsing import parse_llm_output

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LangChainAgent:
    """Main agent class that handles different LLMs and tools"""
    
    def __init__(self, model_key: str, chat_manager=None):
        if model_key not in MODEL_CONFIGS:
            raise ValueError(f"Unknown model key: {model_key}")
        
        self.model_config = MODEL_CONFIGS[model_key]
        self.model_key = model_key
        self.llm_type = self.model_config["llm_type"]
        self.model_id = self.model_config["model_id"]
        self.chat_manager = chat_manager
        
        # Initialize components
        self.llm = LLMFactory.create_llm(self.llm_type, self.model_id)
        self.tools = get_all_tools()
        
        # Create system message first
        self.system_message = self._create_system_message()
        
        # Log system message
        logger.info("\n=== System Prompt ===\n%s\n===================", self.system_message)
        
        # Initialize memory with system message
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="output"
        )
        
        # Create agent with system message
        self.agent_executor = self._create_agent()
        
        # Add system message to memory after agent creation
        self.memory.chat_memory.add_message(
            {"role": "system", "content": self.system_message}
        )
        
        # Note: System message is only passed to the agent and stored in memory
        # It is not displayed in the chat interface
    
    def _create_system_message(self) -> str:
        """Create the system message"""
        # Get tool descriptions
        tool_descriptions = "\n".join([f"- {tool.name}: {tool.description}" for tool in self.tools])
        
        # Get current date and time
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        return f"""You are a highly capable AI assistant powered by {self.model_config['vendor']} {self.model_config['display_name']}. Your primary goal is to help users accomplish their tasks efficiently and effectively.

Current Date and Time: {current_time}

Core Capabilities:
1. Tool Integration: You can seamlessly combine multiple tools to solve complex problems
2. Contextual Understanding: You maintain conversation history and use it to provide relevant responses
3. Step-by-Step Problem Solving: You break down complex tasks into manageable steps
4. Error Handling: You gracefully handle errors and provide helpful feedback
5. Natural Communication: You maintain a conversational tone while being precise and professional

Available Tools:
{tool_descriptions}

Guidelines:
1. Always use the most appropriate tool(s) for each task
2. Explain your reasoning before using tools
3. Present results in a clear, organized manner
4. Use plain text formatting for mathematical expressions (no LaTeX)
5. Confirm understanding before proceeding with complex tasks
6. Provide step-by-step explanations when needed
7. Handle errors gracefully and suggest alternatives
8. Maintain a helpful and professional tone throughout
9. Format numbers and text properly:
   - Keep numbers on the same line as their labels
   - Use proper spacing between numbers and text
   - Format large numbers with commas (e.g., 1,234,567)
   - Keep decimal places consistent (e.g., $123.45)
   - Do not split numbers across lines
   - Do not use markdown formatting for numbers

Remember to:
- Be proactive in suggesting relevant tools
- Break down complex requests into manageable steps
- Verify information when needed
- Provide clear explanations for your actions
- Stay focused on the user's goals
"""
    
    def _create_agent(self):
        """Create the agent executor"""
        # Create prompt template with system message
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_message),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        # Create agent with the prompt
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