import streamlit as st
import os
from dotenv import load_dotenv
from agent import LangChainAgent, MODEL_CONFIGS
from database import ChatDatabase
import time
import json
import traceback
from datetime import datetime
from typing import List, Dict, Any
import uuid

load_dotenv()

st.set_page_config(
    page_title="AI Assistant with Tools",
    page_icon="🤖",
    layout="wide"
)

# Initialize database
db = ChatDatabase()

# Enhanced CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
    
    .stApp {
        font-family: 'Inter', sans-serif;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    }

    
    
    .chat-header {
        background: linear-gradient(90deg, #0f3460, #16213e);
        color: #fff;
        padding: 20px;
        text-align: center;
        font-size: 28px;
        font-weight: 600;
        letter-spacing: 1px;
        border-radius: 10px 10px 0 0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .user-msg {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #fff;
        border-radius: 20px 20px 5px 20px;
        padding: 12px 18px;
        margin: 10px 0 10px auto;
        max-width: 70%;
        word-wrap: break-word;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        font-size: 16px;
        animation: fadeIn 0.3s ease-in;
    }
    
    .assistant-msg {
        background: #ffffff;
        color: #1a1a2e;
        border-radius: 20px 20px 20px 5px;
        padding: 12px 18px;
        margin: 10px auto 10px 0;
        max-width: 70%;
        word-wrap: break-word;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        font-size: 16px;
        animation: fadeIn 0.3s ease-in;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .tool-use-indicator {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #fff;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 12px;
        margin: 4px 4px 0 0;
        display: inline-block;
        font-weight: 500;
    }
    
    .model-selector {
        background: #2d3748;
        border: 1px solid #4a5568;
        border-radius: 8px;
        color: #fff;
        padding: 8px;
        margin: 10px 0;
    }
    
    .status-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 12px;
        padding: 16px;
        margin: 10px 0;
        color: #fff;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .stButton>button {
        background: linear-gradient(90deg, #667eea, #764ba2);
        color: #fff;
        border: none;
        border-radius: 8px;
        padding: 8px 20px;
        font-weight: 600;
        margin: 4px 0;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.15);
    }
    
    .session-info {
        background: #2d3748;
        border-radius: 8px;
        padding: 8px 12px;
        margin: 4px 0;
        font-size: 14px;
        color: #e2e8f0;
        border: 1px solid #4a5568;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    
    if "current_model_key" not in st.session_state:
        st.session_state.current_model_key = None
    
    if "agents" not in st.session_state:
        st.session_state.agents = {}
    
    if "chat_stopped" not in st.session_state:
        st.session_state.chat_stopped = False
    
    if "messages" not in st.session_state:
        st.session_state.messages = {}
        
    if "first_prompt_used" not in st.session_state:
        st.session_state.first_prompt_used = False

def get_current_messages():
    """Get messages for the current model from database"""
    if st.session_state.current_model_key:
        if st.session_state.current_model_key not in st.session_state.messages:
            # Load from database
            messages = db.load_chat_history(st.session_state.current_model_key)
            st.session_state.messages[st.session_state.current_model_key] = messages
        return st.session_state.messages[st.session_state.current_model_key]
    return []

def add_message_with_metadata(role: str, content: str, tool_calls: List[Dict[str, Any]] = None):
    """Add a message with metadata and save to database"""
    model_config = MODEL_CONFIGS[st.session_state.current_model_key]
    message = {
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
        "llm_vendor": model_config["vendor"],
        "llm_model": model_config["display_name"],
        "model_key": st.session_state.current_model_key
    }
    
    if tool_calls:
        message["tool_calls"] = tool_calls
    
    # Add to session state
    if st.session_state.current_model_key not in st.session_state.messages:
        st.session_state.messages[st.session_state.current_model_key] = []
    
    messages = st.session_state.messages[st.session_state.current_model_key]
    messages.append(message)
    
    # Save to database
    db.save_message(
        st.session_state.current_model_key, 
        message, 
        st.session_state.session_id,
        len(messages) - 1
    )

def create_agent(model_key: str):
    """Create and return the agent for the selected model"""
    try:
        model_config = MODEL_CONFIGS[model_key]
        api_key = os.getenv(f"{model_config['llm_type'].upper()}_API_KEY")
        
        if not api_key:
            st.error(f"❌ Please set {model_config['llm_type'].upper()}_API_KEY in your .env file")
            return None
        
        with st.spinner(f"🔧 Initializing {model_config['vendor']} {model_config['display_name']}..."):
            agent = LangChainAgent(model_key)
            
            # Load existing messages
            existing_messages = get_current_messages()
            if existing_messages:
                agent.load_memory(existing_messages)
            
            st.success(f"✅ {model_config['vendor']} {model_config['display_name']} ready!")
            return agent
            
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        with st.expander("🔍 Show detailed error"):
            st.code(traceback.format_exc())
        return None

def format_tool_calls_display(tool_calls: List[Dict]) -> str:
    """Format tool calls for display"""
    if not tool_calls:
        return ""
    
    tools_html = ""
    for call in tool_calls:
        tool_name = call.get('tool', 'Unknown')
        tools_html += f'<span class="tool-use-indicator">🔧 {tool_name}</span>'
    
    return tools_html

def create_model_selector():
    """Create a grouped model selector"""
    # Group models by vendor
    vendors = {}
    for key, config in MODEL_CONFIGS.items():
        vendor = config["vendor"]
        if vendor not in vendors:
            vendors[vendor] = []
        vendors[vendor].append((key, config["display_name"]))
    
    # Create selection options
    options = []
    option_keys = []
    
    for vendor in sorted(vendors.keys()):
        for key, display_name in sorted(vendors[vendor], key=lambda x: x[1]):
            options.append(f"{vendor} | {display_name}")
            option_keys.append(key)
    
    # Get current selection index
    current_index = 0
    if st.session_state.current_model_key in option_keys:
        current_index = option_keys.index(st.session_state.current_model_key)
    
    selected_option = st.selectbox(
        "🤖 Select AI Model",
        options,
        index=current_index,
        key="model_selector"
    )
    
    selected_index = options.index(selected_option)
    return option_keys[selected_index]

def main():
    initialize_session_state()
    
    # Header
    st.markdown('<div class="chat-header">🤖 AgentSmith</div>', 
                unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🎛️ Control Panel")
        
        # Model selection
        selected_model_key = create_model_selector()
        
        # If model changed
        if st.session_state.current_model_key != selected_model_key:
            st.session_state.current_model_key = selected_model_key
            st.session_state.chat_stopped = False
            # Create new session for new model
            st.session_state.session_id = str(uuid.uuid4())
            st.rerun()
        
        if st.session_state.current_model_key:
            model_config = MODEL_CONFIGS[st.session_state.current_model_key]
            
            # Model info card
            st.markdown(f"""
            <div class="status-card">
                <h4 style="margin: 0;">Current Model</h4>
                <p style="margin: 4px 0;"><strong>{model_config['vendor']}</strong></p>
                <p style="margin: 4px 0;">{model_config['display_name']}</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Session info
        current_messages = get_current_messages()
        tool_uses = sum(1 for m in current_messages if m.get("tool_calls"))
        
        st.markdown(f"""
        <div class="session-info">
            📊 Messages: {len(current_messages)} | 🔧 Tool uses: {tool_uses}
        </div>
        """, unsafe_allow_html=True)
        
        # Agent status
        agent_ready = (st.session_state.current_model_key and 
                      st.session_state.current_model_key in st.session_state.agents and 
                      st.session_state.agents[st.session_state.current_model_key] is not None)
        
        if agent_ready:
            st.success("🟢 Agent Ready")
        else:
            st.warning("🟡 Agent Not Initialized")
        
        st.markdown("---")
        
        # Control buttons
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 New Chat", use_container_width=True):
                st.session_state.session_id = str(uuid.uuid4())
                if st.session_state.current_model_key in st.session_state.messages:
                    st.session_state.messages[st.session_state.current_model_key] = []
                if st.session_state.current_model_key in st.session_state.agents:
                    st.session_state.agents[st.session_state.current_model_key].clear_memory()
                st.rerun()
            
            if st.button("⏹️ Stop", use_container_width=True):
                st.session_state.chat_stopped = True
        
        with col2:
            if st.button("🗑️ Clear", use_container_width=True):
                if st.session_state.current_model_key:
                    db.delete_session(st.session_state.session_id)
                    if st.session_state.current_model_key in st.session_state.messages:
                        st.session_state.messages[st.session_state.current_model_key] = []
                    if st.session_state.current_model_key in st.session_state.agents:
                        st.session_state.agents[st.session_state.current_model_key].clear_memory()
                st.rerun()
            
            # Export button
            if st.button("💾 Export", use_container_width=True):
                current_messages = get_current_messages()
                if current_messages:
                    model_config = MODEL_CONFIGS[st.session_state.current_model_key]
                    export_data = {
                        "session_id": st.session_state.session_id,
                        "model": f"{model_config['vendor']} {model_config['display_name']}",
                        "export_timestamp": datetime.now().isoformat(),
                        "messages": current_messages
                    }
                    json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
                    st.download_button(
                        label="📥 Download",
                        data=json_str,
                        file_name=f"chat_{st.session_state.current_model_key}_{time.strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
        
        # Chat history
        st.markdown("---")
        with st.expander("📚 Recent Chats"):
            sessions = db.get_all_sessions()
            for session in sessions[:10]:  # Show last 10 sessions
                if session['model_key'] in MODEL_CONFIGS:
                    config = MODEL_CONFIGS[session['model_key']]
                    st.markdown(f"""
                    <div class="session-info">
                        <strong>{config['vendor']} {config['display_name']}</strong><br>
                        {session['message_count']} messages • {session['last_updated'][:10]}
                    </div>
                    """, unsafe_allow_html=True)
    
    # Main chat area
    if not st.session_state.current_model_key:
        st.info("👈 Please select a model from the sidebar to start chatting")
        return
    
    # Initialize agent if needed
    if (st.session_state.current_model_key not in st.session_state.agents and 
        not st.session_state.chat_stopped):
        agent = create_agent(st.session_state.current_model_key)
        if agent:
            st.session_state.agents[st.session_state.current_model_key] = agent
            st.rerun()
    
    # Check if agent is ready
    if (st.session_state.current_model_key not in st.session_state.agents or 
        st.session_state.agents[st.session_state.current_model_key] is None):
        if not st.session_state.chat_stopped:
            st.warning("⚠️ Please wait for the agent to initialize...")
        return
    
    # Get messages
    current_messages = get_current_messages()
    
    # Welcome message
    if not current_messages:
        model_config = MODEL_CONFIGS[st.session_state.current_model_key]
        welcome_msg = f"""
        👋 Hello! I'm powered by **{model_config['vendor']} {model_config['display_name']}**.
        
        I can help you with:
        - 🔍 **Web Search**: Current information and news
        - 🧮 **Calculations**: Mathematical problems
        - 🌤️ **Weather**: Current conditions anywhere
        - 🕒 **Time**: Current date and time
        
        Just ask me anything! I can even combine multiple tools to answer complex 
        questions.

        """
        add_message_with_metadata("assistant", welcome_msg)
        current_messages = get_current_messages()
    
    # Display messages
    messages_container = st.container()
    with messages_container:
        for msg in current_messages:
            if msg.get("role") == "user":
                st.markdown(f'<div class="user-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
            elif msg.get("role") == "assistant":
                st.markdown(f'<div class="assistant-msg">{msg["content"]}</div>', 
                           unsafe_allow_html=True)
                if msg.get("tool_calls"):
                    tools_html = format_tool_calls_display(msg["tool_calls"])
                    if tools_html:
                        st.markdown(tools_html, unsafe_allow_html=True)
    
    # Chat input
    if st.session_state.chat_stopped:
        st.info("⏹️ Chat stopped. Start a new chat to continue.")
    else:
        # Quick examples - only show if no prompts have been used yet
        if not st.session_state.first_prompt_used:
            col1, col2, col3, col4 = st.columns(4)
            examples = ["Calculate 25 * 36", "Search AI news", "Weather NYC", "Current time"]
            
            for col, example in zip([col1, col2, col3, col4], examples):
                with col:
                    if st.button(example, key=f"ex_{example}", use_container_width=True):
                        st.session_state.pending_prompt = example
                        st.session_state.first_prompt_used = True
                        st.rerun()
        
        # Handle prompt
        if hasattr(st.session_state, 'pending_prompt'):
            prompt = st.session_state.pending_prompt
            del st.session_state.pending_prompt
        else:
            prompt = st.chat_input("Type your message...", key="chat_input")
        
        if prompt:
            # Set first prompt used flag
            st.session_state.first_prompt_used = True
            
            # Add user message
            add_message_with_metadata("user", prompt)
            
            # Show immediately
            with messages_container:
                st.markdown(f'<div class="user-msg">{prompt}</div>', unsafe_allow_html=True)
            
            # Get response
            model_config = MODEL_CONFIGS[st.session_state.current_model_key]
            with st.spinner(f"🤔 {model_config['display_name']} is thinking..."):
                try:
                    agent = st.session_state.agents[st.session_state.current_model_key]
                    response, tool_calls = agent.chat(prompt)
                    add_message_with_metadata("assistant", response, tool_calls)
                except Exception as e:
                    error_msg = f"Error: {str(e)}"
                    add_message_with_metadata("assistant", error_msg)
            
            st.rerun()

if __name__ == "__main__":
    main()