from typing import List, Dict, Any
import shap
import numpy as np

FEATURE_NAMES = ["lines", "avg_complexity", "num_functions", "max_func_len", "num_issues", "loops", "conditionals"]

def explain_shap(model_mgr, X_list: List[List[float]]) -> Dict[str, Any]:
    """Return SHAP explanations for feature contributions for the first sample."""
    model = model_mgr.get_model()
    if model is None:
        return {"message": "model not available", "features": []}
    explainer = shap.TreeExplainer(model)
    shap_vals = explainer.shap_values(np.array(X_list))
    # shap_values for class 1
    sv = shap_vals[1][0].tolist() if isinstance(shap_vals, list) else shap_vals[0][0].tolist()
    feature_imp = sorted(
        [{"feature": n, "value": float(v), "abs": abs(float(v))} for n, v in zip(FEATURE_NAMES, sv)],
        key=lambda x: -x["abs"],
    )
    summary = [{"feature": f["feature"], "contribution": f["value"]} for f in feature_imp]
    return {"summary": summary}
