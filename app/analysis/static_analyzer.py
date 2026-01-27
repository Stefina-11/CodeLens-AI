"""
Static analyzer using ast + libcst for lightweight checks:
- unused variables (simple heuristic)
- nested loops
- long functions
- hardcoded values
- infinite loops (while True without break)
- poor naming conventions (non-snake_case)
"""
from __future__ import annotations
import ast
from typing import List, Dict, Any, Optional
import re
from libcst import parse_module, CSTVisitor, FunctionDef, Name, Assign
from dataclasses import dataclass

# thresholds
LONG_FUNCTION_LINES = 50


@dataclass
class Issue:
    type: str
    severity: str
    line: int
    message: str
    suggestion: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "severity": self.severity,
            "line": self.line,
            "message": self.message,
            "suggestion": self.suggestion,
        }


def to_issue(type_: str, severity: str, line: int, message: str, suggestion: str, fixed_code: Optional[str] = None) -> Dict[str, Any]:
    """Return issue dict and optionally include a suggested fixed_code (best-effort)."""
    d = Issue(type_, severity, line, message, suggestion).to_dict()
    if fixed_code:
        d["fixed_code"] = fixed_code
    else:
        d["fixed_code"] = None
    return d

def _snake_case(name: str) -> str:
    # very small heuristic camelCase -> snake_case
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", name)
    s2 = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1)
    return s2.replace("-", "_").lower()

def generate_fix(orig_code: str, issue: Dict[str, Any]) -> Optional[str]:
    """Return a best-effort single-issue fix: produce modified code (string) or None."""
    code = orig_code
    typ = issue.get("type", "")
    msg = issue.get("message", "")
    try:
        if typ == "Poor Naming" and "Function name" in msg:
            m = re.search(r"Function name '([^']+)'", msg)
            if m:
                name = m.group(1)
                new = _snake_case(name)
                # replace first 'def name(' only
                new_code = re.sub(rf"(def\s+){re.escape(name)}(\s*\()", rf"\1{new}\2", code, count=1)
                return new_code
        if typ == "Infinite Loop":
            # insert a small exit comment + break into the first while True: block
            new_code = re.sub(r"while\s+True\s*:\s*(\n)", "while True:\n    # Added exit condition (example)\n    break\n", code, count=1)
            return new_code if new_code != code else None
        if typ == "Unused Variable":
            m = re.search(r"Variable '([^']+)' is assigned", msg)
            if m:
                var = m.group(1)
                # remove simple single-line assignments to that var
                new_lines = []
                for ln in code.splitlines():
                    if re.match(rf"^\s*{re.escape(var)}\s*=", ln):
                        continue
                    new_lines.append(ln)
                return "\n".join(new_lines)
        if typ == "Mutable Default Argument":
            # change def f(x=[]): -> def f(x=None): and add initializer
            m = re.search(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)", code)
            if m:
                fn = m.group(1)
                params = m.group(2)
                # find arg with [] or {} default
                new_params = params
                changed = False
                def repl_param(p):
                    nonlocal changed
                    if re.search(r"=\s*\[\s*\]|\=\s*\{\s*\}", p):
                        changed = True
                        return re.sub(r"=\s*\[\s*\]|\=\s*\{\s*\}", "=None", p)
                    return p
                new_params = ",".join(repl_param(p.strip()) for p in params.split(",")) if params.strip() else params
                if changed:
                    new_code = code.replace(f"{fn}({params})", f"{fn}({new_params})", 1)
                    # add initializer at start of function body
                    # find the function body indentation
                    lines = new_code.splitlines()
                    out = []
                    inserted = False
                    in_target = False
                    for ln in lines:
                        out.append(ln)
                        if not inserted and re.match(rf"^\s*def\s+{re.escape(fn)}\s*\(", ln):
                            in_target = True
                            continue
                        if in_target and re.match(r"^\s+\S", ln):
                            # first indented line in function body, insert initializer before it
                            # find arg names that were changed to None
                            for p in params.split(","):
                                if re.search(r"=\s*\[\s*\]|\=\s*\{\s*\}", p):
                                    argname = p.split("=")[0].strip()
                                    init = f"    if {argname} is None:\n        {argname} = []"
                                    out.insert(len(out)-1, init)
                                    break
                            inserted = True
                            in_target = False
                    return "\n".join(out)
        if typ == "Comparison to None":
            new_code = re.sub(r"==\s*None", "is None", code)
            new_code = re.sub(r"!=\s*None", "is not None", new_code)
            return new_code if new_code != code else None
        if typ == "Bare Except":
            # replace first bare except: with except Exception as e: and a re-raise comment
            new_code = re.sub(r"except\s*:\s*(\n)", "except Exception as e:\n    # handle or re-raise\n    raise\n", code, count=1)
            return new_code if new_code != code else None
    except Exception:
        pass
    return None

