from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from typing import Any, List, Dict
from .analysis.static_analyzer import analyze_code as run_static
from .analysis.complexity import compute_complexity
from .analysis.security import run_bandit
from .ml.model import ModelManager
from .ml.explain import explain_shap
from .schemas import AnalyzeResult, AnalyzeRequest, ConvertRequest, ConvertResult
from .converter import CodeConverter
from loguru import logger
import re
import tempfile
import os
import json
import zipfile
import shutil

router = APIRouter()

model_mgr = ModelManager()  # loads or trains lightweight model

# Store corrected folder data temporarily for download
corrected_folders: Dict[str, Dict[str, Any]] = {}


def generate_corrected_code(code: str, issues: list, language: str = "python") -> str:
    """Generate corrected code by applying fixes for detected issues."""
    if not issues:
        return code
    
    lines = code.split('\n')
    # Sort issues by line in reverse to avoid shifting line numbers
    sorted_issues = sorted(issues, key=lambda x: x.get('line', 0), reverse=True)
    
    header = ""
    if language == "python":
        header = "# ============================================\n# CORRECTED CODE\n# Review FIXME and TODO comments for improvements\n# ============================================\n\n"
    elif language in ["javascript", "java", "go", "c", "cpp", "rust", "other"]:
        header = "/* ============================================\n * CORRECTED CODE\n * Review FIXME and TODO comments for improvements\n * ============================================ */\n\n"
    
    for issue in sorted_issues:
        try:
            line_num = issue.get('line', 0)
            if line_num <= 0 or line_num > len(lines):
                continue
            
            idx = line_num - 1
            message = issue.get('message', '').lower()
            issue_type = issue.get('type', '').lower()
            
            # Apply basic fixes
            if 'unused' in message or 'assigned to but never used' in message:
                lines[idx] = re.sub(r'^(\s*)(\w+)\s*=\s*(.+)$', r'\1# TODO: Unused - \2 = \3', lines[idx])
            elif 'bare except' in message:
                lines[idx] = lines[idx].replace('except:', 'except Exception:')
            elif 'undefined' in message or 'not defined' in message:
                lines[idx] = f"{lines[idx]}  # FIXME: Check definition"
            elif 'magic number' in message or 'hardcoded' in message:
                lines[idx] = re.sub(r'(\d+)', r'CONST_\1', lines[idx])
        except Exception as e:
            logger.warning(f"Could not fix issue at line {issue.get('line')}: {e}")
            continue
    
    corrected = '\n'.join(lines)
    return header + corrected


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
        
        # Generate corrected code
        corrected_code = generate_corrected_code(code, issues, language)
        
        res = AnalyzeResult(
            issues=issues,
            complexity=complexity,
            security=bandit_res,
            ml_prediction={"bug_probability": pred_prob, "explanation": shap_data},
            scores={"quality": quality_score, "maintainability": maintainability, "risk_level": risk},
            corrected_code=corrected_code,
        )
        return res
    except Exception as e:
        logger.exception("Analysis failed")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-folder")
async def analyze_folder(files: List[UploadFile] = File(default=[])):
    """Analyze multiple files from a folder upload"""
    logger.info(f"Received {len(files)} files for analysis")
    
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="No files provided")
    
    try:
        file_analyses = []
        quality_scores = []
        risk_levels = {"High": 0, "Medium": 0, "Low": 0}
        
        # Map file extensions to languages
        ext_to_lang = {
            ".py": "python",
            ".js": "javascript",
            ".java": "java",
            ".go": "go",
            ".c": "c",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".cxx": "cpp",
            ".rs": "rust",
            ".ts": "javascript",
        }
        
        # Supported extensions
        supported_exts = {".py", ".js", ".ts", ".java", ".go", ".c", ".cpp", ".cc", ".cxx", ".rs"}
        
        for file in files:
            if not file or not file.filename:
                continue
            
            try:
                # Check if file extension is supported
                _, ext = os.path.splitext(file.filename)
                if ext.lower() not in supported_exts:
                    logger.debug(f"Skipping unsupported file: {file.filename}")
                    continue
                
                content = await file.read()
                code = content.decode("utf-8", errors="ignore")
                
                if not code.strip():
                    continue
                
                # Determine language
                language = ext_to_lang.get(ext.lower(), "other")
                logger.info(f"Analyzing {file.filename} as {language}")
                
                # Analyze the file
                issues = run_static(code, language=language)
                if language == "python":
                    complexity = compute_complexity(code)
                    bandit_res = run_bandit(code)
                else:
                    complexity = {"avg_complexity": 0, "num_blocks": 0, "mi": 0}
                    bandit_res = {"issues": [], "note": f"Bandit only supports Python"}
                
                features = model_mgr.extract_features_from_code(code, complexity)
                pred_prob = model_mgr.predict_proba([features])[0]
                shap_data = explain_shap(model_mgr, [features])
                
                quality_score = max(0, int(100 - (complexity["avg_complexity"] * 2 + len(issues) * 5)))
                maintainability = max(0, int(min(100, complexity["mi"])))
                risk = "High" if pred_prob > 0.6 else ("Medium" if pred_prob > 0.3 else "Low")
                
                # Generate corrected code
                corrected_code = generate_corrected_code(code, issues, language)
                
                file_analyses.append({
                    "file_name": file.filename,
                    "language": language,
                    "analysis": {
                        "issues": issues,
                        "complexity": complexity,
                        "security": bandit_res,
                        "ml_prediction": {"bug_probability": pred_prob, "explanation": shap_data},
                        "scores": {"quality": quality_score, "maintainability": maintainability, "risk_level": risk},
                        "corrected_code": corrected_code,
                    }
                })
                
                quality_scores.append(quality_score)
                risk_levels[risk] += 1
                
                logger.info(f"Successfully analyzed file: {file.filename}")
            
            except Exception as e:
                logger.warning(f"Could not analyze file {file.filename if file else 'unknown'}: {e}")
                continue
        
        # Calculate overall metrics
        overall_quality = (sum(quality_scores) / len(quality_scores)) if quality_scores else 0
        overall_risk = "High" if risk_levels["High"] > 0 else ("Medium" if risk_levels["Medium"] > 0 else "Low")
        
        summary = f"Analyzed {len(file_analyses)} files. Overall quality: {overall_quality:.1f}/100. High risk: {risk_levels['High']}, Medium: {risk_levels['Medium']}, Low: {risk_levels['Low']}"
        
        logger.info(f"Folder analysis complete: {len(file_analyses)} files analyzed")
        
        # Store corrected folder for download
        import uuid
        folder_id = str(uuid.uuid4())
        corrected_folders[folder_id] = {
            "file_analyses": file_analyses,
            "created_at": str(__import__("datetime").datetime.now()),
            "summary": summary
        }
        
        return {
            "folder_id": folder_id,
            "total_files_analyzed": len(file_analyses),
            "file_analyses": file_analyses,
            "overall_quality_score": overall_quality,
            "overall_risk_level": overall_risk,
            "summary": summary,
            "download_available": True
        }
    
    except Exception as e:
        logger.exception("Folder analysis failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download-corrected-folder/{folder_id}")
