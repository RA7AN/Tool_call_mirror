"""Parsing utilities for LLM outputs and tool calls."""

import json
import re
from typing import Dict, Any, List, Tuple
from datetime import datetime
from .text_processing import clean_latex_formatting


def parse_llama_maverick_tool_calls(text: str) -> Tuple[List[Dict[str, Any]], str]:
    """Parse Llama Maverick tool calls from <|python_start|>...<|python_end|> format"""
    tool_calls = []
    cleaned_text = text
    
    # Find all tool calls in the format <|python_start|>function_name("args")<|python_end|>
    pattern = r'<\|python_start\|>(.*?)<\|python_end\|>'
    matches = re.findall(pattern, text, re.DOTALL)
    
    for match in matches:
        # Extract function call from the match
        function_call = match.strip()
        
        # Parse function name and arguments using regex
        func_pattern = r'(\w+)\((.*?)\)'
        func_match = re.match(func_pattern, function_call)
        
        if func_match:
            tool_name = func_match.group(1)
            args_str = func_match.group(2).strip()
            
            # Try to parse the arguments
            try:
                # Handle simple string arguments (e.g., "Greek moussaka")
                if args_str.startswith('"') and args_str.endswith('"'):
                    # Single string argument
                    arg_value = args_str[1:-1]  # Remove quotes
                    parameters = {"__arg1": arg_value}
                elif args_str.startswith("'") and args_str.endswith("'"):
                    # Single string argument with single quotes
                    arg_value = args_str[1:-1]  # Remove quotes
                    parameters = {"__arg1": arg_value}
                else:
                    # Try to evaluate as Python expression (for complex args)
                    try:
                        import ast
                        parsed_args = ast.literal_eval(f"({args_str})")
                        if isinstance(parsed_args, tuple) and len(parsed_args) == 1:
                            parameters = {"__arg1": parsed_args[0]}
                        else:
                            parameters = {"__arg1": args_str}
                    except Exception:
                        parameters = {"__arg1": args_str}
                
                tool_call = {
                    "type": "tool_use",
                    "tool": tool_name,
                    "parameters": parameters,
                    "thought": f"Calling {tool_name} with arguments: {args_str}",
                    "timestamp": datetime.now().isoformat()
                }
                tool_calls.append(tool_call)
                
            except Exception as e:
                # If parsing fails, create a basic tool call record
                tool_call = {
                    "type": "tool_use", 
                    "tool": tool_name,
                    "parameters": {"__arg1": args_str},
                    "thought": f"Calling {tool_name} (parsing error: {str(e)})",
                    "timestamp": datetime.now().isoformat()
                }
                tool_calls.append(tool_call)
    
    # Remove the tool call sections from the output text
    if tool_calls:
        cleaned_text = re.sub(pattern, '', text, flags=re.DOTALL).strip()
    
    return tool_calls, cleaned_text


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
        intermediate_steps = response.get("intermediate_steps", [])
        tool_calls = parse_intermediate_steps(intermediate_steps)
        
        # Get the agent's final output
        agent_output = response.get("output", "")
        
        # Assign agent's final output to output_text
        if isinstance(agent_output, list) and len(agent_output) > 0:
             if isinstance(agent_output[0], dict) and 'text' in agent_output[0]:
                 output_text = agent_output[0]['text']
             elif isinstance(agent_output[0], str):
                 output_text = agent_output[0]
             else:
                 output_text = str(agent_output)
        elif isinstance(agent_output, str):
             output_text = agent_output
        else:
             output_text = str(agent_output)
        
        # Check for Llama Maverick format tool calls in the output
        if llm_type == "together" and "<|python_start|>" in output_text and "<|python_end|>" in output_text:
            parsed_tool_calls, cleaned_output = parse_llama_maverick_tool_calls(output_text)
            if parsed_tool_calls:
                tool_calls.extend(parsed_tool_calls)
                output_text = cleaned_output
        
        # Clean LaTeX formatting for OpenAI models
        if llm_type == "openai":
            output_text = clean_latex_formatting(output_text)
    else:
        # Handle cases where the response is not a dictionary
        output_text = str(response)
        
        # Check for Llama Maverick format tool calls in string responses too
        if llm_type == "together" and "<|python_start|>" in output_text and "<|python_end|>" in output_text:
            parsed_tool_calls, cleaned_output = parse_llama_maverick_tool_calls(output_text)
            if parsed_tool_calls:
                tool_calls.extend(parsed_tool_calls)
                output_text = cleaned_output
        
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