def _generate_lang_fix_for_off_by_one(code: str, language: str):
    """Detect for-loops using <= <arr>.length and suggest < instead (common off-by-one)."""
    # pattern: <= <name>.length
    m = re.search(r"(<=)\s*(\w+)\.length", code)
    if m:
        new_code = re.sub(r"<=\s*(\w+)\.length", r"< \1.length", code)
        # try to find the line number
        lines = code.splitlines()
        for i, ln in enumerate(lines, start=1):
            if "<=" in ln and ".length" in ln:
                return {
                    "type": "Potential Off-by-one",
                    "severity": "Medium",
                    "line": i,
                    "message": "For-loop uses '<=' with '.length' which often causes off-by-one indexing errors.",
                    "suggestion": "Use '<' when iterating up to .length in C-like languages (Java/JS).",
                    "fixed_code": new_code,
                }
    return None


def _generate_lang_off_by_one_issue(code: str, language: str):
    """Detect typical off-by-one patterns per language and return an issue dict or None."""
    lines = code.splitlines()
    lang = (language or "").lower()

    # JavaScript / Java / C / C++ / C-like: for (...) i <= arr.length / .size()
    if lang in ("javascript", "js", "java", "c", "cpp", "c++"):
        # look for <= ...length or <= ...size()
        for i, ln in enumerate(lines, start=1):
            # common JS/Java pattern: for (let i = 0; i <= arr.length; i++) ...
            if re.search(r"\bfor\s*\([^;]*;\s*[^;]*<=\s*[\w\.\[\]]+\.(?:length|size)\s*[^;]*;\s*[^)]*\)", ln):
                fixed_ln = re.sub(r"<=\s*([\w\.\[\]]+\.(?:length|size))", r"< \1", ln)
                new_code = "\n".join(lines[: i - 1] + [fixed_ln] + lines[i:])
                return {
                    "type": "Potential Off-by-one",
                    "severity": "Medium",
                    "line": i,
                    "message": "For-loop uses '<=' with '.length' or '.size()' which can cause out-of-bounds indexing.",
                    "suggestion": "Use '<' when iterating up to a container's length/size to avoid off-by-one errors.",
                    "fixed_code": new_code,
                }

    # Go: len(arr) usage
    if lang == "go":
        for i, ln in enumerate(lines, start=1):
            if re.search(r"\bfor\s+[^;]*;\s*[^;]*<=\s*len\(\s*[\w\.]+\s*\)\s*;\s*[^)]*\)", ln):
                fixed_ln = re.sub(r"<=\s*len\(\s*([\w\.]+)\s*\)", r"< len(\1)", ln)
                new_code = "\n".join(lines[: i - 1] + [fixed_ln] + lines[i:])
                return {
                    "type": "Potential Off-by-one",
                    "severity": "Medium",
                    "line": i,
                    "message": "For-loop uses '<=' with len(...) which can cause out-of-bounds indexing in Go.",
                    "suggestion": "Use '< len(...)' when iterating to avoid off-by-one errors.",
                    "fixed_code": new_code,
                }

    # Rust: inclusive range using ..= with .len()
    if lang == "rust":
        for i, ln in enumerate(lines, start=1):
            if re.search(r"\.\.\=\s*[\w\.\(\)]+\.len\(\)", ln):
                fixed_ln = ln.replace("..=", "..")
                new_code = "\n".join(lines[: i - 1] + [fixed_ln] + lines[i:])
                return {
                    "type": "Potential Off-by-one",
                    "severity": "Medium",
                    "line": i,
                    "message": "Inclusive range '..=' used with .len() may iterate one past the last index in Rust.",
                    "suggestion": "Use exclusive range '..' when iterating to arr.len() to avoid out-of-bounds.",
                    "fixed_code": new_code,
                }

    return None


