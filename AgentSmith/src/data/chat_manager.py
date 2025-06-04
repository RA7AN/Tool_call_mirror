"""Chat and message management functionality."""

import streamlit as st
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from src.core.config import MODEL_CONFIGS
from .database import ChatDatabase
import sqlite3


class ChatManager:
    """Manages chat sessions and messages"""
    
    def __init__(self, database: ChatDatabase):
        self.db = database
        self._initialize_session_state()
    
    def _initialize_session_state(self):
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
    
    @property
    def current_session_id(self) -> str:
        """Returns the current session ID."""
        return st.session_state.get("session_id")
    
    def get_current_messages(self) -> List[Dict[str, Any]]:
        """Get messages for the current model"""
        if st.session_state.current_model_key:
            # Check if messages for the current model are already in session state cache
            if st.session_state.current_model_key not in st.session_state.messages:
                # If not in cache, load from database
                # Prioritize loading the specific session if session_id is set
                if st.session_state.get("session_id"):
                     messages = self.db.load_chat_history(None, session_id=st.session_state.session_id)
                else:
                    # Fallback to loading the most recent for the model key if no session_id
                    messages = self.db.load_chat_history(st.session_state.current_model_key)
                st.session_state.messages[st.session_state.current_model_key] = messages
            return st.session_state.messages[st.session_state.current_model_key]
        return []
    
    def add_message(self, role: str, content: str, tool_calls: Optional[List[Dict[str, Any]]] = None):
        """Add a message with metadata and save to database"""
        if not st.session_state.current_model_key:
            return
        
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
        self.db.save_message(
            st.session_state.current_model_key, 
            message, 
            st.session_state.session_id,
            len(messages) - 1
        )
    
    def start_new_session(self):
        """Start a new chat session and add initial welcome message."""
        # Generate a new session ID
        st.session_state.session_id = str(uuid.uuid4())

        # Clear messages for the current model in session state cache
        if st.session_state.current_model_key in st.session_state.messages:
            st.session_state.messages[st.session_state.current_model_key] = []

        # Clear agent memory if it exists
        if st.session_state.current_model_key in st.session_state.agents:
            agent = st.session_state.agents[st.session_state.current_model_key]
            if agent:
                agent.clear_memory()

        # Add the initial welcome message for the new session
        if st.session_state.current_model_key:
             model_config = MODEL_CONFIGS[st.session_state.current_model_key]
             welcome_msg = f"""
             Hello! I'm powered by <b>{model_config['vendor']} {model_config['display_name']}</b>. I can combine multiple tools to answer complex questions.
             """
             # Add the welcome message using the add_message method
             # This will add it to both session state and the database
             self.add_message("assistant", welcome_msg)
    
    def clear_current_chat(self):
        """Clear the current chat"""
        if st.session_state.current_model_key:
            self.db.delete_session(st.session_state.session_id)
            if st.session_state.current_model_key in st.session_state.messages:
                st.session_state.messages[st.session_state.current_model_key] = []
            if st.session_state.current_model_key in st.session_state.agents:
                agent = st.session_state.agents[st.session_state.current_model_key]
                if agent:
                    agent.clear_memory()
    
    def get_chat_stats(self) -> tuple[int, int]:
        """Get chat statistics (message count, tool uses)"""
        messages = self.get_current_messages()
        tool_uses = sum(1 for m in messages if m.get("tool_calls"))
        return len(messages), tool_uses
    
    def export_chat_data(self) -> Dict[str, Any]:
        """Export current chat data in the format matching new.json"""
        messages = self.get_current_messages()
        if not messages or not st.session_state.current_model_key:
            return {}
        
        # Get the system message from the agent
        system_message = ""
        if st.session_state.current_model_key in st.session_state.agents:
            agent = st.session_state.agents[st.session_state.current_model_key]
            if agent:
                system_message = agent.system_message
        
        # Clean and format messages to match new.json format
        cleaned_messages = []
        
        # Add system message as first message if it exists
        if system_message:
            cleaned_messages.append({
                "role": "system",
                "content": system_message
            })
        
        # Add the rest of the messages
        for msg in messages:
            cleaned_msg = {
                "role": msg["role"],
                "content": msg["content"]
            }
            if msg.get("tool_calls"):
                cleaned_msg["tool_calls"] = msg["tool_calls"]
            if msg["role"] == "tool":
                cleaned_msg["tool_call_id"] = msg.get("tool_call_id", "")
                cleaned_msg["name"] = msg.get("name", "")
            cleaned_messages.append(cleaned_msg)
        
        return {
            "task_id": st.session_state.session_id,
            "traj": cleaned_messages
        }

    def load_session(self, session_id: str):
        """Load a specific chat session by ID."""
        if session_id:
            st.session_state.session_id = session_id
            # Clear the messages cache for the current model so get_current_messages reloads
            if st.session_state.current_model_key in st.session_state.messages:
                 del st.session_state.messages[st.session_state.current_model_key]

            # Load messages from the database for the new session
            messages = self.db.load_chat_history(None, session_id=session_id) # Pass session_id here

            # Update the messages in session state for the current model key
            # We need to determine the model_key for the loaded session first.
            # This is tricky because load_chat_history doesn't return model_key.
            # Let's adjust load_chat_history or fetch the model_key here.
            # Option 1: Modify load_chat_history to return model_key as well.
            # Option 2: Fetch model_key from the sessions table based on session_id.

            # Let's go with Option 2 for now, simpler change here.
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            model_key_row = cursor.execute('SELECT model_key FROM sessions WHERE session_id = ?', (session_id,)).fetchone()
            conn.close()

            if model_key_row:
                loaded_model_key = model_key_row[0]
                st.session_state.current_model_key = loaded_model_key # Update the current model key
                st.session_state.messages[loaded_model_key] = messages # Populate messages for the loaded model

                # Clear agent memory and potentially re-initialize agent for the loaded model
                if loaded_model_key in st.session_state.agents:
                     agent = st.session_state.agents[loaded_model_key]
                     if agent:
                         agent.clear_memory()
                         # Optional: Load the loaded session's messages into the agent's memory
                         agent.load_memory(messages)

    def delete_session(self, session_id: str):
            """Delete a specific session and its messages"""
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()

            try:
                cursor.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
                cursor.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
                conn.commit()
            finally:
                conn.close()

    def clear_all_history(self):
        """Clear all chat history."""
        self.db.clear_all_history()
        # Also clear session state messages for all models
        st.session_state.messages = {}
        # Reset session ID and first_prompt_used flag
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.first_prompt_used = False
            