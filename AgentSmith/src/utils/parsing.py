"""Parsing utilities for LLM outputs and tool calls."""

import json
from typing import Dict, Any, List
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
                step_info["tool_input"] = getattr(action, 'tool_input', '')
                step_info["tool_output"] = str(result)
                
                # Extract agent's reasoning if available
                if hasattr(action, 'log'):
                    step_info["thought"] = action.log
            
            parsed_steps.append(step_info)
    
    return parsed_steps


def parse_llm_output(response: Dict[str, Any], llm_type: str) -> tuple[str, List[Dict[str, Any]]]:
    """Parse the output from different LLM formats"""
    output_text = ""
    tool_calls = []
    
    if isinstance(response, dict):
        output = response.get("output", "")
        
        # Extract intermediate steps if available
        if "intermediate_steps" in response:
            tool_calls = parse_intermediate_steps(response["intermediate_steps"])
        
        # Handle different output formats
        if isinstance(output, list) and len(output) > 0:
            if isinstance(output[0], dict) and 'text' in output[0]:
                output_text = output[0]['text']
            elif isinstance(output[0], str):
                output_text = output[0]
        elif isinstance(output, str) and output.startswith("[{") and output.endswith("}]"):
            try:
                parsed = json.loads(output.replace("'", '"'))
                if isinstance(parsed, list) and len(parsed) > 0 and 'text' in parsed[0]:
                    output_text = parsed[0]['text']
            except:
                output_text = str(output)
        else:
            output_text = str(output)
        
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