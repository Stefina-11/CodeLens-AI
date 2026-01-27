from codelens_ai.core.static_analyzer import StaticAnalyzer
import ast

def test_unused_variable_detection():
    code = """
def func():
    x = 10
    y = 20 # unused
    print(x)
"""
    # Add parent for nodes for proper traversal in StaticAnalyzer
    tree = ast.parse(code)
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node
    
    analyzer = StaticAnalyzer(code)
    analyzer.tree = tree # Replace with modified tree
    issues = analyzer.analyze()
    
    unused_vars = [issue for issue in issues if issue.issue_type == "Unused Variable"]
    assert len(unused_vars) == 1
    assert unused_vars[0].line == 3
    assert "y" in unused_vars[0].explanation

def test_nested_loops_detection():
    code = """
def func(n):
    for i in range(n):
        for j in range(n):
            for k in range(n):
                pass
"""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node
    analyzer = StaticAnalyzer(code)
    analyzer.tree = tree
    issues = analyzer.analyze()
    
    nested_loops = [issue for issue in issues if issue.issue_type == "Nested Loops"]
    assert len(nested_loops) == 1
    assert nested_loops[0].line == 4 # Innermost loop
    assert "Highly nested loops detected (depth: 3)" in nested_loops[0].explanation

def test_long_function_detection():
    long_code = "\n".join(["    pass"] * 60)
    code = f"""
def long_func():
{long_code}
"""
    analyzer = StaticAnalyzer(code)
    issues = analyzer.analyze()
    
    long_funcs = [issue for issue in issues if issue.issue_type == "Long Function"]
    assert len(long_funcs) == 1
    assert long_funcs[0].line == 2
    assert "long_func" in long_funcs[0].explanation
    assert "60 lines" in long_funcs[0].explanation

def test_hardcoded_value_detection():
    code = """
CONFIG_KEY = 123456789 # magic number
STATUS_MESSAGE = "This is a very very very very very very very long status message that should be a constant."
def calculate():
    result = 3.141592653589793 * 2000000 # another magic number
"""
    analyzer = StaticAnalyzer(code)
    issues = analyzer.analyze()

    hardcoded = [issue for issue in issues if issue.issue_type == "Hardcoded Value"]
    assert len(hardcoded) == 3
    assert any("123456789" in issue.explanation for issue in hardcoded)
    assert any("long status message" in issue.explanation for issue in hardcoded)
    assert any("2000000" in issue.explanation for issue in hardcoded)

def test_infinite_loop_detection():
    code = """
def endless_loop():
    while True:
        print("running")

def controlled_loop():
    while True:
        if some_condition():
            break
"""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node
    analyzer = StaticAnalyzer(code)
    analyzer.tree = tree
    issues = analyzer.analyze()

    infinite_loops = [issue for issue in issues if issue.issue_type == "Potential Infinite Loop"]
    assert len(infinite_loops) == 1
    assert infinite_loops[0].line == 3
    assert "while True" in infinite_loops[0].explanation

def test_poor_naming_convention_detection():
    code = """
class My_Class:
    def a_function(self):
        myVariable = 10

def anotherFunction():
    Another_Var = 20
"""
    analyzer = StaticAnalyzer(code)
    issues = analyzer.analyze()

    naming_issues = [issue for issue in issues if issue.issue_type == "Poor Naming Convention"]
    assert len(naming_issues) == 4
    assert any("My_Class" in issue.explanation for issue in naming_issues)
    assert any("a_function" in issue.explanation for issue in naming_issues)
    assert any("myVariable" in issue.explanation for issue in naming_issues)
    assert any("anotherFunction" in issue.explanation for issue in naming_issues)

def test_no_issues_detection():
    code = """
def good_function(arg_one: int, arg_two: str) -> str:
    result = f"The arguments are {arg_one} and {arg_two}"
    if arg_one > 0:
        return result.upper()
    return result.lower()
"""
    analyzer = StaticAnalyzer(code)
    issues = analyzer.analyze()
    assert len(issues) == 0
