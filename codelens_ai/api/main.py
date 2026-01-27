from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from loguru import logger
from pathlib import Path
from codelens_ai.core.code_reviewer import CodeReviewer
from codelens_ai.core.code_fixer import CodeFixer

# Initialize FastAPI app
app = FastAPI(
    title="AI-Driven Smart Code Reviewer",
    description="Automatically analyzes Python code, detects issues, predicts bugs, and suggests fixes.",
    version="0.1.0",
)

# Initialize CodeReviewer and CodeFixer
code_reviewer = CodeReviewer()
code_fixer = CodeFixer()

class CodeInput(BaseModel):
    code: str
    language: Optional[str] = "python"

class FolderInput(BaseModel):
    folder_path: str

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
    corrected_code: str

class FileAnalysis(BaseModel):
    file_path: str
    file_name: str
    language: str
    analysis: AnalysisResult

class FolderAnalysisResult(BaseModel):
    folder_path: str
    total_files_analyzed: int
    file_analyses: List[FileAnalysis]
    overall_quality_score: float
    overall_risk_level: str
    summary: str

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
    Analyzes the provided code for bugs, inefficiencies, security risks, and bad practices.
    Returns analysis results along with corrected code.
    """
    logger.info("Code analysis request received.")
    if not code_input.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")
    
    try:
        results = code_reviewer.review_code(code_input.code)
        
        # Generate corrected code
        corrected_code = code_fixer.generate_corrected_code_with_comments(
            code_input.code,
            results.get("issues", []),
            language=code_input.language
        )
        
        results["corrected_code"] = corrected_code
        logger.info("Code analysis completed successfully.")
        return results
    except Exception as e:
        logger.error(f"Error during code analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error during analysis: {e}")

@app.post("/analyze-folder", response_model=FolderAnalysisResult)
async def analyze_folder(folder_input: FolderInput):
    """
    Analyzes all code files in a folder recursively.
    Supports Python, JavaScript, TypeScript, Java, C++, and C# files.
    """
    logger.info(f"Folder analysis request received for: {folder_input.folder_path}")
    
    folder_path = Path(folder_input.folder_path)
    
    if not folder_path.exists():
        raise HTTPException(status_code=400, detail=f"Folder does not exist: {folder_input.folder_path}")
    
    if not folder_path.is_dir():
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {folder_input.folder_path}")
    
    try:
        # Supported file extensions
        supported_extensions = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".java": "java",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".cxx": "cpp",
            ".cs": "csharp",
        }
        
        file_analyses: List[FileAnalysis] = []
        quality_scores = []
        risk_levels = {"High": 0, "Medium": 0, "Low": 0}
        
        # Find all supported code files
        code_files = []
        for ext, lang in supported_extensions.items():
            code_files.extend(folder_path.rglob(f"*{ext}"))
        
        if not code_files:
            return FolderAnalysisResult(
                folder_path=str(folder_path),
                total_files_analyzed=0,
                file_analyses=[],
                overall_quality_score=0,
                overall_risk_level="Unknown",
                summary="No supported code files found in the specified folder."
            )
        
        # Analyze each file
        for file_path in sorted(code_files)[:50]:  # Limit to 50 files for performance
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    code_content = f.read()
                
                if not code_content.strip():
                    continue
                
                # Determine language
                ext = file_path.suffix.lower()
                language = supported_extensions.get(ext, "python")
                
                # Run analysis
                analysis_results = code_reviewer.review_code(code_content)
                
                # Generate corrected code
                corrected_code = code_fixer.generate_corrected_code_with_comments(
                    code_content,
                    analysis_results.get("issues", []),
                    language=language
                )
                
                analysis_results["corrected_code"] = corrected_code
                
                file_analyses.append(
                    FileAnalysis(
                        file_path=str(file_path),
                        file_name=file_path.name,
                        language=language,
                        analysis=analysis_results
                    )
                )
                
                # Collect metrics
                quality_scores.append(analysis_results["scores"]["code_quality_score"])
                risk_levels[analysis_results["scores"]["risk_level"]] += 1
                
                logger.info(f"Analyzed file: {file_path.name}")
            
            except Exception as e:
                logger.warning(f"Could not analyze file {file_path}: {e}")
                continue
        
        # Calculate overall metrics
        overall_quality_score = (sum(quality_scores) / len(quality_scores)) if quality_scores else 0
        overall_risk_level = "High" if risk_levels["High"] > 0 else ("Medium" if risk_levels["Medium"] > 0 else "Low")
        
        summary = f"Analyzed {len(file_analyses)} files. Overall quality score: {overall_quality_score:.1f}/100. " \
                 f"High risk: {risk_levels['High']}, Medium risk: {risk_levels['Medium']}, Low risk: {risk_levels['Low']}"
        
        logger.info(f"Folder analysis completed. {len(file_analyses)} files analyzed.")
        
        return FolderAnalysisResult(
            folder_path=str(folder_path),
            total_files_analyzed=len(file_analyses),
            file_analyses=file_analyses,
            overall_quality_score=overall_quality_score,
            overall_risk_level=overall_risk_level,
            summary=summary
        )
    
    except Exception as e:
        logger.error(f"Error during folder analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error during folder analysis: {e}")

@app.post("/generate-corrected-code")
async def generate_corrected_code(code_input: CodeInput):
    """
    Generates corrected code based on automatic analysis.
    Returns the corrected code with explanatory comments.
    """
    logger.info("Corrected code generation request received.")
    if not code_input.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")
    
    try:
        # Perform analysis
        analysis_results = code_reviewer.review_code(code_input.code)
        
        # Generate corrected code with comments
        corrected_code = code_fixer.generate_corrected_code_with_comments(
            code_input.code,
            analysis_results.get("issues", []),
            language=code_input.language
        )
        
        logger.info("Corrected code generated successfully.")
        return {
            "original_code": code_input.code,
            "corrected_code": corrected_code,
            "language": code_input.language,
            "issues_fixed": len(analysis_results.get("issues", []))
        }
    except Exception as e:
        logger.error(f"Error during corrected code generation: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/supported-languages")
async def get_supported_languages():
    """
    Returns list of supported programming languages for analysis and correction.
    """
    logger.info("Supported languages request received.")
    return {
        "supported_languages": code_fixer.get_supported_languages(),
        "supported_file_extensions": {
            "python": [".py"],
            "javascript": [".js"],
            "typescript": [".ts"],
            "java": [".java"],
            "cpp": [".cpp", ".cc", ".cxx"],
            "csharp": [".cs"]
        }
    }

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """
    Serves the frontend HTML page.
    """
    logger.info("Serving index.html frontend.")
    with open("codelens_ai/frontend/index.html", "r") as f:
        return HTMLResponse(content=f.read())
