from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Any
from loguru import logger
from codelens_ai.core.code_reviewer import CodeReviewer

# Initialize FastAPI app
app = FastAPI(
    title="AI-Driven Smart Code Reviewer",
    description="Automatically analyzes Python code, detects issues, predicts bugs, and suggests fixes.",
    version="0.1.0",
)

# Initialize CodeReviewer (runs ML model training/loading)
code_reviewer = CodeReviewer()

class CodeInput(BaseModel):
    code: str

class IssueOutput(BaseModel):
    issue_type: str
    severity: str
    line: int
    explanation: str
    suggestion: str

class MLPredictionOutput(BaseModel):
    bug_probability: float
    explanation: Dict[str, Any]

class ScoresOutput(BaseModel):
    code_quality_score: int
    maintainability_score: int
    risk_level: str

class AnalysisResult(BaseModel):
    issues: List[IssueOutput]
    complexity_metrics: Dict[str, Any]
    security_issues: List[IssueOutput]
    ml_prediction: MLPredictionOutput
    scores: ScoresOutput
    analysis_summary: str

@app.on_event("startup")
async def startup_event():
    logger.info("FastAPI application started.")
    # Ensure ML model is loaded/trained at startup
    _ = code_reviewer.bug_predictor.model # Accessing it triggers load/train

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("FastAPI application shutdown.")

@app.get("/health", response_class=Response, status_code=status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint.
    """
    logger.info("Health check requested.")
    return Response(status_code=status.HTTP_200_OK, content="OK")

@app.get("/metrics", response_class=Response, status_code=status.HTTP_200_OK)
async def get_metrics():
    """
    Placeholder for metrics endpoint. In a real application, this would expose Prometheus metrics.
    """
    logger.info("Metrics endpoint requested.")
    return Response(status_code=status.HTTP_200_OK, content="# HELP app_status Current application status\n# TYPE app_status gauge\napp_status{status=\"healthy\"} 1\n")

@app.post("/analyze-code", response_model=AnalysisResult)
async def analyze_code(code_input: CodeInput):
    """
    Analyzes the provided Python code for bugs, inefficiencies, security risks, and bad practices.
    """
    logger.info("Code analysis request received.")
    if not code_input.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")
    
    try:
        results = code_reviewer.review_code(code_input.code)
        logger.info("Code analysis completed successfully.")
        return results
    except Exception as e:
        logger.error(f"Error during code analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error during analysis: {e}")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """
    Serves the frontend HTML page.
    """
    logger.info("Serving index.html frontend.")
    with open("codelens_ai/frontend/index.html", "r") as f:
        return HTMLResponse(content=f.read())
