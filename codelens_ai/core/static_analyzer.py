import ast
import libcst as cst
from typing import List, Dict, Any
from loguru import logger

class Issue:
    """
    Represents a code issue found during static analysis.
    """
    def __init__(
        self, issue_type: str, severity: str, line: int, explanation: str, suggestion: str = ""
    ) -> None:
        self.issue_type = issue_type
        self.severity = severity
        self.line = line
        self.explanation = explanation
        self.suggestion = suggestion

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts the Issue object to a dictionary.
        """
        return {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "line": self.line,
            "explanation": self.explanation,
            "suggestion": self.suggestion,
        }


class StaticAnalyzer(cst.CSTVisitor):
    """
    Performs static analysis on Python code to detect various issues.
    Uses both AST for structural analysis and LibCST for stylistic/contextual analysis.
    """

    def __init__(self, code: str) -> None:
        super().__init__()
        self.code = code
        self.issues: List[Issue] = []
        self.tree = ast.parse(code)

    def analyze(self) -> List[Issue]:
        """
        Runs all static analysis checks and returns a list of detected issues.
        """
        logger.info("Starting static analysis...")
        self._check_unused_variables_ast()
        self._check_nested_loops_ast()
        self._check_long_functions_ast()
        self._check_hardcoded_values_ast()
        self._check_infinite_loops_ast()
        self._check_poor_naming_conventions_ast()
        # self._check_poor_naming_conventions_libcst() # Example for libcst, but AST covers most for now
        logger.info(f"Static analysis completed. Found {len(self.issues)} issues.")
        return self.issues

    def _add_issue(self, issue_type: str, severity: str, line: int, explanation: str, suggestion: str = "") -> None:
        """
        Helper method to add an issue to the list.
        """
        self.issues.append(Issue(issue_type, severity, line, explanation, suggestion))

    def _check_unused_variables_ast(self) -> None:
        """
        Detects unused variables using AST.
        This is a basic implementation and might have false positives/negatives for complex flows.
        """
        logger.debug("Checking for unused variables...")
        analyzer = UnusedVariableAnalyzer()
        analyzer.visit(self.tree)
        for var_name, line_num in analyzer.unused_variables:
            self._add_issue(
                "Unused Variable",
                "Low",
                line_num,
                f"Variable '{var_name}' is defined but never used.",
                f"Consider removing variable '{var_name}' if it's not needed, or ensure it's used."
            )

    def _check_nested_loops_ast(self) -> None:
        """
        Detects excessively nested loops using AST.
        """
        logger.debug("Checking for nested loops...")
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.For, ast.While)):
                nested_level = 0
                current_node = node
                while current_node:
                    if isinstance(current_node, (ast.For, ast.While)):
                        nested_level += 1
                    current_node = getattr(current_node, 'parent', None)
                if nested_level >= 3:  # Threshold for highly nested loops
                    self._add_issue(
                        "Nested Loops",
                        "High",
                        node.lineno,
                        f"Highly nested loops detected (depth: {nested_level}). This can lead to performance issues and reduce readability.",
                        "Refactor the code to reduce loop nesting. Consider extracting inner loop logic into separate functions or using more efficient data structures/algorithms. Time complexity can drastically increase with nested loops (e.g., O(n^3) for 3 nested loops)."
                    )

    def _check_long_functions_ast(self) -> None:
        """
        Detects functions that are too long using AST.
        """
        logger.debug("Checking for long functions...")
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef):
                # Calculate lines of code for the function body
                try:
                    start_line = node.lineno
                    end_line = node.body[-1].lineno
                    # Account for multi-line statements and decorators by checking the end of the last statement
                    # This is a simplification; a more accurate count would parse source directly.
                    function_length = end_line - start_line + 1

                    if function_length > 50:  # Threshold for long functions
                        self._add_issue(
                            "Long Function",
                            "Medium",
                            node.lineno,
                            f"Function '{node.name}' is too long ({function_length} lines). Long functions are harder to understand and maintain.",
                            "Break down function '{node.name}' into smaller, more focused functions. This improves readability, testability, and reusability."
                        )
                except IndexError: # Empty function body
                    pass

    def _check_hardcoded_values_ast(self) -> None:
        """
        Detects common hardcoded values (e.g., magic numbers, strings used as configuration) using AST.
        """
        logger.debug("Checking for hardcoded values...")
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant):
                # Heuristic for hardcoded values: magic numbers or long strings
                if isinstance(node.value, (int, float)) and abs(node.value) > 100 and node.value not in [0, 1]:
                    # Exclude common small numbers, but flag large magic numbers
                    self._add_issue(
                        "Hardcoded Value",
                        "Medium",
                        node.lineno,
                        f"Magic number '{node.value}' detected. Hardcoding values makes code less flexible and harder to maintain.",
                        f"Replace '{node.value}' with a named constant or configuration variable to improve readability and maintainability."
                    )
                elif isinstance(node.value, str) and len(node.value) > 20 and '\n' not in node.value:
                    # Flag long strings that might be configuration or repeated messages
                    self._add_issue(
                        "Hardcoded Value",
                        "Medium",
                        node.lineno,
                        f"Long hardcoded string '{node.value[:30]}...' detected. Consider using constants or external configuration.",
                        "Replace this hardcoded string with a named constant, or load from a configuration file/environment variable."
                    )

    def _check_infinite_loops_ast(self) -> None:
        """
        Detects potential infinite loops by looking for 'while True' without a break/return.
        This is a heuristic and may not catch all cases, especially with complex conditions.
        """
        logger.debug("Checking for potential infinite loops...")
        for node in ast.walk(self.tree):
            if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value is True:
                has_break_or_return = False
                for sub_node in ast.walk(node):
                    if isinstance(sub_node, (ast.Break, ast.Return)) and self._is_child_of(sub_node, node):
                        has_break_or_return = True
                        break
                if not has_break_or_return:
                    self._add_issue(
                        "Potential Infinite Loop",
                        "High",
                        node.lineno,
                        "'while True' loop detected without an apparent 'break' or 'return' statement. This might lead to an infinite loop.",
                        "Ensure there's a 'break' or 'return' statement within the 'while True' loop, or use a conditional expression for the loop if appropriate."
                    )

    def _is_child_of(self, child_node: ast.AST, parent_node: ast.AST) -> bool:
        """
        Checks if a child_node is directly or indirectly a child of parent_node.
        """
        for node in ast.walk(parent_node):
            if node is child_node:
                return True
        return False

    def _check_poor_naming_conventions_ast(self) -> None:
        """
        Detects poor naming conventions (e.g., non-snake_case for variables/functions,
        non-CapWords for classes) using AST.
        """
        logger.debug("Checking for poor naming conventions...")
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef):
                if not (node.name.islower() and '_' in node.name) and not node.name.startswith('__'): # Simple snake_case check, ignores dunder methods
                    self._add_issue(
                        "Poor Naming Convention",
                        "Low",
                        node.lineno,
                        f"Function name '{node.name}' does not follow snake_case convention (PEP8).",
                        f"Rename function '{node.name}' to follow snake_case (e.g., '{node.name.lower().replace('-', '_')}')."
                    )
            elif isinstance(node, ast.ClassDef):
                if not node.name[0].isupper() or '_' in node.name:
                    self._add_issue(
                        "Poor Naming Convention",
                        "Low",
                        node.lineno,
                        f"Class name '{node.name}' does not follow CapWords convention (PEP8).",
                        f"Rename class '{node.name}' to follow CapWords convention (e.g., '{node.name.replace('_', '').title()}')."
                    )
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                # Check variable names when they are assigned (store context)
                var_name = node.id
                if not (var_name.islower() and '_' in var_name) and not var_name.startswith('_') and not var_name.isupper():
                    # Ignore dunder, single underscore, and ALL_CAPS constants
                    self._add_issue(
                        "Poor Naming Convention",
                        "Low",
                        node.lineno,
                        f"Variable name '{var_name}' does not follow snake_case convention (PEP8).",
                        f"Rename variable '{var_name}' to follow snake_case (e.g., '{var_name.lower().replace('-', '_')}')."
                    )


class UnusedVariableAnalyzer(ast.NodeVisitor):
    """
    AST visitor to find unused variables.
    """
    def __init__(self) -> None:
        self.defined_variables: Dict[str, int] = {}
        self.used_variables: set[str] = set()
        self.unused_variables: List[tuple[str, int]] = []

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.defined_variables[target.id] = node.lineno
            elif isinstance(target, (ast.Tuple, ast.List)):
                for elt in target.elts:
                    if isinstance(elt, ast.Name):
                        self.defined_variables[elt.id] = node.lineno
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, (ast.Load, ast.Del)):
            self.used_variables.add(node.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Local scope for function parameters and variables defined within it
        # This simple analyzer doesn't handle nested scopes perfectly but provides a good start.
        # For true accuracy, a symbol table approach would be needed.
        outer_defined = self.defined_variables.copy()
        outer_used = self.used_variables.copy()

        self.defined_variables = {}
        self.used_variables = set()

        for arg in node.args.args:
            self.defined_variables[arg.arg] = arg.lineno

        self.generic_visit(node)

        for var, line in self.defined_variables.items():
            if var not in self.used_variables:
                self.unused_variables.append((var, line))
        
        self.defined_variables = outer_defined
        self.used_variables = outer_used

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Class scope, similarly simplified
        outer_defined = self.defined_variables.copy()
        outer_used = self.used_variables.copy()

        self.defined_variables = {}
        self.used_variables = set()

        self.generic_visit(node)

        for var, line in self.defined_variables.items():
            if var not in self.used_variables:
                self.unused_variables.append((var, line))
        
        self.defined_variables = outer_defined
        self.used_variables = outer_used

    def report_unused(self) -> List[tuple[str, int]]:
        """
        Reports variables that were defined but never used globally.
        """
        global_unused = []
        for var, line in self.defined_variables.items():
            if var not in self.used_variables:
                global_unused.append((var, line))
        return global_unused


# Example usage (for testing purposes)
if __name__ == "__main__":
    sample_code = """
def my_function(a, b):
    x = 1000000000  # Hardcoded value
    y = 20
    if a > 0:
        for i in range(b):
            for j in range(10):
                for k in range(5):
                    result = i + j + k
                    print(result)
    z = 30 # Unused variable
    while True:
        pass # Potential infinite loop
    return a + b

class MyClass:
    def __init__(self, data):
        self.data_store = data # Poor naming: data_store is fine, but if it was just 'd'
        another_variable = 10 # Unused in class scope

def AnotherFunction(arg_one, arg_two):
    long_string_constant = "This is a very very very very very very very very very very very very very very very long string that might be hardcoded for configuration purposes."
    unused_var_global = 1
    print(long_string_constant)
    return arg_one * arg_two

"""

    # Add a parent attribute to AST nodes for easier traversal (not standard, but helpful for some checks)
    for node in ast.walk(ast.parse(sample_code)):
        for child in ast.iter_child_nodes(node):
            child.parent = node

    analyzer = StaticAnalyzer(sample_code)
    issues = analyzer.analyze()

    for issue in issues:
        print(f"[{issue.severity}] {issue.issue_type} at line {issue.line}: {issue.explanation}")
        if issue.suggestion:
            print(f"  Suggestion: {issue.suggestion}")
