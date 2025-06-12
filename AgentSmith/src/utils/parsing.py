"""Parsing utilities for LLM outputs and tool calls."""

import json
import re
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


def extract_unparsed_tool_calls(text: str) -> List[Dict[str, Any]]:
    """Extract tool calls that weren't properly parsed by the agent"""
    tool_calls = []
    
    # Pattern for <|python_start|>function_name(args)<|python_end|>
    python_pattern = r'<\|python_start\|>(.*?)<\|python_end\|>'
    matches = re.findall(python_pattern, text, re.DOTALL)
    
    for match in matches:
        match = match.strip()
        func_name = None
        args_str = None
        
        # Try different patterns for function calls
        # Pattern 1: function_name(parameter="value")
        func_match = re.match(r'(\w+)\s*\([^)]*=\s*["\']([^"\']*)["\'][^)]*\)', match)
        if func_match:
            func_name = func_match.group(1)
            args_str = func_match.group(2)
        else:
            # Pattern 2: function_name("argument") or function_name "argument"
            func_match = re.match(r'(\w+)(?:\s*\(\s*|\s+)"([^"]*)"', match)
            if func_match:
                func_name = func_match.group(1)
                args_str = func_match.group(2)
            else:
                # Pattern 3: function_name(argument) - no quotes
                func_match = re.match(r'(\w+)\s*\(\s*([^)]*)\s*\)', match)
                if func_match:
                    func_name = func_match.group(1)
                    args_str = func_match.group(2).strip()
        
        if func_name:
            tool_calls.append({
                "type": "unparsed_tool_call",
                "tool": func_name,
                "parameters": {"input": args_str or ""},
                "timestamp": datetime.now().isoformat(),
                "status": "failed_to_execute"
            })
    
    return tool_calls


