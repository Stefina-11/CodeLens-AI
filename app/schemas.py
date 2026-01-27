from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class Issue(BaseModel):
    type: str
    severity: str
    line: int
    message: str
    suggestion: str
    fixed_code: Optional[str] = None


class AnalyzeRequest(BaseModel):
    code: str
    language: str = "python"


class AnalyzeResult(BaseModel):
    issues: List[Issue]
    complexity: Dict[str, Any]
    security: Dict[str, Any]
    ml_prediction: Dict[str, Any]
    scores: Dict[str, Any]
    corrected_code: Optional[str] = None


class ConvertRequest(BaseModel):
    code: str
    source_language: str
    target_language: str


class ConvertResult(BaseModel):
    converted_code: str
    source_language: str
    target_language: str
    notes: str
    success: bool

