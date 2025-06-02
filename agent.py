import os
from typing import List, Dict, Any
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, AIMessage
from langchain.memory import ConversationBufferMemory
import requests
import json
# Add OpenAI import
try:
    from langchain_openai import ChatOpenAI
except ImportError:
    ChatOpenAI = None
# Add Anthropic import
try:
    from langchain_anthropic import ChatAnthropic
except ImportError:
    ChatAnthropic = None

class LangChainAgent:
    def __init__(self, llm_type: str, api_key: str, model_name: str):
        # Initialize the LLM based on llm_type
        if llm_type == "openai":
            if ChatOpenAI is None:
                raise ImportError("langchain_openai is not installed. Please install it to use OpenAI LLM.")
            self.llm = ChatOpenAI(
                openai_api_key=api_key,
                model=model_name,
                temperature=0.7
            )
            # Use ReAct agent
            self.agent_executor = self._create_agent()
        elif llm_type == "claude":
            if ChatAnthropic is None:
                raise ImportError("langchain_anthropic is not installed. Please install it to use Claude LLM.")
            self.llm = ChatAnthropic(
                anthropic_api_key=api_key,
                model=model_name,
                temperature=0.7
            )
            # Use a simple chat method for Gemini/Claude
            self.agent_executor = None
        else:  # Default to Gemini
            self.llm = ChatGoogleGenerativeAI(
                model=model_name,
                google_api_key=api_key,
                temperature=0.7,
                convert_system_message_to_human=True
            )
        
        # Initialize tools
        self.tools = self._create_tools()
        
        # Initialize conversation history
        self.conversation_history = []
    
    def _create_tools(self) -> List[Tool]:
        """Create a list of tools for the agent, based on ENABLED_TOOLS env variable"""
        enabled_tools = os.getenv("ENABLED_TOOLS", "web_search,calculator,weather,current_time").split(",")
        enabled_tools = [t.strip() for t in enabled_tools]
        tools = []
        if "web_search" in enabled_tools:
            def search_web(query: str) -> str:
                try:
                    return f"Search results for '{query}': This is a mock search result. To implement real search, integrate with APIs like Serper, SerpAPI, or Google Custom Search."
                except Exception as e:
                    return f"Error searching: {str(e)}"
            tools.append(Tool(
                name="web_search",
                description="Use this tool to search the web for current information, news, or facts",
                func=search_web
            ))
        if "calculator" in enabled_tools:
            def calculate(expression: str) -> str:
                try:
                    allowed_chars = set('0123456789+-*/.() ')
                    if all(c in allowed_chars for c in expression):
                        result = eval(expression)
                        return f"The result of {expression} is: {result}"
                    else:
                        return "Error: Invalid characters in expression. Only numbers and basic operators (+, -, *, /, parentheses) are allowed."
                except Exception as e:
                    return f"Error calculating: {str(e)}"
            tools.append(Tool(
                name="calculator",
                description="Use this tool to perform mathematical calculations and solve math problems",
                func=calculate
            ))
        if "weather" in enabled_tools:
            def get_weather(location: str) -> str:
                return f"Weather information for {location}: This is mock weather data. To get real weather, integrate with APIs like OpenWeatherMap or WeatherAPI."
            tools.append(Tool(
                name="weather",
                description="Use this tool to get weather information for a specific location",
                func=get_weather
            ))
        if "current_time" in enabled_tools:
            def get_current_time() -> str:
                from datetime import datetime
                current_time = datetime.now()
                return f"Current date and time: {current_time.strftime('%Y-%m-%d %H:%M:%S')}"
            tools.append(Tool(
                name="current_time",
                description="Use this tool to get the current date and time",
                func=get_current_time
            ))
        return tools
    
    def _create_agent(self):
        """Create the agent with tools using ReAct pattern"""
        
        # Create a ReAct prompt template
        prompt = PromptTemplate.from_template("""
You are a helpful AI assistant with access to various tools. Answer the human's questions as best you can.

You have access to the following tools:
{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Previous conversation:
{conversation_history}

Question: {input}
Thought: {agent_scratchpad}
""")
        
        # Create the ReAct agent
        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3
        )
    
    def chat(self, message: str) -> str:
        """Process a chat message and return response"""
        try:
            # Format conversation history
            history_str = "\n".join([
                f"Human: {h['human']}\nAssistant: {h['assistant']}" 
                for h in self.conversation_history[-3:]  # Keep last 3 exchanges
            ])
            
            response = self.agent_executor.invoke({
                "input": message,
                "conversation_history": history_str,
                "agent_scratchpad": ""
            })
            
            # Store conversation
            self.conversation_history.append({
                "human": message,
                "assistant": response["output"]
            })
            
            return response["output"]
            
        except Exception as e:
            error_msg = f"I encountered an error: {str(e)}"
            print(f"Agent error: {e}")  # For debugging
            return error_msg