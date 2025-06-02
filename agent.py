import os
from typing import Dict, Any, List, Optional, Tuple
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import SystemMessage
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_community.utilities import OpenWeatherMapAPIWrapper
from langchain.tools import Tool
from datetime import datetime
import math
import re
import json

# LLM imports
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI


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
        # You can add OpenWeatherMap API key to .env if you want real weather data
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        
    def get_weather(self, location: str) -> str:
        """Get weather information for a location"""
        if self.api_key:
            try:
                weather = OpenWeatherMapAPIWrapper(openweathermap_api_key=self.api_key)
                return weather.run(location)
            except Exception as e:
                return f"Could not fetch weather data: {str(e)}"
        else:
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
    
    def __init__(self, llm_type: str, api_key: str, model_name: str):
        self.llm_type = llm_type.lower()
        self.api_key = api_key
        self.model_name = model_name
        
        # Initialize LLM based on type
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
    
    def _initialize_llm(self):
        """Initialize the appropriate LLM based on type"""
        try:
            if self.llm_type == "openai":
                return ChatOpenAI(
                    model=self.model_name,
                    api_key=self.api_key,
                    temperature=0.7
                )
            elif self.llm_type == "claude":
                return ChatAnthropic(
                    model=self.model_name,
                    api_key=self.api_key,
                    temperature=0.7,
                    anthropic_api_key=self.api_key
                )
            elif self.llm_type == "gemini":
                return ChatGoogleGenerativeAI(
                    model=self.model_name,
                    google_api_key=self.api_key,
                    temperature=0.7
                )
            else:
                raise ValueError(f"Unsupported LLM type: {self.llm_type}")
        except Exception as e:
            raise Exception(f"Failed to initialize {self.llm_type} LLM: {str(e)}")
    
    def _initialize_tools(self) -> List[Tool]:
        """Initialize all available tools"""
        tools = []
        
        # Search tool
        try:
            search = DuckDuckGoSearchRun()
            search_tool = Tool(
                name="web_search",
                description="Search the internet for current information, news, and facts. Use this when you need up-to-date information.",
                func=search.run
            )
            tools.append(search_tool)
        except Exception as e:
            print(f"Warning: Could not initialize search tool: {e}")
        
        # Calculator tool
        calc_tool = Tool(
            name="calculator",
            description="Perform mathematical calculations. Input should be a mathematical expression like '2+2' or '25*36'.",
            func=CalculatorTool.calculate
        )
        tools.append(calc_tool)
        
        # Weather tool
        weather_tool = Tool(
            name="weather",
            description="Get current weather information for any city or location. Input should be a city name.",
            func=WeatherTool().get_weather
        )
        tools.append(weather_tool)
        
        # Time tool
        time_tool = Tool(
            name="current_time",
            description="Get the current date and time. No input required.",
            func=lambda x: TimeTool.get_current_time()
        )
        tools.append(time_tool)
        
        return tools
    
    def _create_agent(self):
        """Create the agent executor"""
        # Get tool names for the system message
        tool_names = [tool.name for tool in self.tools]
        tool_descriptions = "\n".join([f"- {tool.name}: {tool.description}" for tool in self.tools])
        
        # Create system message with tool information
        system_message = f"""You are a helpful AI assistant with access to various tools. 
        
        You have access to the following tools:
        {tool_descriptions}
        
        Always use the appropriate tools when needed to provide accurate and up-to-date information.
        Be conversational and helpful. If you use a tool, explain what you're doing and interpret the results for the user.
        
        IMPORTANT: When presenting mathematical results or numbers, use plain text formatting only. 
        Do not use LaTeX formatting like \\(...\\) or $...$ - just write numbers and equations in plain text.
        For example, write "25 × 36 = 900" instead of "\\(25 \\times 36 = 900\\)".
        
        When using tools:
        - For calculations, use the calculator tool
        - For current information or news, use the web_search tool
        - For weather information, use the weather tool
        - For current time, use the current_time tool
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
        
        # Create agent executor with intermediate steps enabled
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3,
            return_intermediate_steps=True  # Enable to capture tool usage
        )
        
        return agent_executor
    
    def _clean_latex_formatting(self, text: str) -> str:
        """Remove LaTeX formatting from text"""
        # Remove inline math delimiters \(...\)
        text = re.sub(r'\\\((.*?)\\\)', r'\1', text)
        
        # Remove display math delimiters \[...\]
        text = re.sub(r'\\\[(.*?)\\\]', r'\1', text)
        
        # Remove $ delimiters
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
            r'\\theta': 'θ',
            r'\\alpha': 'α',
            r'\\beta': 'β',
            r'\\gamma': 'γ',
            r'\\delta': 'δ',
            r'\\frac{([^}]*)}{([^}]*)}': r'\1/\2',
            r'\\left\(': '(',
            r'\\right\)': ')',
            r'\\left\[': '[',
            r'\\right\]': ']',
            r'\\left\{': '{',
            r'\\right\}': '}',
            r'\\ ': ' ',
        }
        
        for latex, replacement in latex_replacements.items():
            text = re.sub(latex, replacement, text)
        
        # Clean up any remaining backslashes before common characters
        text = re.sub(r'\\([,.:;!?])', r'\1', text)
        
        return text
    
    def _parse_intermediate_steps(self, intermediate_steps: List) -> List[Dict[str, Any]]:
        """Parse intermediate steps to extract tool usage and thoughts"""
        parsed_steps = []
        
        for step in intermediate_steps:
            if isinstance(step, tuple) and len(step) >= 2:
                action = step[0]
                result = step[1]
                
                step_info = {
                    "type": "tool_use",
                    "timestamp": datetime.now().isoformat()
                }
                
                # Extract tool information
                if hasattr(action, 'tool'):
                    step_info["tool"] = action.tool
                    step_info["tool_input"] = getattr(action, 'tool_input', '')
                    step_info["tool_output"] = str(result)
                    
                    # Extract agent's reasoning if available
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
            
            # Extract intermediate steps if available
            if "intermediate_steps" in response:
                tool_calls = self._parse_intermediate_steps(response["intermediate_steps"])
            
            # Special handling for Claude's format
            if isinstance(output, list) and len(output) > 0:
                # If it's a list of dicts with 'text' key
                if isinstance(output[0], dict) and 'text' in output[0]:
                    output_text = output[0]['text']
                # If it's a list of strings
                elif isinstance(output[0], str):
                    output_text = output[0]
            # If output is a string that looks like a list representation
            elif isinstance(output, str) and output.startswith("[{") and output.endswith("}]"):
                try:
                    parsed = json.loads(output.replace("'", '"'))
                    if isinstance(parsed, list) and len(parsed) > 0 and 'text' in parsed[0]:
                        output_text = parsed[0]['text']
                except:
                    output_text = str(output)
            else:
                output_text = str(output)
            
            # Clean LaTeX formatting, especially for OpenAI responses
            if self.llm_type == "openai":
                output_text = self._clean_latex_formatting(output_text)
            
        else:
            output_text = str(response)
            # Clean LaTeX formatting for OpenAI
            if self.llm_type == "openai":
                output_text = self._clean_latex_formatting(output_text)
        
        return output_text, tool_calls
    
    def chat(self, message: str) -> Tuple[str, List[Dict[str, Any]]]:
        """Chat with the agent and return response with tool usage info"""
        try:
            # Invoke the agent
            response = self.agent_executor.invoke({
                "input": message
            })
            
            # Parse the output and tool calls
            output_text, tool_calls = self._parse_output(response)
            
            return output_text, tool_calls
                
        except Exception as e:
            # If there's an error, try to provide a helpful response
            error_msg = str(e)
            if "API" in error_msg or "api" in error_msg:
                return f"I apologize, but there seems to be an issue with the API connection. Please check your API key and try again. Error: {error_msg}", []
            elif "tool" in error_msg.lower():
                return f"I encountered an issue while using one of my tools. Let me try to answer your question without tools: {message}", []
            else:
                return f"I apologize, but I encountered an error while processing your request: {error_msg}", []
    
    def clear_memory(self):
        """Clear the conversation memory"""
        self.memory.clear()
    
    def load_memory(self, messages: List[Dict[str, str]]):
        """Load conversation history into memory"""
        self.memory.clear()
        for msg in messages:
            # Skip metadata entries
            if msg["role"] in ["user", "assistant"]:
                if msg["role"] == "user":
                    self.memory.chat_memory.add_user_message(msg["content"])
                else:
                    self.memory.chat_memory.add_ai_message(msg["content"])