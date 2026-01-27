from typing import List, Dict, Any
from codelens_ai.core.static_analyzer import StaticAnalyzer, Issue
from codelens_ai.core.metrics_analyzer import MetricsAnalyzer
from codelens_ai.ml.bug_predictor import BugPredictor
from loguru import logger

class CodeReviewer:
    """
    Orchestrates the entire code review process, combining static analysis,
    complexity/security analysis, ML-driven bug prediction, explainability,
    scoring, and fix suggestions.
    """

    def __init__(self) -> None:
        self.bug_predictor = BugPredictor() # Initialize once
        logger.info("CodeReviewer initialized.")

    def review_code(self, code: str) -> Dict[str, Any]:
        """
        Performs a comprehensive review of the given Python code.
        """
        logger.info("Starting comprehensive code review...")
        
        # 1. Static Analysis
        static_analyzer = StaticAnalyzer(code)
        static_issues = static_analyzer.analyze()

        # 2. Metrics and Security Analysis
        metrics_analyzer = MetricsAnalyzer(code)
        metrics_results = metrics_analyzer.analyze()
        complexity_metrics = metrics_results.get("complexity_metrics", {})
        security_issues_raw = metrics_results.get("security_issues", [])
        
        # Convert Bandit issues to our Issue format for consistency
        security_issues: List[Issue] = []
        for sec_issue in security_issues_raw:
            # Bandit severity mapping: LOW, MEDIUM, HIGH, UNDEFINED
            severity_map = {"LOW": "Low", "MEDIUM": "Medium", "HIGH": "High"}
            severity = severity_map.get(sec_issue.get("issue_severity"), "Medium")
            
            security_issues.append(
                Issue(
                    issue_type="Security Warning",
                    severity=severity,
                    line=sec_issue.get("line_number", 0),
                    explanation=f"[{sec_issue.get("test_name")}] {sec_issue.get("issue_text")} (Confidence: {sec_issue.get("issue_confidence")}). Code: {sec_issue.get("code")}",
                    suggestion="Consult Bandit documentation for best practices or consider a secure alternative to the identified pattern."
                )
            )

        all_issues = static_issues + security_issues
        
        # 3. Prepare Features for ML Model
        loc = len(code.splitlines())
        total_cc = complexity_metrics.get("total_cyclomatic_complexity", 0)
        function_lengths = [len(f.body) for f in static_analyzer.tree.body if isinstance(f, ast.FunctionDef)]
        avg_function_length = sum(function_lengths) / len(function_lengths) if function_lengths else 0
        
        num_loops = 0
        num_conditionals = 0
        for node in ast.walk(static_analyzer.tree):
            if isinstance(node, (ast.For, ast.While)):
                num_loops += 1
            elif isinstance(node, (ast.If)):
                num_conditionals += 1

        ml_features = {
            "lines_of_code": loc,
            "cyclomatic_complexity": total_cc,
            "function_length": avg_function_length, # Using average for a module-level feature
            "num_loops": num_loops,
            "num_conditionals": num_conditionals,
        }

        # 4. ML Bug Prediction and Explainability
        bug_probability = self.bug_predictor.predict_bug_probability(ml_features)
        shap_explanations = self.bug_predictor.explain_prediction(ml_features)

        # 5. Scoring System
        quality_score, maintainability_score, risk_level = self._calculate_scores(
            static_issues,
            complexity_metrics,
            security_issues,
            bug_probability
        )

        # 6. Fix Suggestions (already integrated into Issue objects for static analysis and basic for security)
        # Further enhance suggestions based on overall context if needed here

        logger.info("Comprehensive code review completed.")
        return {
            "issues": [issue.to_dict() for issue in all_issues],
            "complexity_metrics": complexity_metrics,
            "security_issues": [issue.to_dict() for issue in security_issues],
            "ml_prediction": {
                "bug_probability": bug_probability,
                "explanation": shap_explanations,
            },
            "scores": {
                "code_quality_score": quality_score,
                "maintainability_score": maintainability_score,
                "risk_level": risk_level,
            },
            "analysis_summary": "Comprehensive analysis complete. Review the sections above for detailed findings."
        }

    def _calculate_scores(self,
        static_issues: List[Issue],
        complexity_metrics: Dict[str, Any],
        security_issues: List[Issue],
        bug_probability: float
    ) -> tuple[int, int, str]:
        """
        Calculates Code Quality Score, Maintainability Score, and Risk Level.
        """
        logger.debug("Calculating scores...")
        # Initialize scores
        code_quality_score = 100
        maintainability_score = 100
        risk_level = "Low"

        # Deduct from Code Quality based on issue severity
        for issue in static_issues + security_issues:
            if issue.severity == "High":
                code_quality_score -= 15
            elif issue.severity == "Medium":
                code_quality_score -= 7
            elif issue.severity == "Low":
                code_quality_score -= 2
        
        # Adjust Code Quality based on Maintainability Index
        # MI typically ranges from 0-100 (or higher), where higher is better
        mi = complexity_metrics.get("maintainability_index", 100)
        # Normalize MI to a 0-100 scale if it's not already, or cap it
        normalized_mi = min(max(mi, 0), 100) # Clamp MI between 0 and 100
        maintainability_score = int(normalized_mi) # direct mapping for simplicity

        # Further deduct from Code Quality for very low MI
        if maintainability_score < 20:
            code_quality_score -= 20
        elif maintainability_score < 50:
            code_quality_score -= 10

        # Adjust Code Quality based on Cyclomatic Complexity
        total_cc = complexity_metrics.get("total_cyclomatic_complexity", 0)
        if total_cc > 50: # Arbitrary threshold for high complexity across all functions
            code_quality_score -= 15
        elif total_cc > 20:
            code_quality_score -= 5

        # Adjust Code Quality based on ML bug prediction
        if bug_probability > 0.7: # High probability of bugs
            code_quality_score -= 20
        elif bug_probability > 0.4: # Medium probability
            code_quality_score -= 10

        # Ensure scores are not below 0
        code_quality_score = max(0, code_quality_score)
        maintainability_score = max(0, maintainability_score)

        # Determine Risk Level
        if code_quality_score < 40 or bug_probability > 0.7 or any(issue.severity == "High" for issue in static_issues + security_issues):
            risk_level = "High"
        elif code_quality_score < 70 or bug_probability > 0.4 or any(issue.severity == "Medium" for issue in static_issues + security_issues):
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        logger.debug(f"Scores calculated: Quality={code_quality_score}, Maintainability={maintainability_score}, Risk={risk_level}")
        return code_quality_score, maintainability_score, risk_level


