# CodeAna

CodeAna is a tool for analyzing Abstract Syntax Trees (ASTs) in C++ and Python code. It provides functionality to extract information about variable reads and writes, class hierarchies, and method calls from source code.

## Features

- Parse C++ code using Clang's libclang
- Parse Python code using Python's built-in AST module
- Extract read/write operations on class members
- Analyze class inheritance and method relationships
- Generate AST dumps for debugging purposes

## Installation

Install using uv:

```bash
uv pip install .
```

Or install in development mode:

```bash
uv pip install -e .
```

## Usage

### C++ Analysis

```python
from src.tool.cpp_parse_AST import CXXVariableReadWriteExtractor

extractor = CXXVariableReadWriteExtractor(
    "MyClass.cpp", 
    "MyClass.h", 
    "MyClass"
)

if extractor.parse():
    extractor.extract_operations()
    operations = extractor.get_operations()
    # Process operations...
```

### Python Analysis

```python
from src.tool.python_parse_AST import CodeVisitor

visitor = CodeVisitor()
res = visitor.parse("example.py")
# Process triples...
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.