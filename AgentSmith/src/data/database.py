"""Database handler for chat persistence."""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import os


class ChatDatabase:
    def __init__(self, db_path: str = "data/chat_history.db"):
        self.db_path = db_path
        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                model_key TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                llm_vendor TEXT,
                llm_model TEXT,
                tool_calls TEXT,
                message_order INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                model_key TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create index for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_model_key 
            ON messages(model_key)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_session_id 
            ON messages(session_id)
        ''')
        
        conn.commit()
        conn.close()
    
    def save_message(self, model_key: str, message: Dict[str, Any], session_id: str, message_order: int):
        """Save a single message to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Extract tool calls if present
            tool_calls = json.dumps(message.get("tool_calls", [])) if message.get("tool_calls") else None
            
            cursor.execute('''
                INSERT INTO messages (
                    session_id, model_key, role, content, timestamp, 
                    llm_vendor, llm_model, tool_calls, message_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id,
                model_key,
                message["role"],
                message["content"],
                message.get("timestamp", datetime.now().isoformat()),
                message.get("llm_vendor", ""),
                message.get("llm_model", ""),
                tool_calls,
                message_order
            ))
            
            # Update session last_updated
            cursor.execute('''
                UPDATE sessions SET last_updated = CURRENT_TIMESTAMP 
                WHERE session_id = ?
            ''', (session_id,))
            
            # Create session if doesn't exist
            cursor.execute('''
                INSERT OR IGNORE INTO sessions (session_id, model_key)
                VALUES (?, ?)
            ''', (session_id, model_key))
            
            conn.commit()
        finally:
            conn.close()
    
    def save_chat_history(self, model_key: str, messages: List[Dict[str, Any]], session_id: str):
        """Save entire chat history for a model"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Create or update session
            cursor.execute('''
                INSERT OR REPLACE INTO sessions (session_id, model_key)
                VALUES (?, ?)
            ''', (session_id, model_key))
            
            # Delete existing messages for this session
            cursor.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
            
            # Insert all messages
            for i, message in enumerate(messages):
                tool_calls = json.dumps(message.get("tool_calls", [])) if message.get("tool_calls") else None
                
                cursor.execute('''
                    INSERT INTO messages (
                        session_id, model_key, role, content, timestamp,
                        llm_vendor, llm_model, tool_calls, message_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    model_key,
                    message["role"],
                    message["content"],
                    message.get("timestamp", datetime.now().isoformat()),
                    message.get("llm_vendor", ""),
                    message.get("llm_model", ""),
                    tool_calls,
                    i
                ))
            
            conn.commit()
        finally:
            conn.close()
    
    def load_chat_history(self, model_key: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Load chat history for a model"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if session_id:
                # Load specific session
                cursor.execute('''
                    SELECT role, content, timestamp, llm_vendor, llm_model, tool_calls
                    FROM messages
                    WHERE session_id = ?
                    ORDER BY message_order
                ''', (session_id,))
            else:
                # Load most recent session for the model
                cursor.execute('''
                    SELECT role, content, timestamp, llm_vendor, llm_model, tool_calls
                    FROM messages
                    WHERE session_id = (
                        SELECT session_id FROM sessions 
                        WHERE model_key = ? 
                        ORDER BY last_updated DESC 
                        LIMIT 1
                    )
                    ORDER BY message_order
                ''', (model_key,))
            
            messages = []
            for row in cursor.fetchall():
                message = {
                    "role": row[0],
                    "content": row[1],
                    "timestamp": row[2],
                    "llm_vendor": row[3],
                    "llm_model": row[4]
                }
                
                # Parse tool calls if present
                if row[5]:
                    try:
                        message["tool_calls"] = json.loads(row[5])
                    except:
                        pass
                
                messages.append(message)
            
            return messages
        finally:
            conn.close()
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Get all sessions with metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT s.session_id, s.model_key, s.created_at, s.last_updated,
                       COUNT(m.id) as message_count,
                       m0.content as preview
                FROM sessions s
                LEFT JOIN messages m ON s.session_id = m.session_id
                LEFT JOIN messages m0 ON s.session_id = m0.session_id AND m0.message_order = 0
                GROUP BY s.session_id
                ORDER BY s.last_updated DESC
            ''')
            
            sessions = []
            for row in cursor.fetchall():
                sessions.append({
                    "session_id": row[0],
                    "model_key": row[1],
                    "created_at": row[2],
                    "last_updated": row[3],
                    "message_count": row[4],
                    "preview": row[5]
                })
            
            return sessions
        finally:
            conn.close()
    
    def delete_session(self, session_id: str):
        """Delete a specific session and its messages"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
            cursor.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
            conn.commit()
        finally:
            conn.close()
    
    def clear_all_history(self):
        """Clear all chat history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('DELETE FROM messages')
            cursor.execute('DELETE FROM sessions')
            conn.commit()
        finally:
            conn.close()