async def download_corrected_folder(folder_id: str):
    """Download the corrected folder as a ZIP file"""
    if folder_id not in corrected_folders:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    try:
        folder_data = corrected_folders[folder_id]
        file_analyses = folder_data.get("file_analyses", [])
        
        # Create temp directory for the corrected folder
        temp_dir = tempfile.mkdtemp()
        corrected_dir = os.path.join(temp_dir, "corrected_code")
        os.makedirs(corrected_dir)
        
        # Create README with analysis summary
        readme_content = f"""# Corrected Code Summary

{folder_data.get('summary', 'Analysis complete')}

Generated: {folder_data.get('created_at')}

## Files Analyzed

"""
        
        # Write corrected files
        for file_analysis in file_analyses:
            file_name = file_analysis.get("file_name", "unknown")
            corrected_code = file_analysis.get("analysis", {}).get("corrected_code", "")
            
            # Create subdirectory structure
            file_path = os.path.join(corrected_dir, file_name)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Write corrected code
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(corrected_code)
            
            # Add to README
            scores = file_analysis.get("analysis", {}).get("scores", {})
            quality = scores.get("quality", 0)
            readme_content += f"\n### {file_name}\n"
            readme_content += f"- Quality Score: {quality}/100\n"
            readme_content += f"- Risk Level: {scores.get('risk_level', 'Unknown')}\n"
            readme_content += f"- Issues: {len(file_analysis.get('analysis', {}).get('issues', []))}\n"
        
        # Write README
        readme_path = os.path.join(corrected_dir, "README.md")
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(readme_content)
        
        # Create ZIP file
        zip_path = os.path.join(temp_dir, "corrected_code.zip")
        shutil.make_archive(
            os.path.splitext(zip_path)[0],
            "zip",
            corrected_dir
        )
        
        # Return file response
        response = FileResponse(
            zip_path,
            media_type="application/zip",
            filename="corrected_code.zip"
        )
        
        logger.info(f"Generated corrected folder download for {folder_id}")
        return response
    
    except Exception as e:
        logger.exception(f"Failed to generate download for folder {folder_id}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup corrected_folders entry after some time (optional)
        pass


@router.post("/convert-code", response_model=ConvertResult)
async def convert_code(req: ConvertRequest) -> ConvertResult:
    """Convert code from one language to another"""
    if not req.code.strip():
        raise HTTPException(status_code=400, detail="Code is empty")
    
    if not req.source_language or not req.target_language:
        raise HTTPException(status_code=400, detail="Source and target languages are required")
    
    try:
        logger.info(f"Converting code from {req.source_language} to {req.target_language}")
        
        # Use the code converter
        converted_code, notes = CodeConverter.convert(
            req.code,
            req.source_language,
            req.target_language
        )
        
        logger.info(f"Conversion successful: {req.source_language} -> {req.target_language}")
        
        return ConvertResult(
            converted_code=converted_code,
            source_language=req.source_language,
            target_language=req.target_language,
            notes=notes,
            success=True
        )
    
    except Exception as e:
        logger.exception("Conversion failed")
        raise HTTPException(status_code=500, detail=str(e))