# Example usage (for testing purposes)
if __name__ == "__main__":
    sample_code = """
import os

def my_complex_function(a, b):
    x = 100000 # Hardcoded value
    y = 0
    if a > 0:
        for i in range(b):
            if i % 2 == 0:
                y += i
            else:
                y -= 1
    else:
        while True:
            # This is a potential infinite loop if no break
            pass #nosec
    z = 100 # Unused variable
    return y * x

class BadClassName:
    def __init__(self, value):
        self.Val = value # Bad variable name
        self.a_very_long_string_for_testing_hardcoded_values = "This is a super long string that definitely should be a constant or configuration setting, not embedded directly in the code."

def another_function_with_no_issues(arg1, arg2):
    result = arg1 + arg2
    return result

"""

    reviewer = CodeReviewer()
    review_results = reviewer.review_code(sample_code)

    print("\n--- Code Review Results ---")
    print(f"Summary: {review_results["analysis_summary"]}")

    print("\n--- Issues ---")
    if review_results["issues"]:
        for issue in review_results["issues"]:
            print(f"[{issue["severity"]}] {issue["issue_type"]} at line {issue["line"]}: {issue["explanation"]}")
            if issue["suggestion"]:
                print(f"  Suggestion: {issue["suggestion"]}")
    else:
        print("No issues detected.")

    print("\n--- Complexity Metrics ---")
    for key, value in review_results["complexity_metrics"].items():
        print(f"{key}: {value}")

    print("\n--- ML Bug Prediction ---")
    ml_pred = review_results["ml_prediction"]
    print(f"Probability of being bug-prone: {ml_pred["bug_probability"]:.2%}")
    print("  Explanation:")
    for exp in ml_pred["explanation"]["feature_importance"]:
        print(f"    - {exp["human_explanation"]}")

    print("\n--- Scores ---")
    scores = review_results["scores"]
    print(f"Code Quality Score: {scores["code_quality_score"]}/100")
    print(f"Maintainability Score: {scores["maintainability_score"]}/100")
    print(f"Risk Level: {scores["risk_level"]}")
