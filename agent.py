import os
from typing import Dict, Any, List, Optional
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
        
        # Create agent executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3,
            return_intermediate_steps=False
        )
        
        return agent_executor
    
    def _parse_output(self, response):
        """Parse the output from different LLM formats"""
        if isinstance(response, dict):
            output = response.get("output", "")
            
            # Special handling for Claude's format
            if isinstance(output, list) and len(output) > 0:
                # If it's a list of dicts with 'text' key
                if isinstance(output[0], dict) and 'text' in output[0]:
                    return output[0]['text']
                # If it's a list of strings
                elif isinstance(output[0], str):
                    return output[0]
            # If output is a string that looks like a list representation
            elif isinstance(output, str) and output.startswith("[{") and output.endswith("}]"):
                try:
                    import json
                    parsed = json.loads(output.replace("'", '"'))
                    if isinstance(parsed, list) and len(parsed) > 0 and 'text' in parsed[0]:
                        return parsed[0]['text']
                except:
                    pass
            
            return str(output)
        else:
            return str(response)
    
    def chat(self, message: str) -> str:
        """Chat with the agent"""
        try:
            # For older versions of langchain, we might need to use 'input' key
            response = self.agent_executor.invoke({
                "input": message
            })
            
            # Parse the output properly
            return self._parse_output(response)
                
        except Exception as e:
            # If there's an error, try to provide a helpful response
            error_msg = str(e)
            if "API" in error_msg or "api" in error_msg:
                return f"I apologize, but there seems to be an issue with the API connection. Please check your API key and try again. Error: {error_msg}"
            elif "tool" in error_msg.lower():
                return f"I encountered an issue while using one of my tools. Let me try to answer your question without tools: {message}"
            else:
                return f"I apologize, but I encountered an error while processing your request: {error_msg}"
    
    def clear_memory(self):
        """Clear the conversation memory"""
        self.memory.clear()
    
    def load_memory(self, messages: List[Dict[str, str]]):
        """Load conversation history into memory"""
        self.memory.clear()
        for msg in messages:
            if msg["role"] == "user":
                self.memory.chat_memory.add_user_message(msg["content"])
            else:
                self.memory.chat_memory.add_ai_message(msg["content"])