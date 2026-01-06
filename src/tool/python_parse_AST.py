import ast
from collections import defaultdict
from pathlib import Path

# 存储三元组: (subject, predicate, object)
triples = []

# 辅助函数：获取节点名称
def get_name(node):
    if isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Attribute):
        return f"{get_name(node.value)}.{node.attr}"
    elif isinstance(node, ast.Constant):  # Python 3.8+
        return repr(node.value)
    elif isinstance(node, ast.Str):  # Python <3.8
        return repr(node.s)
    return "<unknown>"

class CodeVisitor(ast.NodeVisitor):
    filename:str

    def __init__(self):
        self.current_class = None
        self.current_function = None

    def parse(self, file:Path):
        with open(file, "r") as f:
            tree = ast.parse(f.read())

        visitor = CodeVisitor(filename=file.name)
        return visitor.visit(tree)
    
    def visit_ClassDef(self, node):
        class_name = node.name
        full_class = f"{self.filename}:{class_name}"
        triples.append((full_class, "rdf:type", "Class"))
        triples.append((full_class, "has_name", class_name))

        # 处理继承
        for base in node.bases:
            base_name = get_name(base)
            triples.append((full_struct := f"{self.filename}:{base_name}", "rdf:type", "Class"))
            triples.append((full_class, "inherits_from", full_struct))

        self.current_class = full_class
        self.generic_visit(node)
        self.current_class = None

    def visit_FunctionDef(self, node):
        func_name = node.name
        full_func = f"{self.filename}:{self.current_class.split(':')[-1] if self.current_class else ''}.{func_name}" \
                    if self.current_class else f"{self.filename}:{func_name}"

        triples.append((full_func, "rdf:type", "Function"))
        triples.append((full_func, "has_name", func_name))

        if self.current_class:
            triples.append((self.current_class, "defines", full_func))

        self.current_function = full_func
        self.generic_visit(node)
        self.current_function = None

    def visit_Assign(self, node):
        # 简化：只处理 self.xxx = ...
        for target in node.targets:
            if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == 'self':
                attr_name = target.attr
                value_repr = get_name(node.value)
                if self.current_class:
                    triples.append((self.current_class, "has_attribute", attr_name))
                if self.current_function:
                    triples.append((self.current_function, "assigns_to", f"{self.current_class.split(':')[-1]}.{attr_name}"))
        self.generic_visit(node)

    def visit_Call(self, node):
        # 简化：记录方法内调用的函数（仅限 self.xxx 或 ClassName.xxx）
        func = node.func
        if isinstance(func, ast.Attribute):
            caller = get_name(func.value)
            callee = func.attr
            if self.current_function:
                if caller == 'self':
                    # 调用自己的方法
                    if self.current_class:
                        cls_name = self.current_class.split(':')[-1]
                        callee_full = f"{self.filename}:{cls_name}.{callee}"
                        triples.append((self.current_function, "calls", callee_full))
                # 可扩展：处理 super(), 其他对象调用等
        self.generic_visit(node)

