"""Main Streamlit application."""

import streamlit as st
import os
import json
import time
import traceback
from dotenv import load_dotenv
import uuid # Import uuid for session ID

from src.core.config import MODEL_CONFIGS
from src.core.agent import LangChainAgent
from src.data.database import ChatDatabase
from src.data.chat_manager import ChatManager
from src.ui.components import (
    apply_custom_css, render_header, render_message, 
    render_status_card, render_session_info, render_chat_session_item
)
from src.utils.parsing import format_tool_calls_display

# Load environment variables
load_dotenv()

# Configure Streamlit
st.set_page_config(
    page_title="AI Assistant with Tools",
    page_icon="🤖",
    layout="wide"
)

# Initialize components
db = ChatDatabase()
chat_manager = ChatManager(db)

# Apply custom CSS
apply_custom_css()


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

    # Messages are managed by ChatManager now, but keep a session state placeholder
    # for quick access if needed, although ChatManager should be the source of truth.
    # if "messages" not in st.session_state:
    #    st.session_state.messages = {}

    if "first_prompt_used" not in st.session_state:
        st.session_state.first_prompt_used = False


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
            
            # Load existing messages using ChatManager
            existing_messages = chat_manager.get_current_messages()
            if existing_messages:
                agent.load_memory(existing_messages)
            
            st.success(f"✅ {model_config['vendor']} {model_config['display_name']} ready!")
            return agent
            
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        with st.expander("🔍 Show detailed error"):
            st.code(traceback.format_exc())
        return None


def render_sidebar():
    """Render the sidebar with controls and information"""
    with st.sidebar:
        st.header("🎛️ Control Panel")
        
        # Model selection
        selected_model_key = create_model_selector()
        
        # Handle model change
        if st.session_state.current_model_key != selected_model_key:
            st.session_state.current_model_key = selected_model_key
            st.session_state.chat_stopped = False
            chat_manager.start_new_session()
            st.rerun()
        
        # Model info
        if st.session_state.current_model_key:
            model_config = MODEL_CONFIGS[st.session_state.current_model_key]
            render_status_card("Current Model", vendor=model_config['vendor'], display_name=model_config['display_name'])
        
        # Session info
        message_count, tool_uses = chat_manager.get_chat_stats()
        render_session_info(st.session_state.session_id, st.session_state.current_model_key)
        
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
                chat_manager.start_new_session()
                st.session_state.chat_stopped = False
                st.session_state.first_prompt_used = False
                st.rerun()
            
            if st.button("⏹️ Stop", use_container_width=True):
                st.session_state.chat_stopped = True
        
        with col2:
            if st.button("🗑️ Clear", use_container_width=True):
                chat_manager.clear_current_chat()
                st.session_state.first_prompt_used = False
                st.rerun()
            
            # Export button
            if st.button("💾 Export", use_container_width=True):
                export_data = chat_manager.export_chat_data()
                if export_data:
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
            for session in sessions[:10]:
                if session['model_key'] in MODEL_CONFIGS:
                    config = MODEL_CONFIGS[session['model_key']]
                    render_chat_session_item(
                        session_id=session['session_id'],
                        timestamp=session['last_updated'][:16].replace("T", " "),
                        preview=session['preview'] if session['preview'] else "No preview available",
                        is_active=session['session_id'] == chat_manager.current_session_id
                    )
                    if st.button(f"Load Session {session['session_id'][:4]}...", key=f"load_{session['session_id']}"):
                        chat_manager.load_session(session['session_id'])
                        st.session_state.chat_stopped = False
                        st.session_state.first_prompt_used = False
                        st.rerun()


