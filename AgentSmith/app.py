"""Main Streamlit application."""

import streamlit as st
import os
import json
import time
import traceback
from dotenv import load_dotenv
import uuid  # Import uuid for session ID

from src.core.config import MODEL_CONFIGS
from src.core.agent import LangChainAgent
from src.data.database import ChatDatabase
from src.data.chat_manager import ChatManager
from src.ui.components import (
    apply_custom_css,
    render_header,
    render_message,
    render_status_card,
    render_session_info,
    render_chat_session_item,
)

# Load environment variables
load_dotenv()


# Add context checking helper
def is_streamlit_context_available():
    """Check if Streamlit context is available"""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        return get_script_run_ctx() is not None
    except:
        return False


# Configure Streamlit only if context is available
if is_streamlit_context_available():
    st.set_page_config(
        page_title="AI Assistant with Tools", page_icon="🤖", layout="wide"
    )

# Initialize components
db = ChatDatabase()
chat_manager = ChatManager(db)

# Apply custom CSS
apply_custom_css()


def initialize_session_state():
    """Initialize session state variables"""
    # Check if Streamlit context is available before accessing session state
    if not is_streamlit_context_available():
        return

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

    # Initialize the model selector in session state if not present
    if "model_selector" not in st.session_state:
        st.session_state.model_selector = options[current_index]

    selected_option = st.selectbox(
        "🤖 Select AI Model", options, index=current_index, key="model_selector"
    )

    selected_index = options.index(selected_option)
    return option_keys[selected_index]


def create_agent(model_key: str):
    """Create and return the agent for the selected model"""
    try:
        model_config = MODEL_CONFIGS[model_key]
        api_key = os.getenv(f"{model_config['llm_type'].upper()}_API_KEY")

        if not api_key:
            st.error(
                f"❌ Please set {model_config['llm_type'].upper()}_API_KEY in your .env file"
            )
            return None

        with st.spinner(
            f"🔧 Initializing {model_config['vendor']} {model_config['display_name']}..."
        ):
            agent = LangChainAgent(model_key, chat_manager=chat_manager)

            # Load existing messages using ChatManager
            existing_messages = chat_manager.get_current_messages()
            if existing_messages:
                agent.load_memory(existing_messages)

            st.success(
                f"✅ {model_config['vendor']} {model_config['display_name']} ready!"
            )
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
            render_status_card(
                "Current Model",
                vendor=model_config["vendor"],
                display_name=model_config["display_name"],
            )

        # Session info
        message_count, tool_uses = chat_manager.get_chat_stats()
        render_session_info(
            st.session_state.session_id, st.session_state.current_model_key
        )

        # Agent status
        agent_ready = (
            st.session_state.current_model_key
            and st.session_state.current_model_key in st.session_state.agents
            and st.session_state.agents[st.session_state.current_model_key] is not None
        )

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
                        use_container_width=True,
                    )

        # Chat history
        st.markdown("---")
        with st.expander("📚 Recent Chats"):
            sessions = db.get_all_sessions()
            for session in sessions[:10]:
                if session["model_key"] in MODEL_CONFIGS:
                    render_chat_session_item(
                        session_id=session["session_id"],
                        timestamp=session["last_updated"][:16].replace("T", " "),
                        preview=session["preview"]
                        if session["preview"]
                        else "No preview available",
                        is_active=session["session_id"]
                        == chat_manager.current_session_id,
                    )
                    if st.button(
                        f"Load Session {session['session_id'][:4]}...",
                        key=f"load_{session['session_id']}",
                    ):
                        chat_manager.load_session(session["session_id"])
                        st.session_state.chat_stopped = False
                        st.session_state.first_prompt_used = False
                        st.rerun()