def _generate_python_syntax_fix(code: str, exc: SyntaxError):
    """Return a best-effort auto-fix for common Python SyntaxError cases."""
    lines = code.splitlines()
    lineno = getattr(exc, "lineno", None)
    msg = getattr(exc, "msg", str(exc))
    # Try add missing colon on common control statements
    if lineno and 1 <= lineno <= len(lines):
        line = lines[lineno - 1]
        if re.match(r"^\s*(if|for|while|def|class|elif|else|try|except|with)\b.*[^:]\s*$", line):
            new_line = line.rstrip() + ":"
            new_lines = lines[: lineno - 1] + [new_line] + lines[lineno:]
            return "\n".join(new_lines)
    # Balance parens/brackets if EOF
    s = code
    opens = s.count("(") - s.count(")")
    opens_b = s.count("[") - s.count("]")
    opens_c = s.count("{") - s.count("}")
    add = ")" * max(0, opens) + "]" * max(0, opens_b) + "}" * max(0, opens_c)
    if add and ("unexpected EOF" in msg.lower() or "eof" in msg.lower() or "end of file" in msg.lower()):
        return code + "\n" + add
    # default hint
    return f"# Could not auto-fix reliably: {msg}\n# Inspect line {lineno or '?'} and correct syntax."

def analyze_code(code: str, language: str = "python") -> List[Dict[str, Any]]:
    """Run static checks and return list of issues.

    - For language == "python": run AST + libcst checks (detailed).
    - For other languages: run lightweight generic checks (long lines, TODO/FIXME, trailing whitespace).
    """
    issues: List[Dict[str, Any]] = []
    language = (language or "python").lower()
    # Generic, language-agnostic quick checks for non-Python snippets
    if language != "python":
        # quick generic checks
        for idx, line in enumerate(code.splitlines(), start=1):
            if len(line) > 120:
                issues.append(
                    to_issue(
                        "Long Line",
                        "Low",
                        idx,
                        "Line exceeds 120 characters which reduces readability.",
                        "Wrap long lines; prefer shorter functions and line breaks.",
                    )
                )
            if line.rstrip() != line:
                issues.append(
                    to_issue("Trailing Whitespace", "Low", idx, "Trailing whitespace.", "Remove trailing spaces.")
                )
            if "TODO" in line or "FIXME" in line or "XXX" in line:
                issues.append(
                    to_issue("Todo/Comment", "Low", idx, "Found TODO/FIXME/XXX comment.", "Address the comment or remove it.")
                )
        # language-specific heuristics (off-by-one in for-loops)
        off = _generate_lang_off_by_one_issue(code, language)
        if off:
            issues.append(to_issue(off["type"], off["severity"], off["line"], off["message"], off["suggestion"], fixed_code=off["fixed_code"]))
        return issues

    # Python-specific analysis
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        # create a syntax error issue with suggested fixed_code
        suggested = _generate_python_syntax_fix(code, e)
        issues.append(
            to_issue(
                "Syntax Error",
                "High",
                getattr(e, "lineno", 1),
                f"{getattr(e, 'msg', str(e))}",
                "Check syntax; a suggested fix is provided where possible.",
                fixed_code=suggested,
            )
        )
        return issues

    # collect imports and usage
    imported = set()
    used = set()
    # Unused variables: simple heuristic - vars assigned but never used
    assigned = {}
    # track imports to detect unused imports
    class ImportVisitor(ast.NodeVisitor):
        def visit_Import(self, node: ast.Import):
            for n in node.names:
                imported.add(n.asname or n.name.split(".")[0])

        def visit_ImportFrom(self, node: ast.ImportFrom):
            for n in node.names:
                imported.add(n.asname or n.name)

    ImportVisitor().visit(tree)

    class VarVisitor(ast.NodeVisitor):
        def visit_Name(self, node: ast.Name):
            if isinstance(node.ctx, ast.Store):
                assigned.setdefault(node.id, []).append(node.lineno)
            elif isinstance(node.ctx, ast.Load):
                used.add(node.id)
            self.generic_visit(node)

    VarVisitor().visit(tree)
    for var, lines in assigned.items():
        if var not in used and not var.startswith("_"):
            issues.append(
                to_issue(
                    "Unused Variable",
                    "Low",
                    lines[0],
                    f"Variable '{var}' is assigned but never used.",
                    f"Remove '{var}' or use it; consider prefixing with '_' if intentionally unused.",
                )
            )
    # unused imports
    for name in sorted(imported):
        if name not in used:
            issues.append(
                to_issue(
                    "Unused Import",
                    "Low",
                    1,
                    f"Imported name '{name}' is not used.",
                    "Remove unused imports to keep modules clean.",
                )
            )

    # Nested loops and infinite loops and long functions
    class LoopVisitor(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_For(self, node: ast.For):
            self.stack.append("for")
            if len(self.stack) > 1:
                issues.append(
                    to_issue(
                        "Nested Loop",
                        "Medium",
                        node.lineno,
                        "Nested loop detected - may be a performance risk",
                        "Refactor; consider using comprehensions, itertools, or flattening loops to reduce complexity.",
                    )
                )
            self.generic_visit(node)
            self.stack.pop()

        def visit_While(self, node: ast.While):
            self.stack.append("while")
            # infinite loop heuristic
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                # check for break inside
                has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
                if not has_break:
                    issues.append(
                        to_issue(
                            "Infinite Loop",
                            "High",
                            node.lineno,
                            "Detected 'while True' loop without 'break' - possible infinite loop",
                            "Add an exit condition or ensure a reachable 'break'.",
                        )
                    )
            if len(self.stack) > 1:
                issues.append(
                    to_issue(
                        "Nested Loop",
                        "Medium",
                        node.lineno,
                        "Nested loop detected - may be a performance risk",
                        "Refactor; consider using comprehensions, itertools, or flattening loops to reduce complexity.",
                    )
                )
            self.generic_visit(node)
            self.stack.pop()

    LoopVisitor().visit(tree)

    # Long functions & poor naming conventions & hardcoded literals via libcst
    module = parse_module(code)

    class Checker(CSTVisitor):
        def visit_FunctionDef(self, node: FunctionDef):
            # function length heuristic
            start = node.body.lpar or node.start
            try:
                # use node.range if available
                length = (node.body.range.end.line - node.body.range.start.line) if node.body and node.body.range else None
            except Exception:
                length = None
            # fallback: count lines in body text
            if length is None:
                # rough estimate
                body_text = node.body.code if hasattr(node.body, "code") else ""
                length = body_text.count("\n")
            if length and length > LONG_FUNCTION_LINES:
                issues.append(
                    to_issue(
                        "Long Function",
                        "Medium",
                        node.start.line,
                        f"Function '{node.name.value}' is long ({length} lines).",
                        "Split into smaller functions or refactor for readability and testability.",
                    )
                )
            # naming: function name should be snake_case
            if not re.match(r"^[a-z_][a-z0-9_]*$", node.name.value):
                issues.append(
                    to_issue(
                        "Poor Naming",
                        "Low",
                        node.start.line,
                        f"Function name '{node.name.value}' does not follow snake_case convention.",
                        "Rename to snake_case for Pythonic style and readability.",
                    )
                )
            # check mutable default args
            try:
                for default in node.params.defaults:
                    if default and default.__class__.__name__ in ("List", "Dict", "Set"):
                        issues.append(
                            to_issue(
                                "Mutable Default Argument",
                                "High",
                                node.start.line,
                                f"Function '{node.name.value}' uses a mutable default argument.",
                                "Use None and set the default inside the function to avoid shared mutable state.",
                            )
                        )
                        break
            except Exception:
                pass

        def visit_Assign(self, node: Assign):
            # hardcoded value heuristic: literal assigned to variable
            for target in node.targets:
                try:
                    if hasattr(node.value, "value") and isinstance(node.value.value, (str, int, float)):
                        issues.append(
                            to_issue(
                                "Hardcoded Value",
                                "Low",
                                node.start.line,
                                f"Hardcoded literal assigned to '{getattr(target, 'value', str(target))}'.",
                                "Consider configuration, constants module, or environment variables.",
                            )
                        )
                except Exception:
                    pass

        def visit_Name(self, node: Name):
            # variable naming
            if not re.match(r"^_[a-z0-9_]*$|^[a-z_][a-z0-9_]*$", node.value) and node.value.isidentifier():
                issues.append(
                    to_issue(
                        "Poor Naming",
                        "Low",
                        node.start.line,
                        f"Identifier '{node.value}' does not follow snake_case convention.",
                        "Rename to snake_case for readability.",
                    )
                )
        def visit_Dict(self, node):
            # duplicate literal keys
            keys = []
            for k in node.keys:
                if k is None:
                    continue
                try:
                    if hasattr(k, "value"):
                        keys.append(k.value)
                except Exception:
                    pass
            seen = set()
            for idx, k in enumerate(keys, start=1):
                if k in seen:
                    issues.append(
                        to_issue(
                            "Duplicate Dict Key",
                            "Low",
                            node.start.line,
                            f"Duplicate dict key '{k}' detected.",
                            "Remove or consolidate duplicate keys to avoid unexpected behavior.",
                        )
                    )
                    break
                seen.add(k)

    module.visit(Checker())

    # additional AST-level checks for Python
    # 1) bare excepts
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(
                to_issue(
                    "Bare Except",
                    "High",
                    node.lineno if hasattr(node, "lineno") else 1,
                    "Bare 'except' clause catches all exceptions and can hide bugs.",
                    "Catch specific exceptions or re-raise after handling.",
                )
            )
        # 2) comparisons to None using == or !=
        if isinstance(node, ast.Compare):
            for comp in node.comparators:
                if isinstance(comp, ast.Constant) and comp.value is None:
                    # if using Eq/NotEq operators
                    if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                        issues.append(
                            to_issue(
                                "Comparison to None",
                                "Low",
                                node.lineno,
                                "Use 'is' or 'is not' when comparing to None instead of '==' or '!='.",
                                "Replace '== None' with 'is None' and '!= None' with 'is not None'.",
                            )
                        )
        # 3) comparing to True/False via == (use 'if x:' or 'if not x:')
        if isinstance(node, ast.Compare):
            for comp in node.comparators:
                if isinstance(comp, ast.Constant) and isinstance(comp.value, bool):
                    if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                        issues.append(
                            to_issue(
                                "Boolean Comparison",
                                "Low",
                                node.lineno,
                                "Avoid comparing to True/False with '==' or '!='; use truthiness checks.",
                                "Use 'if x:' or 'if not x:' instead of 'if x == True'.",
                            )
                        )
        # 4) shadowing builtins
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            if node.id in dir(__builtins__):
                issues.append(
                    to_issue(
                        "Shadowing Builtin",
                        "Low",
                        getattr(node, "lineno", 1),
                        f"Identifier '{node.id}' shadows a Python builtin.",
                        "Rename to avoid unexpected behavior and improve readability.",
                    )
                )
        # 5) unreachable code after return in same block
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
            body = node.body if hasattr(node, "body") else []
            seen_return = False
            for stmt in body:
                if seen_return:
                    issues.append(
                        to_issue(
                            "Unreachable Code",
                            "Low",
                            getattr(stmt, "lineno", 1),
                            "Code after a return statement is unreachable.",
                            "Remove or move the code before the return as appropriate.",
                        )
                    )
                    break
                if isinstance(stmt, ast.Return):
                    seen_return = True

    # after all issues have been appended
    for idx, iss in enumerate(issues):
        try:
            # generate a best-effort fix for Python issues
            iss["fixed_code"] = generate_fix(code, iss)
        except Exception:
            iss["fixed_code"] = None

    # deduplicate by message+line
    seen = set()
    unique = []
    for i in issues:
        key = (i["type"], i["line"], i["message"])
        if key not in seen:
            seen.add(key)
            unique.append(i)
    return unique
