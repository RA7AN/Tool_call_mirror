import streamlit as st
import os
from dotenv import load_dotenv
from agent import LangChainAgent
import time
import json
import traceback
from datetime import datetime
from typing import List, Dict, Any  # Add this import line


load_dotenv()

st.set_page_config(
    page_title="AI Assistant with Tools",
    page_icon="🤖",
    layout="wide"
)

# Enhanced CSS (keeping your original styling)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
    
    .stApp {
        font-family: 'Inter', sans-serif;
        background: linear-gradient(135deg, #232526 0%, #414345 100%);
    }
    
    .main-container {
        background: #f8f9fa;
        border-radius: 20px;
        margin: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        overflow: hidden;
    }
    
    .chat-header {
        background: linear-gradient(90deg, #232526, #414345);
        color: #fff;
        padding: 20px;
        text-align: center;
        font-size: 24px;
        font-weight: 600;
        letter-spacing: 1px;
    }
    
    .message-container {
        max-height: 60vh;
        overflow-y: auto;
        padding: 20px;
    }
    
    .user-msg {
        background: #0056b3;
        color: #fff;
        border-radius: 20px 20px 5px 20px;
        padding: 12px 16px;
        margin: 8px 0 8px auto;
        max-width: 70%;
        word-wrap: break-word;
        box-shadow: 0 2px 4px rgba(0,0,0,0.15);
        font-size: 16px;
    }
    
    .assistant-msg {
        background: #fff;
        color: #232526;
        border-radius: 20px 20px 20px 5px;
        padding: 12px 16px;
        margin: 8px auto 8px 0;
        max-width: 70%;
        word-wrap: break-word;
        box-shadow: 0 2px 4px rgba(0,0,0,0.10);
        font-size: 16px;
    }
    
    .tool-use-indicator {
        background: #e3f2fd;
        color: #1565c0;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 12px;
        margin-top: 4px;
        display: inline-block;
    }
    
    .tool-info {
        background: #e3f2fd;
        border-left: 4px solid #1976d2;
        padding: 10px;
        margin: 5px 0;
        border-radius: 4px;
        color: #232526;
    }
    
    .status-info {
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 8px;
        padding: 10px;
        margin: 10px 0;
        color: #856404;
    }
    
    .llm-info {
        background: #e8f5e8;
        border-left: 4px solid #4caf50;
        padding: 10px;
        margin: 10px 0;
        border-radius: 4px;
        color: #232526;
    }
    
    .stButton>button {
        background: linear-gradient(90deg, #232526, #414345);
        color: #fff;
        border: none;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
        margin: 4px 0;
        transition: background 0.2s;
    }
    .stButton>button:disabled {
        background: #bdbdbd;
        color: #fff;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    # Initialize chat histories for each LLM if not exists
    if "chat_histories" not in st.session_state:
        st.session_state.chat_histories = {
            "openai": [],
            "claude": [],
            "gemini": []
        }
    
    # Initialize agents cache
    if "agents" not in st.session_state:
        st.session_state.agents = {}
    
    if "current_llm" not in st.session_state:
        st.session_state.current_llm = None
    
    if "chat_stopped" not in st.session_state:
        st.session_state.chat_stopped = False

def get_current_messages():
    """Get messages for the current LLM"""
    if st.session_state.current_llm:
        return st.session_state.chat_histories[st.session_state.current_llm]
    return []

def set_current_messages(messages):
    """Set messages for the current LLM"""
    if st.session_state.current_llm:
        st.session_state.chat_histories[st.session_state.current_llm] = messages

def add_message_with_metadata(role: str, content: str, tool_calls: List[Dict] = None):
    """Add a message with metadata including tool calls"""
    message = {
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
        "llm": st.session_state.current_llm,
        "model": os.getenv(f"{st.session_state.current_llm.upper()}_MODEL")
    }
    
    # Add tool calls if any
    if tool_calls:
        message["tool_calls"] = tool_calls
    
    current_messages = get_current_messages()
    current_messages.append(message)
    set_current_messages(current_messages)

def create_agent(llm_type, api_key, model_name):
    """Create and return the agent for the selected LLM"""
    if not api_key:
        st.error(f"❌ Please set {llm_type.upper()}_API_KEY environment variable")
        st.info(f"Add your {llm_type.upper()} API key to the .env file: {llm_type.upper()}_API_KEY=your_key_here")
        return None
    
    if not model_name:
        st.error(f"❌ Please set {llm_type.upper()}_MODEL environment variable")
        st.info(f"Add your {llm_type.upper()} model to the .env file: {llm_type.upper()}_MODEL=model_name")
        return None
    
    try:
        with st.spinner(f"🔧 Initializing {llm_type.upper()} AI Agent with {model_name}..."):
            agent = LangChainAgent(llm_type, api_key, model_name)
            # Load existing chat history for this LLM
            existing_messages = st.session_state.chat_histories.get(llm_type, [])
            if existing_messages:
                agent.load_memory(existing_messages)
            st.success(f"✅ {llm_type.upper()} Agent ({model_name}) initialized successfully!")
            return agent
    except Exception as e:
        st.error(f"❌ Error creating agent: {str(e)}")
        st.info("Please check your API key, model name, and internet connection.")
        with st.expander("🔍 Show detailed error"):
            st.code(traceback.format_exc())
        return None

def format_tool_calls_display(tool_calls: List[Dict]) -> str:
    """Format tool calls for display"""
    if not tool_calls:
        return ""
    
    tools_used = []
    for call in tool_calls:
        tool_name = call.get('tool', 'Unknown')
        tools_used.append(f"🔧 {tool_name}")
    
    return " ".join(tools_used)

def main():
    initialize_session_state()
    
    # Header
    st.markdown('<div class="chat-header">🤖 AI Assistant with Tools</div>', 
                unsafe_allow_html=True)
    
    # Sidebar with tools info and controls
    with st.sidebar:
        st.header("🤖 Model Selection")
        
        # LLM selection
        llm_options = {
            "🧠 OpenAI GPT": "openai",
            "🎭 Claude": "claude", 
            "💎 Google Gemini": "gemini"
        }
        
        selected_llm_label = st.selectbox(
            "Choose Your AI Model", 
            list(llm_options.keys()), 
            key="llm_select"
        )
        selected_llm = llm_options[selected_llm_label]
        
        # Read API key and model name from env
        api_key = os.getenv(f"{selected_llm.upper()}_API_KEY")
        model_name = os.getenv(f"{selected_llm.upper()}_MODEL")
        
        # Display current model info
        if api_key and model_name:
            st.markdown(f'<div class="llm-info"><strong>Current Model:</strong> {model_name}<br><strong>Status:</strong> {"🟢 Ready" if api_key else "🔴 No API Key"}</div>', 
                       unsafe_allow_html=True)
        
        # Display chat history status
        current_messages = st.session_state.chat_histories.get(selected_llm, [])
        user_messages = [m for m in current_messages if m.get("role") == "user"]
        tool_uses = sum(1 for m in current_messages if m.get("tool_calls"))
        
        st.info(f"📝 Messages: {len(current_messages)} | 🔧 Tool uses: {tool_uses}")
        
        # If LLM selection changed
        if st.session_state.current_llm != selected_llm:
            st.session_state.current_llm = selected_llm
            st.session_state.chat_stopped = False
            st.rerun()
        
        st.markdown("---")
        st.header("🛠️ Available Tools")
        
        tools_info = [
            ("🔍 Web Search", "Find current information and news using DuckDuckGo"),
            ("🧮 Calculator", "Perform mathematical calculations safely"),
            ("🌤️ Weather", "Get weather information for any location"),
            ("🕒 Current Time", "Get current date and time")
        ]
        
        for tool_name, tool_desc in tools_info:
            st.markdown(f'<div class="tool-info"><strong>{tool_name}</strong><br>{tool_desc}</div>', 
                       unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Agent status
        agent_ready = selected_llm in st.session_state.agents and st.session_state.agents[selected_llm] is not None
        if agent_ready:
            st.success("🟢 Agent Ready")
        else:
            st.warning("🟡 Agent Not Initialized")
        
        # Controls
        st.subheader("🎛️ Controls")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Restart Agent", use_container_width=True):
                if selected_llm in st.session_state.agents:
                    del st.session_state.agents[selected_llm]
                st.session_state.chat_stopped = False
                st.rerun()
            
            if st.button("⏹️ Stop Chat", use_container_width=True):
                st.session_state.chat_stopped = True
                st.info("Chat stopped. Restart agent to continue.")
        
        with col2:
            if st.button("🗑️ Clear Current Chat", use_container_width=True):
                st.session_state.chat_histories[selected_llm] = []
                if selected_llm in st.session_state.agents and st.session_state.agents[selected_llm]:
                    st.session_state.agents[selected_llm].clear_memory()
                st.rerun()
            
            # Export chat button
            if st.button("💾 Export Chat", use_container_width=True):
                current_messages = get_current_messages()
                if current_messages:
                    export_data = {
                        "llm": selected_llm,
                        "model": model_name,
                        "export_timestamp": datetime.now().isoformat(),
                        "total_messages": len(current_messages),
                        "tool_uses": sum(1 for m in current_messages if m.get("tool_calls")),
                        "conversation": current_messages
                    }
                    json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
                    st.download_button(
                        label="📥 Download JSON",
                        data=json_str,
                        file_name=f"chat_{selected_llm}_{time.strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                else:
                    st.info("No chat history to export")
        
        # Clear all chats button
        if st.button("🗑️ Clear All Chat Histories", use_container_width=True, type="secondary"):
            st.session_state.chat_histories = {
                "openai": [],
                "claude": [],
                "gemini": []
            }
            st.session_state.agents = {}
            st.success("All chat histories cleared!")
            st.rerun()
        
        # Usage tips
        st.markdown("---")
        st.markdown("### 💡 Usage Tips")
        st.markdown("""
        - **Search**: "What's the latest news about AI?"
        - **Calculate**: "What's 15% of 250?"
        - **Weather**: "What's the weather in Tokyo?"
        - **Time**: "What time is it now?"
        - **Complex**: "Search for Bitcoin price and calculate 10% of it"
        """)
        
        # Chat history summary
        with st.expander("📊 Chat History Summary"):
            for llm, messages in st.session_state.chat_histories.items():
                llm_label = next((k for k, v in llm_options.items() if v == llm), llm)
                tool_count = sum(1 for m in messages if m.get("tool_calls"))
                st.markdown(f"**{llm_label}**: {len(messages)} messages, {tool_count} tool uses")
    
    # Initialize or get agent for current LLM
    if selected_llm not in st.session_state.agents and not st.session_state.chat_stopped:
        agent = create_agent(selected_llm, api_key, model_name)
        if agent:
            st.session_state.agents[selected_llm] = agent
            st.rerun()
    
    # Main chat interface
    if selected_llm not in st.session_state.agents or st.session_state.agents[selected_llm] is None:
        if not st.session_state.chat_stopped:
            st.warning("⚠️ Please configure your API keys and restart the agent to begin chatting.")
        return
    
    # Get current messages
    current_messages = get_current_messages()
    
    # Welcome message
    if not current_messages:
        welcome_msg = f"""
        👋 Hello! I'm your AI assistant powered by **{selected_llm.upper()}** with access to various tools.
        
        I can help you with:
        - 🔍 **Web Search**: Current information and news
        - 🧮 **Calculations**: Mathematical problems
        - 🌤️ **Weather**: Current conditions anywhere
        - 🕒 **Time**: Current date and time
        
        Just ask me anything! I can even combine multiple tools to answer complex questions.
        """
        add_message_with_metadata("assistant", welcome_msg)
        current_messages = get_current_messages()
    
    # Chat messages container
    messages_container = st.container()
    with messages_container:
        for i, msg in enumerate(current_messages):
            if msg.get("role") == "user":
                st.markdown(f'<div class="user-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
            elif msg.get("role") == "assistant":
                st.markdown(f'<div class="assistant-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
                # Show tool usage indicator if tools were used
                if msg.get("tool_calls"):
                    tools_display = format_tool_calls_display(msg["tool_calls"])
                    if tools_display:
                        st.markdown(f'<div class="tool-use-indicator">{tools_display}</div>', 
                                   unsafe_allow_html=True)
    
    # Chat input
    if st.session_state.chat_stopped:
        st.info("⏹️ Chat has been stopped. Please restart the agent to continue.")
    else:
        # Example prompts
        st.markdown("### 🚀 Quick Examples")
        col1, col2, col3, col4 = st.columns(4)
        
        example_prompts = [
            "What's 25 * 36?",
            "Latest AI news",
            "Weather in Paris",
            "Current time"
        ]
        
        for i, (col, prompt) in enumerate(zip([col1, col2, col3, col4], example_prompts)):
            with col:
                if st.button(prompt, key=f"example_{i}", use_container_width=True):
                    # Set the prompt in session state to be processed
                    st.session_state.pending_prompt = prompt
                    st.rerun()
        
        # Handle pending prompt from example buttons
        if hasattr(st.session_state, 'pending_prompt'):
            prompt = st.session_state.pending_prompt
            del st.session_state.pending_prompt
        else:
            prompt = st.chat_input("Ask me anything... 💬", key="main_input")
        
        if prompt:
            # Add user message
            add_message_with_metadata("user", prompt)
            
            # Show user message immediately
            with messages_container:
                st.markdown(f'<div class="user-msg">{prompt}</div>', unsafe_allow_html=True)
            
            # Process with agent
            with st.spinner(f"🤔 {selected_llm.upper()} is thinking..."):
                try:
                    response, tool_calls = st.session_state.agents[selected_llm].chat(prompt)
                    add_message_with_metadata("assistant", response, tool_calls)
                except Exception as e:
                    error_response = f"I apologize, but I encountered an error: {str(e)}"
                    add_message_with_metadata("assistant", error_response)
                    st.error("An error occurred while processing your request.")
            
            st.rerun()

if __name__ == "__main__":
    main()