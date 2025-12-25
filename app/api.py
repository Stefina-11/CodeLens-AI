from fastapi import APIRouter, HTTPException
from typing import Any
from .analysis.static_analyzer import analyze_code as run_static
from .analysis.complexity import compute_complexity
from .analysis.security import run_bandit
from .ml.model import ModelManager
from .ml.explain import explain_shap
from .schemas import AnalyzeResult, AnalyzeRequest
from loguru import logger

router = APIRouter()

model_mgr = ModelManager()  # loads or trains lightweight model


@router.get("/health")
async def health() -> Any:
    """Health endpoint"""
    return {"status": "ok"}


@router.get("/metrics")
async def metrics() -> Any:
    """Simple metrics for demo"""
    return {"model_trained": model_mgr.is_trained}


@router.post("/analyze-code", response_model=AnalyzeResult)
async def analyze_code(req: AnalyzeRequest) -> AnalyzeResult:
    """Analyze python code provided in request"""
    code = req.code
    language = (req.language or "python").lower()
    if not code.strip():
        raise HTTPException(status_code=400, detail="Code is empty")
    try:
        issues = run_static(code, language=language)
        if language == "python":
            complexity = compute_complexity(code)
            bandit_res = run_bandit(code)
        else:
            complexity = {"avg_complexity": 0, "num_blocks": 0, "mi": 0}
            bandit_res = {"issues": [], "note": f"Bandit only supports Python; received language '{language}'"}
        features = model_mgr.extract_features_from_code(code, complexity)
        pred_prob = model_mgr.predict_proba([features])[0]
        shap_data = explain_shap(model_mgr, [features])
        # Scores: naive normalization
        quality_score = max(0, int(100 - (complexity["avg_complexity"] * 2 + len(issues) * 5)))
        maintainability = max(0, int(min(100, complexity["mi"])))
        risk = "High" if pred_prob > 0.6 else ("Medium" if pred_prob > 0.3 else "Low")
        res = AnalyzeResult(
            issues=issues,
            complexity=complexity,
            security=bandit_res,
            ml_prediction={"bug_probability": pred_prob, "explanation": shap_data},
            scores={"quality": quality_score, "maintainability": maintainability, "risk_level": risk},
        )
        return res
    except Exception as e:
        logger.exception("Analysis failed")
        raise HTTPException(status_code=500, detail=str(e))
