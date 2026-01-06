#!/usr/bin/env python3
"""
CodeAna - A tool for analyzing ASTs in C++ and Python code.

This is the main entry point for the CodeAna tool.
"""

import sys
from src.tool.cpp_parse_AST import CXXVariableReadWriteExtractor
from src.tool.python_parse_AST import CodeVisitor

def main():
    """Main function to demonstrate usage."""
    print("CodeAna - AST Analysis Tool")
    print("=" * 40)
    
    # Example usage for C++ analysis
    print("C++ Analysis Example:")
    print("-" * 20)
    print("Use CXXVariableReadWriteExtractor to analyze C++ code")
    
    # Example usage for Python analysis  
    print("\nPython Analysis Example:")
    print("-" * 20)
    print("Use CodeVisitor to analyze Python code")
    
    print("\nFor detailed usage, please refer to the documentation.")

if __name__ == "__main__":
    main()
