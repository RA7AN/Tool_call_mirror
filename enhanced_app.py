import streamlit as st
import os
from dotenv import load_dotenv
from agent import LangChainAgent
import time
import json

load_dotenv()

st.set_page_config(
    page_title="AI Assistant",
    page_icon="🤖",
    layout="wide"
)

# Enhanced CSS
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
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "agent" not in st.session_state:
        st.session_state.agent = None
    if "agent_initialized" not in st.session_state:
        st.session_state.agent_initialized = False
    if "chat_stopped" not in st.session_state:
        st.session_state.chat_stopped = False

def create_agent(llm_type, api_key, model_name):
    """Create and return the agent for the selected LLM"""
    if not api_key:
        st.error(f"❌ Please set {llm_type.upper()}_API_KEY environment variable")
        st.info(f"Add your {llm_type.upper()} API key to the .env file: {llm_type.upper()}_API_KEY=your_key_here")
        return None
    try:
        with st.spinner(f"🔧 Initializing {llm_type.upper()} AI Agent..."):
            agent = LangChainAgent(llm_type, api_key, model_name)
            st.success(f"✅ {llm_type.upper()} Agent initialized successfully!")
            return agent
    except Exception as e:
        st.error(f"❌ Error creating agent: {str(e)}")
        st.info("Please check your API key, model name, and internet connection.")
        return None

def main():
    initialize_session_state()
    
    # Header
    st.markdown('<div class="chat-header">🤖 AI Assistant with Tools</div>', 
                unsafe_allow_html=True)
    
    # Sidebar with tools info and controls
    with st.sidebar:
        st.header("🛠️ Available Tools")
        
        # LLM selection
        llm_options = {"Gemini": "gemini", "OpenAI": "openai", "Claude": "claude"}
        selected_llm_label = st.selectbox("Choose LLM", list(llm_options.keys()), key="llm_select")
        selected_llm = llm_options[selected_llm_label]
        
        # Read API key and model name from env
        api_key = os.getenv(f"{selected_llm.upper()}_API_KEY")
        model_name = os.getenv(f"{selected_llm.upper()}_MODEL")
        
        tools_info = [
            ("🔍 Web Search", "Find current information and news"),
            ("🧮 Calculator", "Perform mathematical calculations"),
            ("🌤️ Weather", "Get weather information"),
            ("🕒 Current Time", "Get current date and time")
        ]
        
        for tool_name, tool_desc in tools_info:
            st.markdown(f'<div class="tool-info"><strong>{tool_name}</strong><br>{tool_desc}</div>', 
                       unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Agent status
        if st.session_state.agent_initialized:
            st.success("🟢 Agent Ready")
        else:
            st.warning("🟡 Agent Not Initialized")
        
        # Controls
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("🔄 Restart Agent"):
                st.session_state.agent = None
                st.session_state.agent_initialized = False
                st.session_state.chat_stopped = False
                st.rerun()
        with col2:
            if st.button("🗑️ Clear Chat"):
                st.session_state.messages = []
                if st.session_state.agent:
                    st.session_state.agent.memory.clear()
                st.rerun()
        with col3:
            if st.button("⏹️ Stop Chat"):
                st.session_state.chat_stopped = True
                st.info("Chat stopped. Restart agent to continue.")
        
        # Export chat button
        if st.button("💾 Export Chat"):
            json_str = json.dumps(st.session_state.messages, indent=2, ensure_ascii=False)
            st.download_button(
                label="Download Chat as JSON",
                data=json_str,
                file_name="chat_trail.json",
                mime="application/json"
            )
        
        # Usage tips
        st.markdown("---")
        st.markdown("### 💡 Usage Tips")
        st.markdown("""
        - Ask me to search for current information
        - Request calculations or math problems
        - Ask about the weather in any city
        - Request the current time
        - I can combine multiple tools to answer complex questions!
        """)
    
    # Initialize agent if needed or if LLM selection changed
    if (not st.session_state.agent_initialized or
        'llm_type' not in st.session_state or
        st.session_state.llm_type != selected_llm):
        st.session_state.agent = create_agent(selected_llm, api_key, model_name)
        if st.session_state.agent:
            st.session_state.agent_initialized = True
            st.session_state.llm_type = selected_llm
            st.rerun()
        else:
            return
    
    # Welcome message
    if not st.session_state.messages:
        welcome_msg = """
        👋 Hello! I'm your AI assistant with access to various tools. 
        
        I can help you with:
        - 🔍 Searching for current information
        - 🧮 Performing calculations
        - 🌤️ Getting weather updates
        - 🕒 Providing current time
        
        Just ask me anything!
        """
        st.session_state.messages.append({"role": "assistant", "content": welcome_msg})
    
    # Chat messages container
    messages_container = st.container()
    with messages_container:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(f'<div class="user-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="assistant-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
    
    # Chat input
    if st.session_state.chat_stopped:
        st.info("⏹️ Chat has been stopped. Please restart the agent to continue.")
    else:
        if prompt := st.chat_input("Ask me anything... (e.g., 'What's 25 * 36?' or 'Search for latest AI news')"):
            # Add user message
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            # Show user message immediately
            with messages_container:
                st.markdown(f'<div class="user-msg">{prompt}</div>', 
                           unsafe_allow_html=True)
            
            # Get agent response
            with st.spinner("🤔 Processing your request..."):
                try:
                    response = st.session_state.agent.chat(prompt)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_response = f"I apologize, but I encountered an error: {str(e)}"
                    st.session_state.messages.append({"role": "assistant", "content": error_response})
            
            st.rerun()

if __name__ == "__main__":
    main()