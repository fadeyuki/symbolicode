

from src.tool.python_parse_AST import CodeVisitor


class ToolTest:
    def py_ast():


        visitor = CodeVisitor()
        res = visitor.parse("test/resources/example.py")