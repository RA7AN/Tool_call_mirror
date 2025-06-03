"""UI styling constants and CSS."""

CUSTOM_CSS = """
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
"""

def apply_custom_css():
    """Apply custom CSS to the Streamlit app."""
    import streamlit as st
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

def render_header():
    """Render the application header with title and description."""
    import streamlit as st
    
    st.markdown('<div class="chat-header">AgentSmith</div>', unsafe_allow_html=True)
    st.markdown("""
    <div style='text-align: center; color: #e2e8f0; margin-bottom: 20px;'>
        Your AI Assistant powered by advanced language models
    </div>
    """, unsafe_allow_html=True)

def render_message(message: str, is_user: bool = False, tools_used: list = None):
    """Render a chat message with appropriate styling.
    
    Args:
        message (str): The message content to display
        is_user (bool): Whether the message is from the user (True) or assistant (False)
        tools_used (list, optional): List of tools used by the assistant in generating the response
    """
    import streamlit as st
    
    # Determine message class based on sender
    msg_class = "user-msg" if is_user else "assistant-msg"
    
    # For assistant messages, check if content contains markdown elements
    if not is_user and ("![" in message or "###" in message or "**[" in message):
        # Use Streamlit's native markdown for formatted content with images or links
        st.markdown(message)
    else:
        # Regular text message with custom styling
        st.markdown(f'<div class="{msg_class}">{message}</div>', unsafe_allow_html=True)
    
    # If tools were used, display them
    if tools_used and not is_user:
        tool_html = " ".join([f'<span class="tool-use-indicator">{tool}</span>' for tool in tools_used])
        st.markdown(f'<div style="margin-top: 4px;">{tool_html}</div>', unsafe_allow_html=True)

def render_status_card(title: str, vendor: str = None, display_name: str = None, content: str = None):
    """Render a status card with title and content.
    
    Args:
        title (str): The title of the status card
        vendor (str, optional): The model vendor name
        display_name (str, optional): The model display name
        content (str, optional): Additional content to display in the card
    """
    import streamlit as st
    
    # If vendor and display_name are provided, format them as content
    if vendor and display_name:
        content = f"{vendor} - {display_name}"
    
    st.markdown(f"""
    <div class="status-card">
        <h3 style="margin: 0 0 8px 0; font-size: 18px;">{title}</h3>
        <div style="font-size: 14px;">{content}</div>
    </div>
    """, unsafe_allow_html=True)

def render_session_info(session_id: str, model_name: str):
    """Render session information including session ID and model name.
    
    Args:
        session_id (str): The unique identifier for the current session
        model_name (str): The name of the model being used
    """
    import streamlit as st
    
    st.markdown(f"""
    <div style="margin: 10px 0;">
        <div class="session-info">
            <strong>Session ID:</strong> {session_id}
        </div>
        <div class="session-info">
            <strong>Model:</strong> {model_name}
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_chat_session_item(session_id: str, timestamp: str, preview: str, is_active: bool = False):
    """Render a chat session item in the session history.
    
    Args:
        session_id (str): The unique identifier for the session
        timestamp (str): The timestamp of the session
        preview (str): A preview of the conversation
        is_active (bool): Whether this is the currently active session
    """
    import streamlit as st
    
    active_style = "background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);" if is_active else ""
    
    st.markdown(f"""
    <div style="
        padding: 12px;
        margin: 8px 0;
        border-radius: 8px;
        border: 1px solid #4a5568;
        {active_style}
        cursor: pointer;
        transition: all 0.3s ease;
    ">
        <div style="
            display: flex;
            justify-content: space-between;
            margin-bottom: 4px;
            color: #e2e8f0;
        ">
            <strong>{session_id}</strong>
            <span style="font-size: 12px;">{timestamp}</span>
        </div>
        <div style="
            color: #a0aec0;
            font-size: 14px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        ">
            {preview}
        </div>
    </div>
    """, unsafe_allow_html=True)
    