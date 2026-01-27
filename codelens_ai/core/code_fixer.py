"""
Code Fixer Module
Generates corrected code based on detected issues and supports multiple languages.
"""
import re
from typing import List, Dict, Any, Tuple
from codelens_ai.core.static_analyzer import Issue
from loguru import logger


class CodeFixer:
    """
    Generates corrected and improved code based on detected issues.
    Supports Python and other languages.
    """

    def __init__(self):
        self.supported_languages = ["python", "javascript", "typescript", "java", "cpp", "csharp"]
        logger.info("CodeFixer initialized.")

    def generate_corrected_code(self, code: str, issues: List[Dict[str, Any]], language: str = "python") -> str:
        """
        Generates corrected code by applying fixes for detected issues.
        
        Args:
            code: Original source code
            issues: List of detected issues with line numbers and suggestions
            language: Programming language (default: python)
            
        Returns:
            Corrected code string
        """
        if language.lower() not in self.supported_languages:
            logger.warning(f"Language {language} not explicitly supported, attempting Python fixes")
            language = "python"

        corrected_code = code
        
        # Sort issues by line number in reverse to avoid line number shifts
        sorted_issues = sorted(issues, key=lambda x: x.get("line", 0), reverse=True)
        
        for issue in sorted_issues:
            try:
                corrected_code = self._apply_fix(corrected_code, issue, language)
            except Exception as e:
                logger.warning(f"Could not apply fix for issue at line {issue.get('line')}: {e}")
                continue

        return corrected_code

    def _apply_fix(self, code: str, issue: Dict[str, Any], language: str) -> str:
        """
        Applies a specific fix to the code based on the issue.
        """
        lines = code.split('\n')
        line_num = issue.get("line", 0)
        issue_type = issue.get("issue_type", "").lower()
        
        if line_num <= 0 or line_num > len(lines):
            return code

        # Adjust for 0-indexed arrays
        idx = line_num - 1

        # Language-specific fixes
        if language.lower() == "python":
            return self._apply_python_fixes(lines, idx, issue_type, issue)
        elif language.lower() in ["javascript", "typescript"]:
            return self._apply_javascript_fixes(lines, idx, issue_type, issue)
        elif language.lower() == "java":
            return self._apply_java_fixes(lines, idx, issue_type, issue)
        elif language.lower() in ["cpp", "c++"]:
            return self._apply_cpp_fixes(lines, idx, issue_type, issue)
        elif language.lower() == "csharp":
            return self._apply_csharp_fixes(lines, idx, issue_type, issue)
        
        return code

    def _apply_python_fixes(self, lines: List[str], idx: int, issue_type: str, issue: Dict[str, Any]) -> str:
        """Apply Python-specific fixes."""
        explanation = issue.get("explanation", "").lower()
        
        # Unused variable
        if "unused variable" in explanation or "assigned to but never used" in explanation:
            # Remove or comment out the assignment
            lines[idx] = re.sub(r'^(\s*)(\w+)\s*=\s*(.+)$', r'\1# Unused: \2 = \3', lines[idx])
        
        # Undefined name
        elif "undefined name" in explanation or "not defined" in explanation:
            lines[idx] = f"{lines[idx]}  # FIXME: Undefined name - check imports or definition"
        
        # Missing imports
        elif "import" in explanation:
            lines.insert(0, "# FIXME: Add required imports at the top of the file")
        
        # Hardcoded values
        elif "hardcoded" in explanation or "magic number" in explanation:
            lines[idx] = re.sub(r'(\d+)', r'CONST_VALUE_\1  # TODO: Extract to constant', lines[idx])
        
        # Bad variable name
        elif "bad variable name" in explanation or "snake_case" in explanation:
            match = re.search(r'\b([a-zA-Z_]\w*)\b', lines[idx])
            if match:
                old_name = match.group(1)
                new_name = self._to_snake_case(old_name)
                if new_name != old_name:
                    lines[idx] = lines[idx].replace(old_name, new_name, 1)
        
        # Bare except
        elif "bare except" in explanation:
            lines[idx] = re.sub(r'except\s*:', r'except Exception:', lines[idx])
        
        # Infinite loop
        elif "infinite loop" in explanation or "while true" in explanation.lower():
            lines[idx] = lines[idx].replace("while True:", "while condition_to_exit:  # FIXME: Define exit condition")
        
        return '\n'.join(lines)

    def _apply_javascript_fixes(self, lines: List[str], idx: int, issue_type: str, issue: Dict[str, Any]) -> str:
        """Apply JavaScript/TypeScript-specific fixes."""
        explanation = issue.get("explanation", "").lower()
        
        # Missing semicolons
        if "semicolon" in explanation:
            if not lines[idx].rstrip().endswith(';') and not lines[idx].rstrip().endswith('{') and not lines[idx].rstrip().endswith('}'):
                lines[idx] = lines[idx].rstrip() + ';'
        
        # Unused variables
        elif "unused" in explanation:
            lines[idx] = f"// {lines[idx]}  // TODO: Remove unused variable"
        
        # Var instead of let/const
        elif "var" in explanation:
            lines[idx] = lines[idx].replace("var ", "const ", 1)
        
        # Missing error handling
        elif "error" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Add error handling"
        
        return '\n'.join(lines)

    def _apply_java_fixes(self, lines: List[str], idx: int, issue_type: str, issue: Dict[str, Any]) -> str:
        """Apply Java-specific fixes."""
        explanation = issue.get("explanation", "").lower()
        
        # Unused variable
        if "unused" in explanation:
            lines[idx] = f"// {lines[idx]}  // TODO: Remove unused variable"
        
        # Missing null check
        elif "null" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Add null check"
        
        # Resource not closed
        elif "resource" in explanation or "close" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Use try-with-resources or ensure proper closure"
        
        return '\n'.join(lines)

    def _apply_cpp_fixes(self, lines: List[str], idx: int, issue_type: str, issue: Dict[str, Any]) -> str:
        """Apply C++ specific fixes."""
        explanation = issue.get("explanation", "").lower()
        
        # Memory leak
        if "memory" in explanation or "leak" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Check for memory leaks - use smart pointers"
        
        # Unused variable
        elif "unused" in explanation:
            lines[idx] = f"// {lines[idx]}  // TODO: Remove unused variable"
        
        return '\n'.join(lines)

    def _apply_csharp_fixes(self, lines: List[str], idx: int, issue_type: str, issue: Dict[str, Any]) -> str:
        """Apply C# specific fixes."""
        explanation = issue.get("explanation", "").lower()
        
        # Unused variables
        if "unused" in explanation:
            lines[idx] = f"// {lines[idx]}  // TODO: Remove unused variable"
        
        # Null reference
        elif "null" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Add null check"
        
        # Resource disposal
        elif "dispose" in explanation:
            lines[idx] = f"{lines[idx]}  // FIXME: Implement IDisposable or use 'using' statement"
        
        return '\n'.join(lines)

    def _to_snake_case(self, name: str) -> str:
        """Convert camelCase or PascalCase to snake_case."""
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

    def generate_corrected_code_with_comments(self, code: str, issues: List[Dict[str, Any]], language: str = "python") -> str:
        """
        Generates corrected code with inline comments explaining changes.
        
        Args:
            code: Original source code
            issues: List of detected issues
            language: Programming language
            
        Returns:
            Corrected code with explanatory comments
        """
        corrected = self.generate_corrected_code(code, issues, language)
        
        # Add header comment
        if language.lower() == "python":
            header = "# ============================================\n# CORRECTED CODE\n# This code has been automatically improved based on detected issues.\n# Review the FIXME and TODO comments for manual changes.\n# ============================================\n\n"
        elif language.lower() in ["javascript", "typescript", "java", "csharp", "cpp"]:
            header = "/* ============================================\n * CORRECTED CODE\n * This code has been automatically improved based on detected issues.\n * Review the FIXME and TODO comments for manual changes.\n * ============================================ */\n\n"
        else:
            header = ""
        
        return header + corrected

    def get_supported_languages(self) -> List[str]:
        """Returns list of supported languages."""
        return self.supported_languages
