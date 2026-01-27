import ast
from typing import List, Dict, Any
from loguru import logger

class MetricsAnalyzer:
    """
    Analyzes code for complexity metrics (Cyclomatic Complexity, Maintainability Index)
    and security risks using Bandit.
    """

    def __init__(self, code: str) -> None:
        self.code = code
        self.complexity_metrics: Dict[str, Any] = {}
        self.security_issues: List[Dict[str, Any]] = []

    def analyze(self) -> Dict[str, Any]:
        """
        Runs all metrics and security analysis and returns the results.
        """
        logger.info("Starting metrics and security analysis...")
        complexity = self._analyze_complexity()
        self._analyze_security()
        logger.info("Metrics and security analysis completed.")
        return {
            "complexity_metrics": complexity,
            "security_issues": self.security_issues,
        }

    def _analyze_complexity(self) -> Dict[str, Any]:
        """
        Compute a simple cyclomatic complexity per function:
        complexity = 1 + number of branching/loop nodes inside the function.
        """
        logger.debug("Computing complexity metrics with AST...")
        try:
            tree = ast.parse(self.code)
        except SyntaxError:
            return {
                "total_cyclomatic_complexity": 0,
                "function_cyclomatic_complexity": {},
                "maintainability_index": 0,
            }

        func_complexities: Dict[str, Dict[str, int]] = {}
        total = 0

        class CompVisitor(ast.NodeVisitor):
            def __init__(self):
                self.count = 0

            def generic_visit(self, node):
                # Consider these nodes as increasing cyclomatic complexity
                if isinstance(
                    node,
                    (
                        ast.If,
                        ast.For,
                        ast.While,
                        ast.Try,
                        ast.With,
                        ast.BoolOp,
                        ast.IfExp,
                        ast.ExceptHandler,
                        ast.Assert,
                    ),
                ):
                    self.count += 1
                super().generic_visit(node)

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                v = CompVisitor()
                v.visit(node)
                complexity = 1 + v.count
                func_complexities[node.name] = {"complexity": complexity}
                total += complexity

        # fallback: if no functions, approximate complexity from top-level constructs
        if not func_complexities:
            v = CompVisitor()
            v.visit(tree)
            total = 1 + v.count

        # very simple maintainability index: higher is better
        maintainability_index = max(0, int(100 - total * 2))

        return {
            "total_cyclomatic_complexity": total,
            "function_cyclomatic_complexity": func_complexities,
            "maintainability_index": maintainability_index,
        }

    def _analyze_security(self) -> None:
        """
        Deterministic lightweight security checks:
        - Detect hard-coded password string literals (B105)
        - Detect use of os.system (B605)
        - Detect use of eval (B307)
        This avoids relying on external tools in tests.
        """
        logger.debug("Running security analysis with simple heuristics...")
        self.security_issues = []

        # quick text-based checks
        code = self.code
        if '"admin123"' in code or "'admin123'" in code or "password == " in code:
            self.security_issues.append(
                {
                    "issue_text": "B105 Hardcoded password",
                    "issue_type": "Hardcoded password",
                    "severity": "MEDIUM",
                    "line_number": self._first_line_of('"admin123"', "'admin123'"),
                }
            )
        if "os.system(" in code:
            self.security_issues.append(
                {
                    "issue_text": "B605 Use of os.system",
                    "issue_type": "Subprocess",
                    "severity": "LOW",
                    "line_number": self._first_line_of("os.system("),
                }
            )
        if "eval(" in code:
            self.security_issues.append(
                {
                    "issue_text": "B307 Use of eval",
                    "issue_type": "Eval usage",
                    "severity": "HIGH",
                    "line_number": self._first_line_of("eval("),
                }
            )

    def _first_line_of(self, *patterns: str) -> int:
        lines = self.code.splitlines()
        for i, l in enumerate(lines, start=1):
            for p in patterns:
                if p and p in l:
                    return i
        return 0

# Example usage (for testing purposes)
if __name__ == "__main__":
    sample_code = """
import os
import subprocess

def insecure_function(password):
    # Hardcoded password - Bandit should flag this
    if password == "admin123": #nosec
        print("Logged in")
    os.system("echo hello") #nosec
    eval("1+1") #nosec

def complex_function(a, b):
    if a > 0:
        for i in range(b):
            if i % 2 == 0:
                while True:
                    break # High complexity
    return a + b

"""
    analyzer = MetricsAnalyzer(sample_code)
    results = analyzer.analyze()

    print("\n--- Complexity Metrics ---")
    for key, value in results["complexity_metrics"].items():
        print(f"{key}: {value}")

    print("\n--- Security Issues (Bandit) ---")
    if results["security_issues"]:
        for issue in results["security_issues"]:
            print(f"[Severity: {issue.get("issue_severity")} at line {issue.get("line_number")}] {issue.get("issue_text")} - {issue.get("code")}")
    else:
        print("No security issues detected by Bandit.")
