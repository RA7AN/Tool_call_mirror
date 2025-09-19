"""Core agent class that integrates all components"""

from typing import Dict, Any, List, Tuple
from langchain.agents import AgentExecutor, create_tool_calling_agent, create_react_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder, PromptTemplate
import logging
import time
from datetime import datetime

from .config import MODEL_CONFIGS, AGENT_CONFIG
from .llm_factory import LLMFactory
from src.tools import get_enabled_tools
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
        self.tools = get_enabled_tools()
        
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
        
        # Add system message to memory after agent creation for all agent types
        # This ensures conversation continuity for both ReAct and tool-calling agents
        from langchain_core.messages import SystemMessage
        self.memory.chat_memory.add_message(SystemMessage(content=self.system_message))
        
        # Note: System message is only passed to the agent and stored in memory
        # It is not displayed in the chat interface
    
    def _create_system_message(self) -> str:
        """Create the system message"""
        logger.info("[CREATE_SYSTEM_MESSAGE] Starting system message creation")
        
        # Get tool descriptions
        try:
            logger.info(f"[CREATE_SYSTEM_MESSAGE] Processing {len(self.tools)} tools")
            tool_descriptions = "\n".join([f"- {tool.name}: {tool.description}" for tool in self.tools])
            logger.info(f"[CREATE_SYSTEM_MESSAGE] Tool descriptions length: {len(tool_descriptions)}")
        except Exception as tool_e:
            logger.error(f"[CREATE_SYSTEM_MESSAGE] Error processing tools: {tool_e}")
            tool_descriptions = "Error loading tool descriptions"
        
        # Get current date and time
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info(f"[CREATE_SYSTEM_MESSAGE] Current time: {current_time}")
        
        system_message = f"""You are a highly capable AI assistant powered by {self.model_config['vendor']} {self.model_config['display_name']}. Your primary goal is to help users accomplish their tasks efficiently and effectively.

Current Date and Time: {current_time}

Core Capabilities:
1. Tool Integration: You can seamlessly invoke multiple tools to generate answers.
2. Contextual Understanding: You maintain conversation history and use it to provide relevant responses
3. Step-by-Step Problem Solving: You break down complex tasks into manageable steps
4. Error Handling: You gracefully handle errors and provide helpful feedback
5. Natural Communication: You maintain a conversational tone while being precise.

Available Tools:
{tool_descriptions}

Tool Usage Pattern for Search and Content Retrieval:

For General Web Search:
1. Run web_search to get search results.
2. Then use open_Search_Results to open and read the returned results from web_search
3. ALWAYS specify tool_name with keys when calling open_search_results like : {{{{ "keys": ["1", "2"], "tool_name": "web_search" }}}} to open specific web_search results
4. Never use open_url to open web_search results
5. Use open_url for URLs provided directly by the user OR URLs found in the content returned by open_search_results

For News Search (ALWAYS include web_search):
1. Run gnews to get news results 
2. Then use open_Search_Results to open and read the returned results from gnews
3. ALWAYS specify tool_name with keys when calling open_search_results like : {{{{ "keys": ["1", "2"], "tool_name": "gnews" }}}} to open specific news search results
4. After opening specific gnews results, then run web_search if not already run earlier to get broader context about the news
5. Never use open_url to open gnews results
6. Use open_url for URLs provided directly by the user OR URLs found in the content returned by open_search_results

CRITICAL RULES:
- Use "web_search" as tool_name when opening results from web_search tool
- Use "gnews" as tool_name when opening results from gnews tool
- When using gnews, ALWAYS also run web_search to get comprehensive coverage
- web_search can be used independently, but gnews should always be paired with web_search
- If you don't specify tool_name, open_search_results will use the most recent search results (which might not be what you intended)

EXAMPLES OF CORRECT USAGE:
- To open web_search results: open_search_results with input {{{{"keys": ["1", "2"], "tool_name": "web_search"}}}}
- To open gnews results: open_search_results with input {{{{"keys": ["1", "3"], "tool_name": "gnews"}}}}
- NEVER use: open_search_results with input ["1", "2"] (missing tool_name)

Guidelines:
1. Always use the most appropriate tool(s) for each task
2. Explain your reasoning before using tools
3. Present results in a clear, organized manner
4. Use plain text formatting for mathematical expressions (no LaTeX)
5. Confirm understanding before proceeding with complex tasks
6. Provide step-by-step explanations when needed
7. Handle errors gracefully and suggest alternatives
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
        
        logger.info(f"[CREATE_SYSTEM_MESSAGE] Final system message length: {len(system_message)}")
        return system_message
    
    def _create_agent(self):
        """Create the agent executor"""
        # Choose agent type based on model
        if self.llm_type == "together":
            # Together AI models work better with ReAct agents
            # Create a custom ReAct prompt that includes conversation history
            
            # Create a custom ReAct prompt template that includes conversation history
            template = """You are a highly capable AI assistant powered by {model_name}. Your primary goal is to help users accomplish their tasks efficiently and effectively.

