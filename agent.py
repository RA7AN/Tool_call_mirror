import os
from typing import Dict, Any, List, Optional, Tuple
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.tools import DuckDuckGoSearchRun
from langchain.tools import Tool
from datetime import datetime
import math
import re
import json

# LLM imports
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI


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


class CalculatorTool:
    """Safe calculator tool for mathematical operations"""
    
    @staticmethod
    def calculate(expression: str) -> str:
        """Safely evaluate mathematical expressions"""
        try:
            # Remove any potentially dangerous characters
            safe_expression = re.sub(r'[^0-9+\-*/().\s]', '', expression)
            
            # Replace common math functions
            safe_expression = safe_expression.replace('^', '**')
            
            # Evaluate the expression safely
            result = eval(safe_expression, {"__builtins__": {}}, {"math": math})
            return f"Result: {result}"
        except Exception as e:
            return f"Error in calculation: {str(e)}"


class WeatherTool:
    """Weather information tool"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        
    def get_weather(self, location: str) -> str:
        """Get weather information for a location"""
        # Simulated weather data
        import random
        temps = range(15, 30)
        conditions = ["Sunny", "Partly Cloudy", "Cloudy", "Clear"]
        return f"Weather in {location}: {random.choice(conditions)}, {random.choice(temps)}°C"


class TimeTool:
    """Current time and date tool"""
    
    @staticmethod
    def get_current_time() -> str:
        """Get current date and time"""
        now = datetime.now()
        return f"Current date and time: {now.strftime('%Y-%m-%d %H:%M:%S')}"


class LangChainAgent:
    """Main agent class that handles different LLMs and tools"""
    
    def __init__(self, model_key: str):
        if model_key not in MODEL_CONFIGS:
            raise ValueError(f"Unknown model key: {model_key}")
        
        self.model_config = MODEL_CONFIGS[model_key]
        self.model_key = model_key
        self.llm_type = self.model_config["llm_type"]
        self.model_id = self.model_config["model_id"]
        
        # Get API key based on vendor
        self.api_key = self._get_api_key()
        
        # Initialize LLM
        self.llm = self._initialize_llm()
        
        # Initialize tools
        self.tools = self._initialize_tools()
        
        # Initialize memory
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True
        )
        
        # Create agent
        self.agent_executor = self._create_agent()
    
    def _get_api_key(self) -> str:
        """Get the appropriate API key based on LLM type"""
        if self.llm_type == "openai":
            return os.getenv("OPENAI_API_KEY")
        elif self.llm_type == "claude":
            return os.getenv("CLAUDE_API_KEY")
        elif self.llm_type == "gemini":
            return os.getenv("GEMINI_API_KEY")
        else:
            raise ValueError(f"No API key configuration for LLM type: {self.llm_type}")
    
    def _initialize_llm(self):
        """Initialize the appropriate LLM based on type"""
        if not self.api_key:
            raise ValueError(f"No API key found for {self.llm_type}")
        
        try:
            if self.llm_type == "openai":
                return ChatOpenAI(
                    model=self.model_id,
                    api_key=self.api_key,
                    temperature=0.7
                )
            elif self.llm_type == "claude":
                return ChatAnthropic(
                    model=self.model_id,
                    api_key=self.api_key,
                    temperature=0.7,
                    anthropic_api_key=self.api_key
                )
            elif self.llm_type == "gemini":
                return ChatGoogleGenerativeAI(
                    model=self.model_id,
                    google_api_key=self.api_key,
                    temperature=0.7
                )
            else:
                raise ValueError(f"Unsupported LLM type: {self.llm_type}")
        except Exception as e:
            raise Exception(f"Failed to initialize {self.model_config['vendor']} {self.model_config['display_name']}: {str(e)}")
    
    def _initialize_tools(self) -> List[Tool]:
        """Initialize all available tools"""
        tools = []
        
        # Search tool
        try:
            search = DuckDuckGoSearchRun()
            search_tool = Tool(
                name="web_search",
                description="Search the internet for current information, news, and facts.",
                func=search.run
            )
            tools.append(search_tool)
        except Exception as e:
            print(f"Warning: Could not initialize search tool: {e}")
        
        # Calculator tool
        calc_tool = Tool(
            name="calculator",
            description="Perform mathematical calculations.",
            func=CalculatorTool.calculate
        )
        tools.append(calc_tool)
        
        # Weather tool
        weather_tool = Tool(
            name="weather",
            description="Get weather information for any location.",
            func=WeatherTool().get_weather
        )
        tools.append(weather_tool)
        
        # Time tool
        time_tool = Tool(
            name="current_time",
            description="Get current date and time.",
            func=lambda x: TimeTool.get_current_time()
        )
        tools.append(time_tool)
        
        return tools
    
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
        
        # Create agent executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3,
            return_intermediate_steps=True
        )
        
        return agent_executor
    
    def _clean_latex_formatting(self, text: str) -> str:
        """Remove LaTeX formatting from text"""
        # Remove inline math delimiters
        text = re.sub(r'\\\((.*?)\\\)', r'\1', text)
        text = re.sub(r'\\\[(.*?)\\\]', r'\1', text)
        text = re.sub(r'\$([^\$]*)\$', r'\1', text)
        
        # Replace common LaTeX commands
        latex_replacements = {
            r'\\times': '×',
            r'\\cdot': '·',
            r'\\div': '÷',
            r'\\pm': '±',
            r'\\approx': '≈',
            r'\\neq': '≠',
            r'\\leq': '≤',
            r'\\geq': '≥',
            r'\\infty': '∞',
            r'\\sum': 'Σ',
            r'\\prod': 'Π',
            r'\\sqrt': '√',
            r'\\pi': 'π',
        }
        
        for latex, replacement in latex_replacements.items():
            text = re.sub(latex, replacement, text)
        
        return text
    
    def _parse_intermediate_steps(self, intermediate_steps: List) -> List[Dict[str, Any]]:
        """Parse intermediate steps to extract tool usage"""
        parsed_steps = []
        
        for step in intermediate_steps:
            if isinstance(step, tuple) and len(step) >= 2:
                action = step[0]
                result = step[1]
                
                step_info = {
                    "type": "tool_use",
                    "timestamp": datetime.now().isoformat()
                }
                
                if hasattr(action, 'tool'):
                    step_info["tool"] = action.tool
                    step_info["tool_input"] = getattr(action, 'tool_input', '')
                    step_info["tool_output"] = str(result)
                    
                    if hasattr(action, 'log'):
                        step_info["thought"] = action.log
                
                parsed_steps.append(step_info)
        
        return parsed_steps
    
    def _parse_output(self, response):
        """Parse the output from different LLM formats"""
        output_text = ""
        tool_calls = []
        
        if isinstance(response, dict):
            output = response.get("output", "")
            
            # Extract intermediate steps
            if "intermediate_steps" in response:
                tool_calls = self._parse_intermediate_steps(response["intermediate_steps"])
            
            # Handle different output formats
            if isinstance(output, list) and len(output) > 0:
                if isinstance(output[0], dict) and 'text' in output[0]:
                    output_text = output[0]['text']
                elif isinstance(output[0], str):
                    output_text = output[0]
            elif isinstance(output, str) and output.startswith("[{") and output.endswith("}]"):
                try:
                    parsed = json.loads(output.replace("'", '"'))
                    if isinstance(parsed, list) and len(parsed) > 0 and 'text' in parsed[0]:
                        output_text = parsed[0]['text']
                except:
                    output_text = str(output)
            else:
                output_text = str(output)
            
            # Clean LaTeX formatting for OpenAI models
            if self.llm_type == "openai":
                output_text = self._clean_latex_formatting(output_text)
            
        else:
            output_text = str(response)
            if self.llm_type == "openai":
                output_text = self._clean_latex_formatting(output_text)
        
        return output_text, tool_calls
    
    def chat(self, message: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Chat with the agent and return response with tool usage info"""
        try:
            response = self.agent_executor.invoke({"input": message})
            output_text, tool_calls = self._parse_output(response)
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
            if msg["role"] == "user":
                self.memory.chat_memory.add_user_message(msg["content"])
            elif msg["role"] == "assistant":
                self.memory.chat_memory.add_ai_message(msg["content"])