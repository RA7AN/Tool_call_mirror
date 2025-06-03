"""Text processing utilities."""

import re


def clean_latex_formatting(text: str) -> str:
    """Remove LaTeX formatting from text"""
    # Remove inline math delimiters
    text = re.sub(r'\\\((.*?)\\\)', r'\1', text)
    text = re.sub(r'\\\[(.*?)\\\]', r'\1', text)
    text = re.sub(r'\$([^\$]*)\$', r'\1', text)
    
    # Replace common LaTeX commands
    latex_replacements = {
        r'\\times': '×',
        r'\\cdot': '·',
        r'\\div': '÷',
        r'\\pm': '±',
        r'\\approx': '≈',
        r'\\neq': '≠',
        r'\\leq': '≤',
        r'\\geq': '≥',
        r'\\infty': '∞',
        r'\\sum': 'Σ',
        r'\\prod': 'Π',
        r'\\sqrt': '√',
        r'\\pi': 'π',
        r'\\theta': 'θ',
        r'\\alpha': 'α',
        r'\\beta': 'β',
        r'\\gamma': 'γ',
        r'\\delta': 'δ',
        r'\\frac{([^}]*)}{([^}]*)}': r'\1/\2',
        r'\\left\(': '(',
        r'\\right\)': ')',
        r'\\left\[': '[',
        r'\\right\]': ']',
        r'\\left\{': '{',
        r'\\right\}': '}',
        r'\\ ': ' ',
    }
    
    for latex, replacement in latex_replacements.items():
        text = re.sub(latex, replacement, text)
    
    # Clean up any remaining backslashes
    text = re.sub(r'\\([,.:;!?])', r'\1', text)
    
    return text