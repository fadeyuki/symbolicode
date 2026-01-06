import sys
from clang.cindex import Index, Config, TranslationUnitLoadError, CursorKind
import os

# --- 设置 libclang 库路径 ---
# 请根据你的 find 命令结果替换下面的路径
try:
    Config.set_library_path('/usr/lib/llvm-14/lib/') # 例如，或 /usr/lib/llvm-15/lib 等
    print("libclang library path set successfully.")
except Exception as e:
    print(f"Failed to set library path: {e}")
    print("Please find the correct path using 'find /usr -name \"libclang*.so*\" 2>/dev/null'")
    sys.exit(1)
# --- 设置结束 ---

class CXXVariableReadWriteExtractor:
    def __init__(self, source_file, header_file, target_class_name, compile_args=None):
        self.source_file = source_file
        self.header_file = header_file
        self.target_class_name = target_class_name
        self.compile_args = compile_args or ['-std=c++17', '-I.'] # 默认使用 C++17 并包含当前目录
        self.index = Index.create()
        self.translation_unit = None
        self.target_class_cursor = None
        self.member_variables = {}
        self.read_write_operations = []

    def parse(self):
        # 确保文件存在
        if not os.path.exists(self.source_file):
            print(f"Source file does not exist: {self.source_file}")
            return False
        if not os.path.exists(self.header_file):
            print(f"Header file does not exist: {self.header_file}")
            return False

        files_to_parse = [self.header_file, self.source_file]
        print(f"Parsing files: {files_to_parse} with args: {self.compile_args}")

        try:
            # 尝试解析
            # 使用 unsaved_files 参数传递文件内容
            # unsaved_files = [(f, open(f, 'r').read()) for f in files_to_parse if os.path.exists(f)]
            # print(f"Unsaved files content loaded: {[f[0] for f in unsaved_files]}")

            # 关键：捕获 TranslationUnitLoadError
            self.translation_unit = self.index.parse(self.source_file, args=self.compile_args)
            print("Index.parse call completed (TranslationUnit object created).")

        except TranslationUnitLoadError as e:
            print(f"Critical TranslationUnitLoadError: {e}")
            print("This error occurs before diagnostics are available, often due to severe configuration issues, missing dependencies, or incompatible libclang version.")
            return False # 解析失败
        except Exception as e:
            print(f"Critical error during parsing call (not TranslationUnitLoadError): {e}")
            return False # 其他严重错误

        # 如果 TranslationUnit 对象创建成功，再检查 diagnostics
        # 检查解析过程中产生的诊断信息
        if self.translation_unit.diagnostics:
            print("Clang diagnostics (Errors/Warnings during parsing):")
            for diag in self.translation_unit.diagnostics:
                print(f"  [{diag.severity}] {diag.location.file}:{diag.location.line}:{diag.location.column} - {diag.spelling}")
            # 如果有错误级别的诊断，通常意味着解析失败
            error_found = any(diag.severity >= 3 for diag in self.translation_unit.diagnostics) # 3 is Error, 4 is Fatal
            if error_found:
                print("Parsing failed due to errors in the code or configuration (diagnostics).")
                return False # 认为解析失败
            else:
                print("Parsing completed with warnings (may still be usable).")
                # 即使有警告，我们也可以尝试继续，但结果可能不完整
        else:
            print("No diagnostics reported by libclang.")

        print("Translation unit parsed successfully (or with only warnings).")
        
        # 在解析成功（或仅有警告）后，查找目标类
        self.target_class_cursor = self._find_class_in_tu(self.translation_unit.cursor, self.target_class_name)
        if not self.target_class_cursor:
            print(f"Class '{self.target_class_name}' not found in the parsed AST after successful parsing.")
            return False
        
        self._extract_member_variables(self.target_class_cursor)
        print(f"Found class '{self.target_class_name}' with {len(self.member_variables)} member variables.")
        return True

    def _find_class_in_tu(self, cursor, class_name):
        if cursor.kind == CursorKind.CLASS_DECL and cursor.spelling == class_name:
            return cursor
        for child in cursor.get_children():
            res = self._find_class_in_tu(child, class_name)
            if res:
                return res
        return None

    def _extract_member_variables(self, class_cursor):
        for child in class_cursor.get_children():
            if child.kind == CursorKind.FIELD_DECL:
                self.member_variables[child.spelling] = child
                print(f"  Found member variable: {child.spelling} (type: {child.type.spelling})")

    def extract_operations(self):
        if not self.target_class_cursor or not self.translation_unit:
            print("No valid translation unit or target class to analyze. Call parse() first and ensure it returned True.")
            return

        print(f"Extracting read/write operations for class '{self.target_class_name}'...")
        self._traverse_cursor(self.translation_unit.cursor, None)

    
    def _traverse_cursor(self, cursor, parent_func_name):
        if cursor.kind in [CursorKind.FUNCTION_DECL, CursorKind.CXX_METHOD]:
            parent_func_name = cursor.spelling

        for child in cursor.get_children():
            if child.kind == CursorKind.MEMBER_REF_EXPR:
                var_name = child.spelling
                if var_name in self.member_variables:
                    # 现在传递 child (member_ref) 和它的直接父节点 cursor
                    # 但 _determine_operation 需要能向上遍历
                    # 我们需要一个方法来获取某个节点的父节点
                    # clang.cindex 没有直接的 parent 函数，但 semantic_parent 有时会是 None
                    # 一个常见的做法是在遍历时将路径信息传递下去，或者使用一个辅助函数来查找父节点
                    # 更简单的方法是，我们在这里就开始向上遍历
                    operation = self._determine_operation_recursive(child, cursor)
                    location = child.location
                    self.read_write_operations.append({
                        'location': (location.file.name, location.line, location.column),
                        'variable': var_name,
                        'operation': operation,
                        'function': parent_func_name
                    })
                    print(f"  Found {operation} of '{var_name}' in {parent_func_name} at {location.file.name}:{location.line}:{location.column}")
            else:
                self._traverse_cursor(child, parent_func_name)

    def _find_semantic_parent(self, target_cursor, root_cursor):
        """
        Find the semantic parent of target_cursor starting from root_cursor.
        This is a helper to get the parent if semantic_parent is None.
        """
        # This is a recursive search, which might be inefficient for very deep trees,
        # but it's a necessary workaround for the semantic_parent issue.
        for child in root_cursor.get_children():
            if child == target_cursor:
                return root_cursor
            parent = self._find_semantic_parent(target_cursor, child)
            if parent:
                return parent
        return None

    def _determine_operation_recursive(self, member_ref_cursor, initial_parent):
        """
        Recursively determine if the access is a read or write operation
        by traversing up the AST from the initial parent.
        """
        print(f"  Debug: Determining operation for variable '{member_ref_cursor.spelling}' at {member_ref_cursor.location}")
        current = initial_parent
        path = [current] # For debugging, track the path

        while current:
            print(f"    Debug: Checking parent cursor: {current.kind}, spelling: '{current.spelling}', location: {current.location}")

            if current.kind == CursorKind.BINARY_OPERATOR:
                # Check if member_ref_cursor is the left operand (LHS) of an assignment-like operator
                children = list(current.get_children())
                print(f"      Debug: BINARY_OPERATOR children count: {len(children)}")
                if (len(children) >= 2 and
                    children[0] == member_ref_cursor and  # Is member_ref the LHS?
                    current.spelling in ['=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>=']):
                    print(f"      Debug: Matched assignment operator '{current.spelling}', returning WRITE")
                    return 'WRITE'
                # If member_ref is RHS, it's a READ in this context
                # We continue the loop to check higher parents if needed,
                # but typically RHS of binary op is a read.

            elif current.kind == CursorKind.UNARY_OPERATOR:
                if current.spelling in ['++', '--']:
                    # Check if member_ref_cursor is the operand of the unary operator
                    # Usually, the single child of ++/-- is the operand
                    children = list(current.get_children())
                    if len(children) == 1 and children[0] == member_ref_cursor:
                         print(f"      Debug: Matched unary operator '{current.spelling}', returning WRITE")
                         return 'WRITE'

            elif current.kind == CursorKind.COMPOUND_ASSIGNMENT_OPERATOR:
                 # Similar check as BINARY_OPERATOR
                children = list(current.get_children())
                if (len(children) >= 2 and
                    children[0] == member_ref_cursor and
                    current.spelling in ['+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '<<=', '>>=']):
                    print(f"      Debug: Matched compound assignment operator '{current.spelling}', returning WRITE")
                    return 'WRITE'

            # If the current parent doesn't indicate a write, we need to move up.
            # Try semantic_parent first
            next_parent = current.semantic_parent

            # If semantic_parent is None, use our helper function
            if next_parent is None:
                # The parent of 'current' is likely the node that contains 'current' in the AST generated for the TU root
                # We need to search from the TU root again to find the parent of 'current'
                # This is inefficient but a workaround.
                # A better approach might involve passing parent info during traversal, but that's complex.
                # Let's assume the traversal path from TU root can find it relative to the member_ref's location.
                # A simpler and more robust way is to pass the parent during initial traversal.
                # However, let's try to find it from TU root as a fallback.
                # This requires knowing the TU root, which we don't have here directly.
                # Let's modify _traverse_cursor to pass the *actual* parent from the traversal path.
                # The initial_parent passed from _traverse_cursor is the actual parent.
                # If we are here, it means initial_parent was the immediate parent.
                # If its semantic_parent is None, we cannot go further up using semantic_parent.
                # We can try to find the parent of 'current' starting from TU root.
                # This is expensive. Let's see if we can pass parent info correctly in the first place.
                # Revert to the idea of passing parent during traversal, but correctly this time.
                # In _traverse_cursor, when we call _determine_operation_recursive(child, cursor),
                # 'cursor' is the parent of 'child'.
                # The issue is that 'cursor'.semantic_parent might be None for 'cursor' itself,
                # but we can find the parent of 'cursor' if needed by traversing the TU again.
                # However, the parent of 'cursor' would be the node that called get_children on 'cursor'.
                # This is getting complex. The standard way is often to build a map of node -> parent during an initial pass.
                # For now, let's accept that if semantic_parent fails, we might miss some cases if the tree is complex.
                # But for most common cases, the immediate parent check should work.
                # Actually, let's re-think. In _traverse_cursor, we iterate cursor.get_children() -> child.
                # So, cursor is the semantic parent of child.
                # When we call _determine_operation_recursive(child, cursor), 'cursor' *is* the semantic parent of 'child'.
                # If 'cursor' itself has semantic_parent as None, it means 'cursor' is perhaps a top-level element within a function,
                # or the relationship is not captured by semantic_parent for some reason.
                # The *real* parent of 'cursor' in the AST tree generated by TU root is unknown here.
                # Let's try the helper function.
                next_parent = self._find_semantic_parent(current, self.translation_unit.cursor)
                print(f"      Debug: semantic_parent was None, found parent via helper: {next_parent.kind if next_parent else None}")


            current = next_parent
            if current:
                path.append(current) # For debugging
            print(f"      Debug: Moving up to parent: {current.kind if current else None}")

        # If we traversed all the way to the root without finding a write operation, it's a read.
        print(f"      Debug: Reached root or no write pattern found in path {path}, returning READ")
        return 'READ'


    def get_operations(self):
        return self.read_write_operations

    # --- 新增方法：打印 AST 到文件 ---
    def print_ast_to_file(self, output_filename, max_depth=10):
        """
        将当前翻译单元的 AST 打印到指定文件。

        Args:
            output_filename (str): 输出文件的名称。
            max_depth (int): 打印的最大深度，防止输出过长。
        """
        if not self.translation_unit:
            print("No translation unit to print AST. Call parse() first.")
            return

        with open(output_filename, 'w') as f:
            def _print_cursor_recursive(cursor, depth=0):
                if depth > max_depth:
                    f.write("  " * depth + "... (Max depth reached)\n")
                    return

                indent = "  " * depth
                # 获取文件名、行号、列号
                location = cursor.location
                loc_info = f"{location.file.name}:{location.line}:{location.column}" if location.file else "<unknown>"

                # 写入节点信息
                f.write(f"{indent}{cursor.kind} - '{cursor.spelling}' - '{cursor.displayname}' - Location: {loc_info}\n")

                # 递归打印子节点
                for child in cursor.get_children():
                    _print_cursor_recursive(child, depth + 1)

            f.write("=== AST Dump ===\n")
            _print_cursor_recursive(self.translation_unit.cursor)
            f.write("=== End of AST Dump ===\n")
        print(f"AST printed to file: {output_filename}")
    # --- 结束新增方法 ---

# --- 使用示例 ---
if __name__ == "__main__":
    
    # --- 关键修改: 添加编译参数 ---
    source_file = "MyClass.cpp"
    header_file = "MyClass.h"
    target_class_name = "MyClass"
    # 确保包含 -std=c++17 和当前目录作为头文件查找路径
    compile_args = ['-std=c++17', '-I.','-I.src/test/resources'] 

    extractor = CXXVariableReadWriteExtractor(source_file, header_file, target_class_name, compile_args)

    if extractor.parse(): # 这个调用现在会分别处理 TranslationUnitLoadError 和 diagnostics
        # --- 在解析后，打印 AST 到文件 ---
        extractor.print_ast_to_file("MyClass_AST.txt", max_depth=15) # 可以调整 max_depth
        # ---

        extractor.extract_operations()
        operations = extractor.get_operations()
        print("\n--- Extracted Read/Write Operations ---")
        for op in operations:
            print(f"Function: {op['function']:<20} | "
                  f"Variable: {op['variable']:<10} | "
                  f"Operation: {op['operation']:<5} | "
                  f"Location: {op['location'][0]}:{op['location'][1]}:{op['location'][2]}")

    print("\n" + "="*50)
    print("Testing Interface Implementation Class...")
    extractor_interface = CXXVariableReadWriteExtractor(source_file, header_file, "ConcreteProcessor", compile_args)
    if extractor_interface.parse():
        # --- 也可以为另一个类打印 AST ---
        extractor_interface.print_ast_to_file("ConcreteProcessor_AST.txt", max_depth=15)
        # ---
        extractor_interface.extract_operations()
        operations_interface = extractor_interface.get_operations()
        print("\n--- Extracted Read/Write Operations for ConcreteProcessor ---")
        for op in operations_interface:
            print(f"Function: {op['function']:<20} | "
                  f"Variable: {op['variable']:<10} | "
                  f"Operation: {op['operation']:<5} | "
                  f"Location: {op['location'][0]}:{op['location'][1]}:{op['location'][2]}")

    # os.remove("MyClass.h")
    # os.remove("MyClass.cpp")
    # 可选：删除生成的 AST 文件
    # os.remove("MyClass_AST.txt")
    # os.remove("ConcreteProcessor_AST.txt")