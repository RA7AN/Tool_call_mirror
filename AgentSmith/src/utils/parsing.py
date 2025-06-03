"""Parsing utilities for LLM outputs and tool calls."""

import json
from typing import Dict, Any, List, Tuple
from datetime import datetime
from .text_processing import clean_latex_formatting


def parse_intermediate_steps(intermediate_steps: List) -> List[Dict[str, Any]]:
    """Parse intermediate steps to extract tool usage and thoughts"""
    parsed_steps = []
    
    for step in intermediate_steps:
        if isinstance(step, tuple) and len(step) >= 2:
            action = step[0]
            result = step[1]
            
            step_info = {
                "type": "tool_use",
                "timestamp": datetime.now().isoformat()
            }
            
            # Extract tool information
            if hasattr(action, 'tool'):
                step_info["tool"] = action.tool
                # Extract parameters from tool_input
                if hasattr(action, 'tool_input'):
                    if isinstance(action.tool_input, dict):
                        step_info["parameters"] = action.tool_input
                    else:
                        step_info["parameters"] = {"input": str(action.tool_input)}
                step_info["tool_output"] = str(result)
                
                # Extract agent's reasoning if available
                if hasattr(action, 'log'):
                    step_info["thought"] = action.log
            
            parsed_steps.append(step_info)
    
    return parsed_steps


def parse_llm_output(response: Dict[str, Any], llm_type: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Parse the output from different LLM formats"""
    output_text = ""
    tool_calls = []
    
    if isinstance(response, dict):
        # Extract intermediate steps if available
        if "intermediate_steps" in response:
            tool_calls = parse_intermediate_steps(response["intermediate_steps"])
            
            # Check if there are tool outputs to include
            for step in response["intermediate_steps"]:
                if isinstance(step, tuple) and len(step) >= 2:
                    tool_output = str(step[1])
                    # If the tool output contains URLs or structured data, include it
                    if any(keyword in tool_output for keyword in ['http', 'www', '🎥', '📍', '🔗']):
                        # Append tool output to the main output
                        if output_text:
                            output_text += "\n\n"
                        output_text += tool_output
        
        # Get the agent's final output
        agent_output = response.get("output", "")
        
        # Handle different output formats
        if isinstance(agent_output, list) and len(agent_output) > 0:
            if isinstance(agent_output[0], dict) and 'text' in agent_output[0]:
                agent_text = agent_output[0]['text']
            elif isinstance(agent_output[0], str):
                agent_text = agent_output[0]
            else:
                agent_text = str(agent_output)
        elif isinstance(agent_output, str):
            agent_text = agent_output
        else:
            agent_text = str(agent_output)
        
        # If we already have tool output, append agent's commentary
        if output_text and agent_text:
            # Only add agent text if it's not redundant
            if not any(phrase in agent_text.lower() for phrase in ["i found", "here are", "i have listed"]):
                output_text = agent_text + "\n\n" + output_text
            # Otherwise just use the tool output
        elif not output_text:
            output_text = agent_text
        
        # Clean LaTeX formatting for OpenAI models
        if llm_type == "openai":
            output_text = clean_latex_formatting(output_text)
    else:
        output_text = str(response)
        if llm_type == "openai":
            output_text = clean_latex_formatting(output_text)
    
    return output_text, tool_calls


def format_tool_calls_display(tool_calls: List[Dict]) -> str:
    """Format tool calls for display in UI"""
    if not tool_calls:
        return ""
    
    tools_html = ""
    for call in tool_calls:
        tool_name = call.get('tool', 'Unknown')
        tools_html += f'<span class="tool-use-indicator">🔧 {tool_name}</span>'
    
    return tools_html