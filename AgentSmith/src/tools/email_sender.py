"""Email sender tool with Gmail SMTP support."""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any
import re
from datetime import datetime

from .base import BaseTool, ToolMetadata
from .registry import register_tool


@register_tool
class EmailSenderTool(BaseTool):
    """Send real emails using Gmail SMTP."""
    
    @property
    def metadata(self) -> ToolMetadata:
        return ToolMetadata(
            name="email_sender",
            description="Send emails to recipients. Format: 'recipient@email.com | subject | message body'",
            category="communication",
            version="1.0.0",
            author="System",
            requires_api_key=True,
            api_key_env_var="EMAIL_API_KEY",
            tags=["email", "communication", "notification", "gmail"]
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
        """Send email using Gmail SMTP."""
        # Get credentials from environment
        app_password = os.getenv("EMAIL_API_KEY")
        sender_email = os.getenv("EMAIL_ADDRESS")
        provider = os.getenv("EMAIL_PROVIDER", "gmail")
        
        if not app_password or not sender_email:
            return {
                "status": "error",
                "message": "Email credentials not configured. Please set EMAIL_API_KEY and EMAIL_ADDRESS in .env file"
            }
        
        # Remove spaces from app password (Gmail provides it with spaces)
        app_password = app_password.replace(" ", "")
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = email_data['to']
            msg['Subject'] = email_data['subject']
            
            # Add timestamp to body
            body_with_footer = f"{email_data['body']}\n\n---\nSent via AgentSmith\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            msg.attach(MIMEText(body_with_footer, 'plain'))
            
            # Gmail SMTP configuration
            smtp_server = "smtp.gmail.com"
            smtp_port = 587
            
            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()  # Enable encryption
                server.login(sender_email, app_password)
                server.send_message(msg)
            
            return {
                "status": "success",
                "to": email_data["to"],
                "subject": email_data["subject"],
                "from": sender_email,
                "timestamp": datetime.now().isoformat()
            }
            
        except smtplib.SMTPAuthenticationError:
            return {
                "status": "error",
                "message": "Authentication failed. Check your EMAIL_API_KEY (Gmail app password) in .env file"
            }
        except smtplib.SMTPException as e:
            return {
                "status": "error",
                "message": f"SMTP error: {str(e)}"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Error sending email: {str(e)}"
            }
    
    def postprocess(self, result: dict) -> str:
        """Format the email sending result."""
        if result["status"] == "success":
            return (
                f"✅ Email sent successfully!\n"
                f"To: {result['to']}\n"
                f"Subject: {result['subject']}\n"
                f"From: {result['from']}\n"
                f"Time: {result['timestamp']}"
            )
        else:
            return f"❌ Failed to send email: {result['message']}"