import pytest
from codelens_ai.ml.bug_predictor import BugPredictor
import os

# Clean up model files before and after tests
@pytest.fixture(autouse=True)
def cleanup_model_files():
    model_path = "bug_predictor_model.joblib"
    explainer_path = "shap_explainer.joblib"
    if os.path.exists(model_path):
        os.remove(model_path)
    if os.path.exists(explainer_path):
        os.remove(explainer_path)
    yield
    if os.path.exists(model_path):
        os.remove(model_path)
    if os.path.exists(explainer_path):
        os.remove(explainer_path)

def test_bug_predictor_initialization_and_training():
    predictor = BugPredictor()
    assert predictor.model is not None
    assert predictor.explainer is not None
    assert os.path.exists("bug_predictor_model.joblib")
    assert os.path.exists("shap_explainer.joblib")
    assert len(predictor.feature_names) > 0

def test_predict_bug_probability():
    predictor = BugPredictor()
    # Use features that are likely to result in a low probability
    low_risk_features = {
        "lines_of_code": 10,
        "cyclomatic_complexity": 1,
        "function_length": 5,
        "num_loops": 0,
        "num_conditionals": 0,
    }
    prob_low = predictor.predict_bug_probability(low_risk_features)
    assert 0 <= prob_low <= 1
    # Use features that are likely to result in a high probability
    high_risk_features = {
        "lines_of_code": 150,
        "cyclomatic_complexity": 40,
        "function_length": 100,
        "num_loops": 8,
        "num_conditionals": 15,
    }
    prob_high = predictor.predict_bug_probability(high_risk_features)
    assert 0 <= prob_high <= 1
    assert prob_high > prob_low # High risk features should yield higher probability

def test_explain_prediction():
    predictor = BugPredictor()
    example_features = {
        "lines_of_code": 70,
        "cyclomatic_complexity": 15,
        "function_length": 60,
        "num_loops": 3,
        "num_conditionals": 7,
    }
    explanation = predictor.explain_prediction(example_features)
    assert "feature_importance" in explanation
    assert isinstance(explanation["feature_importance"], list)
    assert len(explanation["feature_importance"]) == len(predictor.feature_names)
    
    for exp in explanation["feature_importance"]:
        assert "feature" in exp
        assert "value" in exp
        assert "shap_value" in exp
        assert "impact_direction" in exp
        assert "human_explanation" in exp