def render_chat_interface():
    """Render the main chat interface"""
    # Get messages using ChatManager
    current_messages = chat_manager.get_current_messages()
    
    # Welcome message logic - derived from oldapp.py
    if not current_messages and st.session_state.current_model_key and not st.session_state.first_prompt_used:
        model_config = MODEL_CONFIGS[st.session_state.current_model_key]
        welcome_msg = f"""
        👋 Hello! I'm an Agent powered by **{model_config['vendor']} {model_config['display_name']}**.
        
        I can help you with:
        - 🔍 **Web Search**: Current information and news
        - 🧮 **Calculations**: Mathematical problems
        - 🌤️ **Weather**: Current conditions anywhere
        - 🕒 **Time**: Current date and time
        - 📧 **Email**: Send and receive emails 
        - and so much more!

        Just ask me anything! I can even combine multiple tools to answer complex
        questions.
        """
        # Add welcome message to chat history via ChatManager
        chat_manager.add_message("assistant", welcome_msg)
        current_messages = chat_manager.get_current_messages() # Re-fetch messages
    
    # Display messages
    messages_container = st.container()
    with messages_container:
        for msg in current_messages:
            # Use the new render_message function
            render_message(
                message=msg["content"],
                is_user=msg["role"] == "user",
                tools_used=[call['tool'] for call in msg.get("tool_calls", [])] if msg.get("tool_calls") else None
            )
    
    # Chat input
    if st.session_state.chat_stopped:
        st.info("⏹️ Chat stopped. Start a new chat to continue.")
    else:
        # Quick examples - only show if no prompts have been used yet
        if not current_messages or not st.session_state.first_prompt_used: # Show examples if no messages or no user prompt yet
            col1, col2, col3, col4 = st.columns(4)
            examples = ["Calculate 25 * 36", "Search AI news", "Weather NYC", "Current time"]
            
            for col, example in zip([col1, col2, col3, col4], examples):
                with col:
                    if st.button(example, key=f"ex_{example}", use_container_width=True):
                        st.session_state.pending_prompt = example
                        st.session_state.first_prompt_used = True # Set flag when example is used
                        st.rerun()
        
        # Handle prompt - derived from oldapp.py
        if hasattr(st.session_state, 'pending_prompt'):
            prompt = st.session_state.pending_prompt
            del st.session_state.pending_prompt
            # Ensure prompt is processed if coming from quick examples
            if prompt:
                # Add user message via ChatManager
                chat_manager.add_message("user", prompt)
                
                # Process message
                handle_user_prompt(prompt)
                
                # Rerun to display new message and response
                st.rerun()
        else:
            prompt = st.chat_input("Type your message...", key="chat_input")
            if prompt:
                # Set first prompt used flag
                st.session_state.first_prompt_used = True
                
                # Add user message via ChatManager
                chat_manager.add_message("user", prompt)
                
                # Process message
                handle_user_prompt(prompt)
                
                # Rerun to display new message and response
                st.rerun()


def handle_user_prompt(prompt: str):
    """Process the user's prompt and get agent response"""
    if st.session_state.current_model_key not in st.session_state.agents or st.session_state.agents[st.session_state.current_model_key] is None:
        st.warning("Agent is not initialized. Please select a model.")
        return

    model_config = MODEL_CONFIGS[st.session_state.current_model_key]
    agent = st.session_state.agents[st.session_state.current_model_key]

    # Show user message immediately (handled in render_chat_interface)
    # with messages_container: # messages_container is not accessible here
    #     render_message(message=prompt, is_user=True)

    with st.spinner(f"🤔 {model_config['display_name']} is thinking..."):
        try:
            response, tool_calls = agent.chat(prompt)
            # Add assistant response via ChatManager
            chat_manager.add_message("assistant", response, tool_calls)
        except Exception as e:
            error_msg = f"Error: {str(e)}\n\n{traceback.format_exc()}" # Include traceback in error message
            # Add error message via ChatManager
            chat_manager.add_message("assistant", error_msg)


def main():
    """Main application function"""
    initialize_session_state()
    
    # Header (using the new render_header function)
    render_header()
    
    # Sidebar
    render_sidebar()
    
    # Main chat area
    if not st.session_state.current_model_key:
        st.info("👈 Please select a model from the sidebar to start chatting")
        # Display welcome message even before model selection? Or handle in render_chat_interface?
        # Let's handle the initial state message in render_chat_interface based on model selection.
        return # Exit main if no model selected
    
    # Initialize agent if needed
    # This block was in oldapp.py's main, now it's in main before rendering chat interface
    if (st.session_state.current_model_key not in st.session_state.agents and
        not st.session_state.chat_stopped):
        agent = create_agent(st.session_state.current_model_key)
        if agent:
            st.session_state.agents[st.session_state.current_model_key] = agent
            st.rerun() # Rerun after agent initialization
    
    # Check if agent is ready before rendering chat interface
    if (st.session_state.current_model_key not in st.session_state.agents or
        st.session_state.agents[st.session_state.current_model_key] is None):
        if not st.session_state.chat_stopped:
            st.warning("⚠️ Please wait for the agent to initialize...")
        return # Exit main if agent not ready
    
    render_chat_interface() # Render the main chat area after agent is ready


if __name__ == "__main__":
    main()