def clean_unparsed_tool_calls(text: str) -> str:
    """Remove unparsed tool call syntax from text"""
    # Remove <|python_start|>...<|python_end|> patterns
    python_pattern = r'<\|python_start\|>.*?<\|python_end\|>'
    cleaned_text = re.sub(python_pattern, '', text, flags=re.DOTALL)
    
    # Clean up extra whitespace
    cleaned_text = re.sub(r'\n\s*\n', '\n\n', cleaned_text)
    cleaned_text = cleaned_text.strip()
    
    return cleaned_text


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
        
        # Special handling for Together AI (Llama) models
        if llm_type == "together":
            # First check for python_start format tool calls
            python_pattern = r'<\|python_start\|>(.*?)<\|python_end\|>'
            python_matches = re.findall(python_pattern, output_text, re.DOTALL)
            
            for match in python_matches:
                match = match.strip()
                
                # Try different patterns for function calls
                # Pattern 1: function_name(parameter="value")
                func_match = re.match(r'(\w+)\s*\([^)]*=\s*["\']([^"\']*)["\'][^)]*\)', match)
                if func_match:
                    func_name = func_match.group(1)
                    args_str = func_match.group(2)
                    
                    tool_calls.append({
                        "type": "tool_call",
                        "tool": func_name,
                        "parameters": {"input": args_str},
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                # Pattern 2: function_name("argument") or function_name "argument"
                func_match = re.match(r'(\w+)(?:\s*\(\s*|\s+)"([^"]*)"', match)
                if func_match:
                    func_name = func_match.group(1)
                    args_str = func_match.group(2)
                    
                    tool_calls.append({
                        "type": "tool_call",
                        "tool": func_name,
                        "parameters": {"input": args_str},
                        "timestamp": datetime.now().isoformat()
                    })
                    continue
                
                # Pattern 3: function_name(argument) - no quotes
                func_match = re.match(r'(\w+)\s*\(\s*([^)]*)\s*\)', match)
                if func_match:
                    func_name = func_match.group(1)
                    args_str = func_match.group(2).strip()
                    
                    tool_calls.append({
                        "type": "tool_call",
                        "tool": func_name,
                        "parameters": {"input": args_str},
                        "timestamp": datetime.now().isoformat()
                    })
            
            # Then check for JSON embedded tool calls
            try:
                # Look for JSON-like tool call patterns
                json_pattern = r'\[(.*?)\]'
                json_matches = re.findall(json_pattern, output_text)
                for match in json_matches:
                    if '"type":"function"' in match:
                        try:
                            tool_call = json.loads(f"[{match}]")[0]
                            if isinstance(tool_call, dict) and 'function' in tool_call:
                                tool_calls.append({
                                    "type": "tool_call",
                                    "tool": tool_call['function'].get('name', ''),
                                    "parameters": json.loads(tool_call['function'].get('arguments', '{}')),
                                    "timestamp": datetime.now().isoformat()
                                })
                        except json.JSONDecodeError:
                            continue
            except Exception:
                pass
            
            # Clean up the output text by removing both types of tool calls
            output_text = clean_unparsed_tool_calls(output_text)
            output_text = re.sub(r'\[(.*?)\]', '', output_text, flags=re.DOTALL)
            
            # If output is empty after cleaning, provide a helpful message
            if not output_text.strip():
                output_text = "I attempted to use tools to answer your question, but encountered some processing issues. Let me try a different approach."
        
        # Clean LaTeX formatting for OpenAI models
        if llm_type == "openai":
            output_text = clean_latex_formatting(output_text)
            
    else:
        # Handle cases where the response is not a dictionary
        output_text = str(response)
        
        # Check for unparsed tool calls even in non-dict responses
        if llm_type == "together":
            unparsed_calls = extract_unparsed_tool_calls(output_text)
            if unparsed_calls:
                tool_calls.extend(unparsed_calls)
                output_text = clean_unparsed_tool_calls(output_text)
        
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
        status = call.get('status', 'executed')
        
        if status == 'failed_to_execute':
            tools_html += f'<span class="tool-use-indicator tool-failed">⚠️ {tool_name} (failed)</span>'
        else:
            tools_html += f'<span class="tool-use-indicator">🔧 {tool_name}</span>'
    
    return tools_html


def parse_llama_maverick_tool_calls(text: str) -> List[Dict[str, Any]]:
    """Parse tool calls from Llama Maverick model output format"""
    tool_calls = []
    
    # Pattern for <|python_start|>function_name(args)<|python_end|>
    python_pattern = r'<\|python_start\|>(.*?)<\|python_end\|>'
    matches = re.findall(python_pattern, text, re.DOTALL)
    
    for match in matches:
        match = match.strip()
        func_name = None
        args_str = None
        
        # Try different patterns for function calls
        # Pattern 1: function_name(parameter="value")
        func_match = re.match(r'(\w+)\s*\([^)]*=\s*["\']([^"\']*)["\'][^)]*\)', match)
        if func_match:
            func_name = func_match.group(1)
            args_str = func_match.group(2)
        else:
            # Pattern 2: function_name("argument") or function_name "argument"
            func_match = re.match(r'(\w+)(?:\s*\(\s*|\s+)"([^"]*)"', match)
            if func_match:
                func_name = func_match.group(1)
                args_str = func_match.group(2)
            else:
                # Pattern 3: function_name(argument) - no quotes
                func_match = re.match(r'(\w+)\s*\(\s*([^)]*)\s*\)', match)
                if func_match:
                    func_name = func_match.group(1)
                    args_str = func_match.group(2).strip()
        
        if func_name:
            tool_calls.append({
                "type": "tool_call",
                "tool": func_name,
                "parameters": {"input": args_str or ""},
                "timestamp": datetime.now().isoformat()
            })
    
    return tool_calls


def diagnose_parsing_issues(response: Dict[str, Any], llm_type: str) -> Dict[str, Any]:
    """Diagnostic function to understand parsing issues"""
    diagnosis = {
        "response_type": type(response).__name__,
        "has_intermediate_steps": "intermediate_steps" in response if isinstance(response, dict) else False,
        "has_output": "output" in response if isinstance(response, dict) else False,
        "llm_type": llm_type,
        "raw_output": str(response.get("output", "")) if isinstance(response, dict) else str(response),
        "issues_found": []
    }
    
    if isinstance(response, dict):
        output = response.get("output", "")
        if isinstance(output, str):
            # Check for unparsed tool calls
            if "<|python_start|>" in output:
                diagnosis["issues_found"].append("Unparsed Python tool calls found")
            
            # Check for empty output
            if not output.strip():
                diagnosis["issues_found"].append("Empty output")
        
        # Check intermediate steps
        steps = response.get("intermediate_steps", [])
        diagnosis["num_intermediate_steps"] = len(steps)
        
        if not steps and "<|python_start|>" in str(output):
            diagnosis["issues_found"].append("Tool calls in output but no intermediate steps")
    
    return diagnosis