def render_chat_interface():
    """Render the main chat interface"""
    # Get messages using ChatManager
    current_messages = chat_manager.get_current_messages()

    # Remove the welcome message logic - let ChatManager handle it

    # Display messages
    messages_container = st.container()
    with messages_container:
        for msg in current_messages:
            # Use the new render_message function
            render_message(
                message=msg["content"],
                is_user=msg["role"] == "user",
                tools_used=[call["tool"] for call in msg.get("tool_calls", [])]
                if msg.get("tool_calls")
                else [],
            )

    # Chat input
    if st.session_state.chat_stopped:
        st.info("⏹️ Chat stopped. Start a new chat to continue.")
    else:
        # Handle prompt - derived from oldapp.py
        if hasattr(st.session_state, "pending_prompt"):
            prompt = st.session_state.pending_prompt
            del st.session_state.pending_prompt
            # Ensure prompt is processed if coming from quick examples
            if prompt:
                # Add user message via ChatManager
                chat_manager.add_message("user", prompt)

                # Immediately rerun to show user message
                st.rerun()
        else:
            prompt = st.chat_input("Type your message...", key="chat_input")
            if prompt:
                # Set first prompt used flag
                st.session_state.first_prompt_used = True

                # Add user message via ChatManager
                chat_manager.add_message("user", prompt)

                # Set a flag to indicate we need to process this message
                st.session_state.pending_response = prompt

                # Immediately rerun to show user message
                st.rerun()

        # Process pending response after UI update
        if hasattr(st.session_state, "pending_response"):
            prompt_to_process = st.session_state.pending_response
            del st.session_state.pending_response
            handle_user_prompt(prompt_to_process)
            # Rerun after processing to show agent response
            st.rerun()


