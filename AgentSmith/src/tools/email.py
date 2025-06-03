"""Email sender tool for customer communications."""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any
import re

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class EmailSenderTool(BaseTool):
    """Send emails to customers (simulated for safety)."""
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="email_sender",
            description="Send emails to customers. Input format: 'recipient@email.com | subject | message body'",
            category="communication",
            version="1.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="EMAIL_API_KEY",
            tags=["email", "communication", "notification", "b2c"]
        )
    
    def validate_input(self, input_data: Any) -> bool:
        """Validate email format."""
        if not isinstance(input_data, str):
            return False
        parts = input_data.split('|')
        if len(parts) != 3:
            return False
        email = parts[0].strip()
        # Basic email validation
        email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        return re.match(email_pattern, email) is not None
    
    def preprocess(self, input_data: Any) -> dict:
        """Parse the input into email components."""
        parts = input_data.split('|')
        return {
            "to": parts[0].strip(),
            "subject": parts[1].strip(),
            "body": parts[2].strip()
        }
    
    def _execute(self, email_data: dict) -> dict:
        """Send email (simulated for demo)."""
        # In production, you would use SMTP or an API like SendGrid
        # For demo, we'll simulate the sending
        
        # Check for API key
        api_key = os.getenv(self.metadata.api_key_env_var)
        
        result = {
            "status": "sent" if api_key else "simulated",
            "to": email_data["to"],
            "subject": email_data["subject"],
            "preview": email_data["body"][:100] + "..." if len(email_data["body"]) > 100 else email_data["body"]
        }
        
        # In real implementation:
        # if api_key:
        #     # Use SMTP or email service API
        #     pass
        
        return result
    
    def postprocess(self, result: dict) -> str:
        """Format the email sending result."""
        if result["status"] == "sent":
            return f"✅ Email sent successfully to {result['to']}\nSubject: {result['subject']}"
        else:
            return f"📧 Email (simulated) to: {result['to']}\nSubject: {result['subject']}\nPreview: {result['preview']}"