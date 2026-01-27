from codelens_ai.core.metrics_analyzer import MetricsAnalyzer

def test_complexity_analysis():
    code = """
def simple_func():
    pass

def complex_func(a, b):
    if a > 0:
        for i in range(b):
            if i % 2 == 0:
                pass
    return a + b
"""
    analyzer = MetricsAnalyzer(code)
    results = analyzer.analyze()
    metrics = results["complexity_metrics"]

    assert "total_cyclomatic_complexity" in metrics
    assert "function_cyclomatic_complexity" in metrics
    assert "maintainability_index" in metrics
    assert metrics["total_cyclomatic_complexity"] > 0
    assert metrics["function_cyclomatic_complexity"]["simple_func"]["complexity"] == 1
    assert metrics["function_cyclomatic_complexity"]["complex_func"]["complexity"] > 1
    assert metrics["maintainability_index"] > 0

def test_security_analysis_no_issues():
    code = """
def safe_code():
    x = 10
    return x
"""
    analyzer = MetricsAnalyzer(code)
    results = analyzer.analyze()
    security_issues = results["security_issues"]
    assert len(security_issues) == 0

def test_security_analysis_with_issues():
    code = """
import os

def insecure_function(password):
    # Hardcoded password - should be flagged (B105)
    if password == "admin123":
        print("Logged in")
    os.system("echo hello")
    eval("1+1")
"""
    analyzer = MetricsAnalyzer(code)
    results = analyzer.analyze()
    security_issues = results["security_issues"]

    assert len(security_issues) >= 3
    assert any("B105" in issue["issue_text"] for issue in security_issues)
    assert any("B605" in issue["issue_text"] for issue in security_issues)
    assert any("B307" in issue["issue_text"] for issue in security_issues)
