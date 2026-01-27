from codelens_ai.core.metrics_analyzer import MetricsAnalyzer

def test_analyze_complexity():
    code = """
def add(a, b):
    return a + b
"""
    analyzer = MetricsAnalyzer(code)
    results = analyzer.analyze()
    assert results["complexity_metrics"]["cyclomatic_complexity"] == 1
    assert results["complexity_metrics"]["maintainability_index"] > 0

def test_analyze_security_no_issues():
    code = """
def safe_function():
    return "This is safe"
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