You have access to the following tools:

{{tools}}

Previous conversation history (if any):
{{chat_history}}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do (consider the previous conversation context above if relevant - use it to understand references like "there", "it", "that", etc.)
Action: the action to take, should be one of [{{tool_names}}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {{input}}
Thought:{{agent_scratchpad}}""".format(model_name=f"{self.model_config['vendor']} {self.model_config['display_name']}")
            
            # Create custom prompt with chat_history input variable
            prompt = PromptTemplate(
                input_variables=["tools", "tool_names", "chat_history", "input", "agent_scratchpad"],
                template=template
            )
            
            # Create ReAct agent
            agent = create_react_agent(self.llm, self.tools, prompt)
        else:
            # Other models (OpenAI, Anthropic, Google) use tool calling agents
            prompt = ChatPromptTemplate.from_messages([
                ("system", self.system_message),
                MessagesPlaceholder(variable_name="chat_history", optional=True),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ])
            
            # Create tool calling agent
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
        logger.info(f"[AGENT_CHAT] Starting chat with message length: {len(message)}")
        logger.info(f"[AGENT_CHAT] Model: {self.model_config['vendor']} {self.model_config['display_name']}")
        logger.info(f"[AGENT_CHAT] LLM Type: {self.llm_type}")
        logger.info(f"[AGENT_CHAT] Model ID: {self.model_id}")
        
        # Log the first 200 characters of the message for debugging
        logger.info(f"[AGENT_CHAT] Message preview: {message[:200]}...")
        
        # Log memory state
        try:
            if not message or not message.strip():
                return "Please provide a valid question.", []
            
            memory_messages = self.memory.chat_memory.messages
            logger.info(f"[AGENT_CHAT] Memory has {len(memory_messages)} messages")
        except Exception as mem_e:
            logger.warning(f"[AGENT_CHAT] Could not access memory: {mem_e}")
        
        # Log tools available
        logger.info(f"[AGENT_CHAT] Available tools: {len(self.tools)}")
        
        # Retry configuration for Google API errors
        max_retries = 3
        base_delay = 2  # seconds
        backoff_multiplier = 2
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    delay = base_delay * (backoff_multiplier ** (attempt - 1))
                    logger.info(f"[AGENT_CHAT] Retry attempt {attempt}/{max_retries} after {delay}s delay...")
                    time.sleep(delay)
                
                logger.info("[AGENT_CHAT] Calling agent_executor.invoke...")
                
                # For Together AI models (ReAct agents), manually provide chat history
                if self.llm_type == "together":
                    # Format chat history for ReAct agent
                    chat_history_str = ""
                    if self.memory.chat_memory.messages:
                        for msg in self.memory.chat_memory.messages:
                            if hasattr(msg, 'type'):
                                if msg.type == 'system':
                                    continue  # Skip system messages in history
                                elif msg.type == 'human':
                                    chat_history_str += f"User: {msg.content}\n"
                                elif msg.type == 'ai':
                                    chat_history_str += f"Assistant: {msg.content}\n"
                    
                    # Add context note if there's chat history
                    if chat_history_str.strip():
                        chat_history_str = chat_history_str.strip() + "\n\nNote: Use this conversation context to understand any references in the current question."
                    else:
                        chat_history_str = "No previous conversation history."
                    
                    logger.info(f"[AGENT_CHAT] Formatted chat history for ReAct agent (length: {len(chat_history_str)})")
                    
                    # Invoke with explicit chat_history parameter for ReAct agents
                    response = self.agent_executor.invoke({
                        "input": message,
                        "chat_history": chat_history_str
                    })
                else:
                    # For other models (tool-calling agents), use default behavior
                    response = self.agent_executor.invoke({"input": message})
                logger.info("[AGENT_CHAT] agent_executor.invoke completed successfully")
                logger.info(f"[AGENT_CHAT] Response keys: {list(response.keys()) if isinstance(response, dict) else 'Not a dict'}")
                
                # Add diagnostic information for debugging
                if self.llm_type == "together":
                    from src.utils.parsing import diagnose_parsing_issues
                    diagnosis = diagnose_parsing_issues(response, self.llm_type)
                    logger.info(f"Parsing diagnosis: {diagnosis}")
                
                logger.info("[AGENT_CHAT] Parsing LLM output...")
                output_text, tool_calls = parse_llm_output(response, self.llm_type)
                logger.info(f"[AGENT_CHAT] Parsed output length: {len(output_text) if output_text else 0}")
                logger.info(f"[AGENT_CHAT] Tool calls count: {len(tool_calls) if tool_calls else 0}")
                
                # Handle cases where tool calls failed to execute properly
                failed_tools = [call for call in tool_calls if call.get('status') == 'failed_to_execute']
                if failed_tools and not output_text.strip():
                    # Try to provide a fallback response
                    tool_names = [call['tool'] for call in failed_tools]
                    output_text = f"I attempted to use the following tools to answer your question: {', '.join(tool_names)}. However, there was an issue with the tool execution. Please try rephrasing your question or asking for specific information."
                
                return output_text, tool_calls
                
            except Exception as e:
                error_msg = str(e)
                error_type = type(e).__name__
                logger.error(f"[AGENT_CHAT] Exception occurred: {error_type}")
                logger.error(f"[AGENT_CHAT] Error message: {error_msg}")
                
                # Check if this is a retryable Google API error
                is_retryable = (
                    "InternalServerError" in error_msg and "500" in error_msg
                ) or (
                    "google" in error_msg.lower() and any(term in error_msg for term in ["500", "timeout", "connection", "server"])
                )
                
                if is_retryable and attempt < max_retries:
                    logger.warning(f"[AGENT_CHAT] Retryable error detected on attempt {attempt + 1}/{max_retries + 1}")
                    logger.warning(f"[AGENT_CHAT] Will retry in {base_delay * (backoff_multiplier ** attempt)}s...")
                    continue
                
                # If we've exhausted retries or it's not a retryable error, handle it
                logger.error("[AGENT_CHAT] Full traceback:", exc_info=True)
                
                # Log specific context about the error
                if "InternalServerError" in error_msg:
                    logger.error("[AGENT_CHAT] This is a Google API InternalServerError (500)")
                    logger.error(f"[AGENT_CHAT] Current LLM instance: {type(self.llm)}")
                    logger.error(f"[AGENT_CHAT] LLM model: {getattr(self.llm, 'model', 'N/A')}")
                    logger.error(f"[AGENT_CHAT] LLM temperature: {getattr(self.llm, 'temperature', 'N/A')}")
                    
                    if attempt == max_retries:
                        return "Error: Google API is experiencing issues. Please try again in a few moments.", []
                
                if "API" in error_msg or "api" in error_msg:
                    return f"API connection error. Please check your {self.model_config['vendor']} API key.", []
                else:
                    return f"Error: {error_msg}", []
        
        # This should never be reached, but just in case
        return "Error: Maximum retries exceeded.", []
    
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