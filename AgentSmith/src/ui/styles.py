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