def handle_user_prompt(prompt: str):
    """Process the user's prompt and get agent response with retry logic"""
    print(f"[HANDLE_PROMPT] Starting with prompt length: {len(prompt)}")
    print(f"[HANDLE_PROMPT] Current model key: {st.session_state.current_model_key}")

    if (
        st.session_state.current_model_key not in st.session_state.agents
        or st.session_state.agents[st.session_state.current_model_key] is None
    ):
        st.warning("Agent is not initialized. Please select a model.")
        print("[HANDLE_PROMPT] Agent not initialized - exiting")
        return

    model_config = MODEL_CONFIGS[st.session_state.current_model_key]
    agent = st.session_state.agents[st.session_state.current_model_key]

    print(
        f"[HANDLE_PROMPT] Using model: {model_config['vendor']} {model_config['display_name']}"
    )
    print(f"[HANDLE_PROMPT] Agent type: {type(agent)}")

    # Retry configuration
    max_retries = 3
    base_delay = 2.0  # Start with 2 seconds

    # Add safety checks for prompt
    if len(prompt.strip()) > 10000:  # Limit prompt length
        chat_manager.add_message(
            "assistant", "❌ Error: Prompt is too long. Please shorten your message."
        )
        print("[HANDLE_PROMPT] Prompt too long - exiting")
        return

    for attempt in range(max_retries + 1):
        print(f"[HANDLE_PROMPT] Attempt {attempt + 1}/{max_retries + 1}")

        if attempt == 0:
            # First attempt
            with st.spinner(f"🤔 {model_config['display_name']} is thinking..."):
                try:
                    print("[HANDLE_PROMPT] Calling agent.chat() - First attempt")
                    response, tool_calls = agent.chat(prompt)
                    print(
                        f"[HANDLE_PROMPT] agent.chat() completed successfully on first attempt"
                    )
                    print(
                        f"[HANDLE_PROMPT] Response length: {len(response) if response else 0}"
                    )
                    print(
                        f"[HANDLE_PROMPT] Tool calls: {len(tool_calls) if tool_calls else 0}"
                    )

                    # Validate response before adding to chat
                    if response is None:
                        response = "No response generated."
                    elif len(str(response)) > 50000:  # Limit response length
                        response = (
                            str(response)[:50000]
                            + "\n\n[Response truncated due to length...]"
                        )

                    # Add assistant response via ChatManager
                    chat_manager.add_message("assistant", response, tool_calls)
                    print(
                        "[HANDLE_PROMPT] Successfully added response to chat - exiting"
                    )
                    return  # Success, exit the function

                except KeyboardInterrupt:
                    # Handle user cancellation gracefully
                    chat_manager.add_message(
                        "assistant", "⏹️ Request was cancelled by user."
                    )
                    print("[HANDLE_PROMPT] KeyboardInterrupt - exiting")
                    return

                except MemoryError:
                    # Handle memory issues
                    chat_manager.add_message(
                        "assistant",
                        "❌ Memory error: Response too large to process. Please try a simpler query.",
                    )
                    print("[HANDLE_PROMPT] MemoryError - exiting")
                    return

                except Exception as e:
                    error_msg = str(e)
                    print(
                        f"[HANDLE_PROMPT] Exception on first attempt: {type(e).__name__}"
                    )
                    print(f"[HANDLE_PROMPT] Error message: {error_msg}")
                    print(f"[HANDLE_PROMPT] Full traceback:")
                    import traceback

                    traceback.print_exc()

                    # Check for tool-specific errors that shouldn't retry
                    if any(
                        term in error_msg.lower()
                        for term in [
                            "search",
                            "tool",
                            "invalid input",
                            "validation",
                            "parsing",
                            "encoding",
                            "unicode",
                            "decode",
                        ]
                    ):
                        # Tool-specific error - don't retry, just report
                        safe_error_msg = (
                            f"Tool error: {error_msg[:500]}..."
                            if len(error_msg) > 500
                            else f"Tool error: {error_msg}"
                        )
                        chat_manager.add_message("assistant", safe_error_msg)
                        print("[HANDLE_PROMPT] Tool-specific error - no retry, exiting")
                        return

                    # Check if it's a retryable error
                    if (
                        "InternalServerError" in error_msg
                        or "500" in error_msg
                        or "API" in error_msg
                        or "api" in error_msg
                        or "rate" in error_msg.lower()
                        or "timeout" in error_msg.lower()
                    ):
                        print(
                            f"[HANDLE_PROMPT] Retryable error detected: InternalServerError={('InternalServerError' in error_msg)}, 500={('500' in error_msg)}"
                        )

                        if attempt < max_retries:
                            # Calculate delay for next attempt
                            delay = base_delay * (2**attempt)  # Exponential backoff
                            print(f"[HANDLE_PROMPT] Will retry in {delay} seconds")
                            st.warning(
                                f"⚠️ API error occurred. Retrying in {delay:.0f} seconds... (Attempt {attempt + 1}/{max_retries})"
                            )

                            # Show countdown timer
                            countdown_placeholder = st.empty()
                            for remaining in range(int(delay), 0, -1):
                                countdown_placeholder.info(
                                    f"🔄 Retrying in {remaining} seconds..."
                                )
                                time.sleep(1)
                            countdown_placeholder.empty()
                            print("[HANDLE_PROMPT] Continuing to next attempt")
                            continue
                        else:
                            # Final failure after all retries
                            final_error_msg = f"❌ Failed after {max_retries} attempts. Last error: {error_msg[:500]}..."
                            chat_manager.add_message("assistant", final_error_msg)
                            print("[HANDLE_PROMPT] All retries exhausted - exiting")
                            return
                    else:
                        # Non-retryable error - truncate for safety
                        safe_error_msg = (
                            error_msg[:1000] + "..."
                            if len(error_msg) > 1000
                            else error_msg
                        )
                        full_error_msg = f"Error: {safe_error_msg}"
                        chat_manager.add_message("assistant", full_error_msg)
                        print("[HANDLE_PROMPT] Non-retryable error - exiting")
                        return
        else:
            # Retry attempts
            with st.spinner(
                f"🔄 Retrying... (Attempt {attempt + 1}/{max_retries + 1})"
            ):
                try:
                    response, tool_calls = agent.chat(prompt)

                    # Validate response before adding to chat
                    if response is None:
                        response = "No response generated."
                    elif len(str(response)) > 50000:  # Limit response length
                        response = (
                            str(response)[:50000]
                            + "\n\n[Response truncated due to length...]"
                        )

                    # Add assistant response via ChatManager
                    chat_manager.add_message("assistant", response, tool_calls)
                    st.success(f"✅ Success on attempt {attempt + 1}!")
                    return  # Success, exit the function

                except KeyboardInterrupt:
                    # Handle user cancellation gracefully
                    chat_manager.add_message(
                        "assistant", "⏹️ Request was cancelled by user."
                    )
                    return

                except MemoryError:
                    # Handle memory issues
                    chat_manager.add_message(
                        "assistant",
                        "❌ Memory error: Response too large to process. Please try a simpler query.",
                    )
                    return

                except Exception as e:
                    error_msg = str(e)

                    # Check for tool-specific errors that shouldn't retry
                    if any(
                        term in error_msg.lower()
                        for term in [
                            "search",
                            "tool",
                            "invalid input",
                            "validation",
                            "parsing",
                            "encoding",
                            "unicode",
                            "decode",
                        ]
                    ):
                        # Tool-specific error - don't retry, just report
                        safe_error_msg = (
                            f"Tool error: {error_msg[:500]}..."
                            if len(error_msg) > 500
                            else f"Tool error: {error_msg}"
                        )
                        chat_manager.add_message("assistant", safe_error_msg)
                        return

                    # Check if it's a retryable error
                    if (
                        "InternalServerError" in error_msg
                        or "500" in error_msg
                        or "API" in error_msg
                        or "api" in error_msg
                        or "rate" in error_msg.lower()
                        or "timeout" in error_msg.lower()
                    ):
                        if attempt < max_retries:
                            # Calculate delay for next attempt
                            delay = base_delay * (2**attempt)  # Exponential backoff
                            st.warning(
                                f"⚠️ Attempt {attempt + 1} failed. Retrying in {delay:.0f} seconds..."
                            )

                            # Show countdown timer
                            countdown_placeholder = st.empty()
                            for remaining in range(int(delay), 0, -1):
                                countdown_placeholder.info(
                                    f"🔄 Retrying in {remaining} seconds..."
                                )
                                time.sleep(1)
                            countdown_placeholder.empty()
                            continue
                        else:
                            # Final failure after all retries
                            final_error_msg = f"❌ Failed after {max_retries} attempts. Last error: {error_msg[:500]}..."
                            chat_manager.add_message("assistant", final_error_msg)
                            return
                    else:
                        # Non-retryable error - truncate for safety
                        safe_error_msg = (
                            error_msg[:1000] + "..."
                            if len(error_msg) > 1000
                            else error_msg
                        )
                        full_error_msg = f"Error: {safe_error_msg}"
                        chat_manager.add_message("assistant", full_error_msg)
                        return


def main():
    """Main application function"""
    # Early return if no Streamlit context
    if not is_streamlit_context_available():
        return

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
        return  # Exit main if no model selected

    # Initialize agent if needed
    # This block was in oldapp.py's main, now it's in main before rendering chat interface
    if (
        st.session_state.current_model_key not in st.session_state.agents
        and not st.session_state.chat_stopped
    ):
        agent = create_agent(st.session_state.current_model_key)
        if agent:
            st.session_state.agents[st.session_state.current_model_key] = agent
            st.rerun()  # Rerun after agent initialization

    # Check if agent is ready before rendering chat interface
    if (
        st.session_state.current_model_key not in st.session_state.agents
        or st.session_state.agents[st.session_state.current_model_key] is None
    ):
        if not st.session_state.chat_stopped:
            st.warning("⚠️ Please wait for the agent to initialize...")
        return  # Exit main if agent not ready

    render_chat_interface()  # Render the main chat area after agent is ready


if __name__ == "__main__":
    # Only run main if we have proper Streamlit context
    try:
        main()
    except Exception as e:
        if is_streamlit_context_available():
            st.error(f"Application error: {str(e)}")
        else:
            print(f"Application error (no Streamlit context): {str(e)}")
