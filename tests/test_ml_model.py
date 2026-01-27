from app.ml.model import ModelManager
from app.analysis.complexity import compute_complexity

def test_model_predict():
    mm = ModelManager()
    code = "def a():\n    for i in range(10):\n        pass\n"
    comp = compute_complexity(code)
    features = mm.extract_features_from_code(code, comp)
    probs = mm.predict_proba([features])
    assert isinstance(probs[0], float)
    assert 0.0 <= probs[0] <= 1.0
