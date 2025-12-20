from __future__ import annotations

from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Form, Request
from fastapi.responses import ORJSONResponse, FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import json
import datetime
import os
import tempfile
import shutil
import requests
import hashlib
import zipfile
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

from sandbox_integration.adapter_native import run_native
from storage_service.job_store import (
    create_job, read_job, write_job, update_status, raw_path, attach_artifact, move_into_job
)
from uploader_service.services_storage import save_to_temp
from fetcher_service.services_url import (
    download_url,
    DomainNotAllowed,
    MaxSizeExceeded,
    HttpStatusError,
    DownloadError,
)
from orchestrator.config import settings

# >>> real risk engine
from risk_engine import compute_final_risk
from reporter_service.exporters import ensure_pdf, ensure_stix, ensure_gemini_summary_pdf
from gemini_service.summarizer import ensure_gemini_summary
from utils import detect_mime_from_path
from audit_service import log_action, query_audit_logs

# Import for admin authentication
from fastapi import Header, Depends, Query
from typing import Annotated

app = FastAPI(title="Zorbox Sandbox MVP", default_response_class=ORJSONResponse)

# Downstream sandbox base URL (default provided)
STRELKA_BASE_URL = os.getenv("STRELKA_BASE_URL", "http://localhost:8000")

# Mount static files for frontend (if built frontend exists)
_project_root = Path(__file__).resolve().parents[2]
FRONTEND_DIST_PATH = _project_root / "frontend" / "dist"
if not FRONTEND_DIST_PATH.exists():
    alt = _project_root / "fontend" / "dist"  # fallback for current repo folder name
    if alt.exists():
        FRONTEND_DIST_PATH = alt

if FRONTEND_DIST_PATH.exists():
    # Mount static assets directory (JS, CSS, images, etc.) from Vite build
    assets_dir = FRONTEND_DIST_PATH / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="static-assets")
    logger.info(f"✅ Frontend static files mounted from {FRONTEND_DIST_PATH}")
else:
    logger.warning(f"⚠️  Frontend dist directory not found at {FRONTEND_DIST_PATH}. Frontend will not be served.")

# ---------- CORS (frontend üçün lazım) ----------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost",
        "http://127.0.0.1",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# -------------------------------------------------

@app.on_event("startup")
def _startup():
    settings.ensure_dirs()
    log_action("system_startup", details={"storage_root": settings.storage_root})
    
    # Log Gemini configuration status
    try:
        from gemini_service.summarizer import GEMINI_AVAILABLE
        if GEMINI_AVAILABLE:
            if settings.gemini_api_key:
                logger.info(f"✅ Gemini AI configured: model={settings.gemini_api_key[:8]}..., enabled={settings.enable_gemini_summary}")
            else:
                logger.warning("⚠️  Gemini AI package installed but GEMINI_API_KEY not set. AI features will be disabled.")
        else:
            logger.warning("⚠️  google-generativeai package not installed. Install with: pip install google-generativeai")
    except Exception as e:
        logger.warning(f"⚠️  Could not check Gemini status: {e}")

def _get_client_ip(request: Optional[dict] = None) -> Optional[str]:
    """Extract client IP from request."""
    # This is a simplified version - in production, use Request object from FastAPI
    return None  # TODO: Implement proper IP extraction if needed

def _verify_admin_token(authorization: Annotated[Optional[str], Header()] = None):
    """Verify admin token from Authorization header. Raises HTTPException if invalid."""
    if not settings.admin_token:
        raise HTTPException(503, "Admin authentication not configured")
    if not authorization:
        raise HTTPException(401, "Authorization header required")
    # Simple Bearer token check
    token = None
    if authorization.startswith("Bearer "):
        token = authorization[7:]
    else:
        token = authorization
    
    if token != settings.admin_token:
        raise HTTPException(401, "Invalid admin token")
    return True

_ALLOWED_EXTS = {
    ".exe", ".dll", ".ps1", ".js", ".vbs", ".bat", ".cmd", ".scr",
    ".zip", ".rar", ".7z", ".iso", ".img",
    ".pdf", ".doc", ".docm", ".docx", ".xls", ".xlsm", ".xlsx", 
    ".ppt", ".pptm", ".pptx", ".rtf", ".txt"
}
def _is_allowed_filename(name: str) -> bool:
    return Path(name).suffix.lower() in _ALLOWED_EXTS

def _attach_json_artifact(job_id: str, name: str, data: dict) -> None:
    attach_artifact(job_id, name, json.dumps(data, ensure_ascii=False, indent=2))


def orchestrate(job_id: str):
    update_status(job_id, status="running", started_at=datetime.datetime.utcnow().isoformat() + "Z")
    try:
        sample_path = raw_path(job_id)

        # If this job originated from a URL, download it before sandboxing
        state = read_job(job_id)
        source_url = state.get("source_url") if isinstance(state, dict) else None
        if source_url:
            # --- Allowlist/Blocklist (optional files) ---
            def _read_list_file(path_str: Optional[str]) -> Optional[List[str]]:
                if not path_str:
                    return None
                p = Path(path_str)
                if not p.exists():
                    return None
                try:
                    lines = [
                        ln.strip()
                        for ln in p.read_text(encoding="utf-8").splitlines()
                        if ln.strip() and not ln.strip().startswith("#")
                    ]
                    return lines or None
                except Exception:
                    return None

            allowlist = None
            blocklist = None
            
            if getattr(settings, "allow_all_domains", False):
                blocklist = _read_list_file(getattr(settings, "blocklist_file", None))
                logger.info(f"allow_all_domains is enabled, bypassing allowlist check for {source_url}")
            else:
                allowlist = _read_list_file(getattr(settings, "allowlist_file", None))
                blocklist = _read_list_file(getattr(settings, "blocklist_file", None))

            try:
                meta = download_url(
                    source_url,
                    str(sample_path),
                    timeout_sec=None,
                    retries=None,
                    max_size_bytes=None,
                    allowlist=allowlist,
                    blocklist=blocklist,
                )
                headers = meta.get("headers", {}) if isinstance(meta, dict) else {}
                _attach_json_artifact(job_id, "download_headers.json", headers)
                _attach_json_artifact(
                    job_id,
                    "download_meta.json",
                    {k: v for k, v in meta.items() if k != "headers"} if isinstance(meta, dict) else {"error": "no_meta"},
                )
                # After successful download: compute sha256/mime/size and update job
                try:
                    sha_h = hashlib.sha256()
                    size = 0
                    with open(sample_path, "rb") as f:
                        for chunk in iter(lambda: f.read(1024 * 1024), b""):
                            sha_h.update(chunk)
                            size += len(chunk)
                    sha256 = sha_h.hexdigest()
                except Exception:
                    sha256, size = "", 0
                mime = detect_mime_from_path(sample_path)

                # MIME vs extension mismatch flag (conservative mapping)
                filename = (state or {}).get("filename") or ""
                ext = Path(filename).suffix.lower()
                MIME_HINTS = {
                    ".zip": "application/zip",
                    ".rar": "application/x-rar",
                    ".7z": "application/x-7z-compressed",
                    ".pdf": "application/pdf",
                    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml",
                    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml",
                    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml",
                }
                mismatch = False
                if ext in MIME_HINTS:
                    expected = MIME_HINTS[ext]
                    mismatch = not (mime or "").startswith(expected)

                update_status(job_id, sha256=sha256, size=size, mime=mime, mime_mismatch=mismatch)

                # Encrypted ZIP handling: detect and note password status; attach listing
                try:
                    is_zip = zipfile.is_zipfile(sample_path)
                except Exception:
                    is_zip = False
                if is_zip:
                    enc_count = 0
                    members = []
                    try:
                        with zipfile.ZipFile(sample_path, "r") as zf:
                            for zi in zf.infolist():
                                enc = bool(zi.flag_bits & 0x1)
                                if enc:
                                    enc_count += 1
                                members.append({
                                    "filename": zi.filename,
                                    "file_size": zi.file_size,
                                    "encrypted": enc,
                                })
                            # If password provided, try opening first encrypted file to validate
                            pwd = (state or {}).get("archive_password")
                            pwd_ok = None
                            if enc_count > 0:
                                if pwd:
                                    try:
                                        for zi in zf.infolist():
                                            if zi.flag_bits & 0x1:
                                                with zf.open(zi, pwd=pwd.encode("utf-8")) as _test:
                                                    _ = _test.read(1)
                                                pwd_ok = True
                                                break
                                    except Exception:
                                        pwd_ok = False
                                update_status(
                                    job_id,
                                    archive_encrypted=True,
                                    password_provided=bool(pwd),
                                    archive_password_ok=pwd_ok,
                                    password_required=(pwd is None),
                                )
                            _attach_json_artifact(job_id, "zip_listing.json", {"members": members, "encrypted_files": enc_count})
                    except Exception:
                        pass
            except (DomainNotAllowed, MaxSizeExceeded, DownloadError, TimeoutError, HttpStatusError) as e:
                _attach_json_artifact(job_id, "download_error.json", {"error": str(e), "type": e.__class__.__name__})
                update_status(
                    job_id,
                    status="failed",
                    error_message=str(e),
                    finished_at=datetime.datetime.utcnow().isoformat() + "Z",
                )
                return
        else:
            _attach_json_artifact(job_id, "download_meta.json", {"source": "upload"})

        # 1) Run sandbox analyses (native + optional open-source sandboxes)
        sandbox_results = {}
        dyn_report_path_str = None
        dyn_report_path = None
        
        # Native Engine (always enabled by default) - Real sandbox analysis
        if settings.enable_native_engine:
            try:
                logger.info(f"Running Native Engine sandbox analysis for job {job_id}")
                # Real sandbox execution with 60 second timeout for behavioral analysis
                dyn_report_path_str = run_native(job_id, str(sample_path), timeout_sec=60)
                dyn_report_path = Path(dyn_report_path_str) if dyn_report_path_str else None
                sandbox_results["native"] = {"status": "completed", "path": dyn_report_path_str}
                logger.info(f"Native Engine sandbox analysis completed for job {job_id}")
            except Exception as e:
                logger.warning(f"Native Engine failed for job {job_id}: {e}")
                sandbox_results["native"] = {"status": "failed", "error": str(e)}
        
        # Cuckoo Sandbox (if enabled)
        if settings.enable_cuckoo:
            try:
                from sandbox_integration.adapter_cuckoo import submit_sample, get_report, is_enabled
                if is_enabled():
                    logger.info(f"Submitting file to Cuckoo Sandbox for job {job_id}")
                    task_id = submit_sample(str(sample_path))
                    if task_id:
                        logger.info(f"Cuckoo task ID: {task_id}, waiting for analysis...")
                        # Wait a bit for analysis to start
                        import time
                        time.sleep(5)
                        report = get_report(task_id, wait_sec=30)
                        if report:
                            sandbox_results["cuckoo"] = {"status": "completed", "task_id": task_id, "report": report}
                            _attach_json_artifact(job_id, "cuckoo_report.json", report)
                            logger.info(f"Cuckoo analysis completed for job {job_id}")
                        else:
                            sandbox_results["cuckoo"] = {"status": "pending", "task_id": task_id, "note": "Report not ready yet"}
                    else:
                        sandbox_results["cuckoo"] = {"status": "failed", "error": "Failed to submit sample"}
                else:
                    logger.warning("Cuckoo is enabled but not properly configured")
                    sandbox_results["cuckoo"] = {"status": "disabled", "error": "Not configured"}
            except Exception as e:
                logger.warning(f"Cuckoo Sandbox failed for job {job_id}: {e}")
                sandbox_results["cuckoo"] = {"status": "failed", "error": str(e)}
        
        # CAPEv2 Sandbox (if enabled)
        if settings.enable_cape:
            try:
                from sandbox_integration.adapter_cape import submit_sample, get_report, is_enabled
                if is_enabled():
                    logger.info(f"Submitting file to CAPEv2 for job {job_id}")
                    task_id = submit_sample(str(sample_path))
                    if task_id:
                        logger.info(f"CAPEv2 task ID: {task_id}, waiting for analysis...")
                        import time
                        time.sleep(5)
                        report = get_report(task_id, wait_sec=30)
                        if report:
                            sandbox_results["cape"] = {"status": "completed", "task_id": task_id, "report": report}
                            _attach_json_artifact(job_id, "cape_report.json", report)
                            logger.info(f"CAPEv2 analysis completed for job {job_id}")
                        else:
                            sandbox_results["cape"] = {"status": "pending", "task_id": task_id, "note": "Report not ready yet"}
                    else:
                        sandbox_results["cape"] = {"status": "failed", "error": "Failed to submit sample"}
                else:
                    logger.warning("CAPEv2 is enabled but not properly configured")
                    sandbox_results["cape"] = {"status": "disabled", "error": "Not configured"}
            except Exception as e:
                logger.warning(f"CAPEv2 failed for job {job_id}: {e}")
                sandbox_results["cape"] = {"status": "failed", "error": str(e)}
        
        # Strelka (if enabled) - primarily for static analysis/YARA
        if settings.enable_strelka:
            try:
                from sandbox_integration.adapter_strelka import scan_file, is_enabled
                if is_enabled():
                    logger.info(f"Scanning file with Strelka for job {job_id}")
                    strelka_result = scan_file(str(sample_path))
                    if strelka_result:
                        sandbox_results["strelka"] = {"status": "completed", "result": strelka_result}
                        _attach_json_artifact(job_id, "strelka_result.json", strelka_result)
                        logger.info(f"Strelka scan completed for job {job_id}")
                    else:
                        sandbox_results["strelka"] = {"status": "failed", "error": "No result returned"}
                else:
                    logger.warning("Strelka is enabled but not properly configured")
                    sandbox_results["strelka"] = {"status": "disabled", "error": "Not configured"}
            except Exception as e:
                logger.warning(f"Strelka failed for job {job_id}: {e}")
                sandbox_results["strelka"] = {"status": "failed", "error": str(e)}
        
        # Store sandbox results summary
        if sandbox_results:
            _attach_json_artifact(job_id, "sandbox_results.json", sandbox_results)
            logger.info(f"Sandbox results summary for job {job_id}: {list(sandbox_results.keys())}")
        
        update_status(job_id, dynamic_report_path=dyn_report_path_str)

        # 2) Statik + Dinamik risk hesablaması + AI agregasiya
        archive_password = (state or {}).get("archive_password")
        
        # Log before analysis for debugging
        logger.info(f"Starting analysis for job {job_id}, file: {sample_path}, size: {sample_path.stat().st_size if sample_path.exists() else 0}")
        
        risk = compute_final_risk(sample_path, dyn_report_path, password=archive_password)
        final_score = risk["final_score"]
        level = risk["risk_level"]
        
        # Log after analysis
        logger.info(f"Analysis complete for job {job_id}: rule_score={risk.get('rule_score', 0)}, ai_score={risk.get('ai_score', 0)}, final_score={final_score}, level={level}")
        logger.info(f"Static analysis details: yara_matches={risk.get('static', {}).get('yara_matches', [])}, zip_info={risk.get('static', {}).get('zip_info', {})}")
        
        # 3) Threat Intelligence Enrichment (after static analysis) - SKIPPED for speed
        # Skip TI enrichment for demo to speed up analysis
        ti_enrichment = {}
        # Only run if really needed - uncomment for full analysis
        # try:
        #     from threat_intelligence import enrich_indicators
        #     ti_enrichment = enrich_indicators(
        #         risk.get("static", {}),
        #         risk.get("dynamic", {}),
        #         (state or {}).get("sha256", ""),
        #         sample_path
        #     )
        #     _attach_json_artifact(job_id, "ti_enrichment.json", ti_enrichment)
        # except Exception as e:
        #     logger.warning(f"TI enrichment failed: {e}")
        #     ti_enrichment = {}

        update_status(
            job_id,
            rule_score=risk.get("rule_score", risk["static"]["static_score"]),
            ai_score=risk.get("ai_score", 0),
            final_score=final_score,
            risk_level=level,
        )

        meta = read_job(job_id)
        minimal = {
            "job_id": meta["job_id"],
            "filename": meta["filename"],
            "sha256": meta["sha256"],
            "mime": meta["mime"],
            "final_score": final_score,
            "risk_level": level,
            "rule_score": risk.get("rule_score", risk["static"]["static_score"]),
            "ai_score": risk.get("ai_score", 0),
        }

        # Ensure analysis.json includes all scores and AI analysis
        full_analysis = risk.copy()
        full_analysis.update({
            "job_id": meta["job_id"],
            "filename": meta["filename"],
            "sha256": meta["sha256"],
            "mime": meta["mime"],
            "size": meta.get("size", 0),
            "rule_score": risk.get("rule_score", risk["static"]["static_score"]),
            "ai_score": risk.get("ai_score", 0),
            "final_score": final_score,
            "risk_level": level,
            "reasons": risk.get("reasons", []),
        })

        # Artefaktlar: qısa və detallı
        attach_artifact(job_id, "result.json", json.dumps(minimal, ensure_ascii=False, indent=2))
        # Save initial analysis.json (will be updated with Gemini results later)
        attach_artifact(job_id, "analysis.json", json.dumps(full_analysis, ensure_ascii=False, indent=2))

        # Send file to Gemini AI for direct file analysis (after sandbox analysis) - SKIPPED for speed
        gemini_file_analysis = None
        # Skip file upload to Gemini for demo speed (AI scoring still works from metadata)
        if False and settings.enable_gemini_summary and settings.gemini_api_key:
            try:
                from gemini_service.summarizer import analyze_file_with_gemini
                logger.info(f"Sending file {sample_path} to Gemini for analysis")
                
                # Analyze the actual file with Gemini
                file_analysis = analyze_file_with_gemini(
                    sample_path,
                    meta.get("filename", "unknown"),
                    risk  # Pass analysis context
                )
                
                if not file_analysis.get("error"):
                    gemini_file_analysis = file_analysis
                    _attach_json_artifact(job_id, "gemini_file_analysis.json", file_analysis)
                    
                    # Update full_analysis with Gemini file analysis results
                    full_analysis["gemini_file_analysis"] = file_analysis
                    
                    logger.info(f"Gemini file analysis completed for {job_id}")
                else:
                    logger.warning(f"Gemini file analysis failed for {job_id}: {file_analysis.get('error')}")
                    full_analysis["gemini_file_analysis_error"] = file_analysis.get("error")
            except Exception as gemini_ex:
                # Don't fail the job if Gemini fails
                logger.warning(f"Gemini file analysis failed for {job_id}: {gemini_ex}")
                full_analysis["gemini_file_analysis_error"] = str(gemini_ex)

        # Generate Gemini AI summary from combined results - SKIPPED for speed
        gemini_summary = None
        # Skip Gemini summary for demo speed (can be enabled later)
        if False and settings.enable_gemini_summary and settings.gemini_api_key:
            try:
                # Generate summary
                summary = ensure_gemini_summary(job_id)
                if not summary.get("error"):
                    gemini_summary = summary
                    _attach_json_artifact(job_id, "gemini_summary.json", summary)
                    
                    # Update full_analysis with Gemini summary
                    full_analysis["gemini_summary"] = summary
                else:
                    logger.warning(f"Gemini summary generation failed for {job_id}: {summary.get('error')}")
                    full_analysis["gemini_summary_error"] = summary.get("error")
            except Exception as gemini_ex:
                # Don't fail the job if Gemini fails
                logger.warning(f"Gemini summary generation failed for {job_id}: {gemini_ex}")
                full_analysis["gemini_summary_error"] = str(gemini_ex)
        
        # Update analysis.json with final data including Gemini results
        attach_artifact(job_id, "analysis.json", json.dumps(full_analysis, ensure_ascii=False, indent=2))

        update_status(job_id, status="success", finished_at=datetime.datetime.utcnow().isoformat() + "Z")

    except Exception as ex:
        update_status(
            job_id,
            status="failed",
            error_message=str(ex),
            finished_at=datetime.datetime.utcnow().isoformat() + "Z",
        )

@app.post("/api/upload")
async def upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    password: str | None = Form(None),
):
    if not _is_allowed_filename(file.filename or ""):
        raise HTTPException(
            400,
            f"File type not allowed. Allowed extensions: {', '.join(sorted(_ALLOWED_EXTS))}",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    temp, sha, size, mime, filename = save_to_temp(file.file, file.filename)

    if size <= 0:
        temp.unlink(missing_ok=True)
        raise HTTPException(400, "Invalid file size")
    if size > max_bytes:
        temp.unlink(missing_ok=True)
        raise HTTPException(
            400,
            f"File is larger than {settings.max_upload_mb}MB. Please upload a smaller file.",
        )

    job_id = create_job(filename, sha, mime, size, archive_password=password)
    move_into_job(job_id, temp)
    
    # Audit log
    log_action("file_uploaded", job_id=job_id, details={
        "filename": filename,
        "size": size,
        "mime": mime,
        "sha256": sha,
    })

    background_tasks.add_task(orchestrate, job_id)
    return {"job_id": job_id, "status": "queued"}

@app.post("/api/analyze-url")
async def analyze_url(background_tasks: BackgroundTasks, payload: dict):
    url = (payload or {}).get("url")
    password = (payload or {}).get("password")
    if not url:
        raise HTTPException(400, "url required")
    # Create placeholder job; actual download will occur inside orchestrate()
    job_id = create_job("download.bin", "", "", 0, archive_password=password)
    update_status(job_id, source_url=url)
    
    # Audit log
    log_action("url_submitted", job_id=job_id, details={
        "url": url,
        "has_password": bool(password),
    })
    
    background_tasks.add_task(orchestrate, job_id)
    return {"job_id": job_id, "status": "queued"}

@app.post("/api/analyze")
async def analyze_alias(file: UploadFile = File(...)):
    return await analyze(file)

@app.get("/health")
def health_root():
    return {"status": "ok"}

@app.get("/api/health")
def health_api():
    """Health check endpoint with Gemini status."""
    import google.generativeai as genai
    from gemini_service.summarizer import GEMINI_AVAILABLE
    
    health = {
        "status": "ok",
        "gemini": {
            "package_installed": GEMINI_AVAILABLE,
            "api_key_configured": bool(settings.gemini_api_key),
            "model": settings.gemini_model,
            "summary_enabled": settings.enable_gemini_summary,
            "status": "unknown"
        }
    }
    
    # Test Gemini API if configured
    if GEMINI_AVAILABLE and settings.gemini_api_key:
        try:
            genai.configure(api_key=settings.gemini_api_key)
            # Try to list available models
            available_models = []
            try:
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        model_id = m.name.replace('models/', '')
                        available_models.append(model_id)
                health["gemini"]["available_models"] = available_models
                health["gemini"]["status"] = "configured"
                health["gemini"]["api_key_prefix"] = settings.gemini_api_key[:8] + "..." if len(settings.gemini_api_key) > 8 else "***"
            except Exception as list_error:
                # If listing fails, still mark as configured (might be quota/network issue)
                health["gemini"]["status"] = "configured_but_list_failed"
                health["gemini"]["list_error"] = str(list_error)[:100]
                health["gemini"]["api_key_prefix"] = settings.gemini_api_key[:8] + "..." if len(settings.gemini_api_key) > 8 else "***"
        except Exception as e:
            health["gemini"]["status"] = "error"
            health["gemini"]["error"] = str(e)[:100]  # Truncate long errors
    elif not GEMINI_AVAILABLE:
        health["gemini"]["status"] = "package_not_installed"
        health["gemini"]["message"] = "Install google-generativeai package"
    elif not settings.gemini_api_key:
        health["gemini"]["status"] = "not_configured"
        health["gemini"]["message"] = "Set GEMINI_API_KEY environment variable"
    
    return health
@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    # 1) persist upload to temp
    try:
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name
    finally:
        try:
            file.file.close()
        except Exception:
            pass

    # 2) forward to sandbox (aynura)
    try:
        with open(tmp_path, "rb") as f:
            files = {
                "file": (
                    getattr(file, "filename", "upload.bin") or "upload.bin",
                    f,
                    getattr(file, "content_type", None) or "application/octet-stream",
                )
            }
            r = requests.post(f"{STRELKA_BASE_URL}/api/upload", files=files, timeout=60)
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Forwarding failed: {e}")
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass

    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail=r.text)

    return JSONResponse(r.json())

@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    try:
        st = read_job(job_id)
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")
    return {
        "job_id": st["job_id"],
        "filename": st["filename"],
        "mime": st["mime"],
        "size": st["size"],
        "status": st["status"],
        "final_score": st["final_score"],
        "risk_level": st["risk_level"],
        "error_message": st["error_message"],
        "created_at": st.get("created_at"),
        "started_at": st.get("started_at"),
        "finished_at": st.get("finished_at"),
    }

@app.get("/api/jobs")
def list_jobs(status: Optional[str] = None, limit: int = 200):
    """
    Return recent jobs for the UI. Results are sorted by modification time (newest first).
    """
    root = _jobs_root()
    items = []
    if root.exists():
        for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not d.is_dir():
                continue
            try:
                st = json.loads((d / "status.json").read_text(encoding="utf-8"))
            except Exception:
                continue
            if status and st.get("status") != status:
                continue
            items.append({
                "job_id": st.get("job_id") or d.name,
                "filename": st.get("filename"),
                "mime": st.get("mime"),
                "size": st.get("size"),
                "status": st.get("status"),
                "final_score": st.get("final_score"),
                "risk_level": st.get("risk_level"),
                "error_message": st.get("error_message"),
                "created_at": st.get("created_at"),
                "started_at": st.get("started_at"),
                "finished_at": st.get("finished_at"),
                "sha256": st.get("sha256"),
            })
            if len(items) >= max(1, limit):
                break
    return {"items": items}

@app.get("/api/results/{job_id}.json")
def job_result(job_id: str):
    # First check if job exists
    try:
        st = read_job(job_id)
        if st.get("status") != "success":
            return {
                "job_id": job_id,
                "status": st.get("status"),
                "message": f"Job is {st.get('status')}. Results are only available when status is 'success'.",
                "error_message": st.get("error_message")
            }
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")
    
    p = Path(settings.storage_root) / settings.jobs_dir / job_id / "result.json"
    if not p.exists():
        raise HTTPException(404, f"Results not ready for job {job_id}. Analysis may still be running.")
    return json.loads(p.read_text(encoding="utf-8"))

# Alias: unified analysis fetch endpoint for frontend UI - returns FULL analysis with AI scores
@app.get("/api/analysis")
def analysis_query(job_id: str = Query(..., description="Job ID to get analysis results for")):
    """
    Get full analysis results including AI analysis and final scores.
    Returns the complete analysis.json with all scores, not just minimal result.
    
    Query parameter: job_id (required)
    """
    try:
        st = read_job(job_id)
        if st.get("status") != "success":
            return {
                "job_id": job_id,
                "status": st.get("status"),
                "message": f"Job is {st.get('status')}. Results are only available when status is 'success'.",
                "error_message": st.get("error_message")
            }
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")

    # Return full analysis.json (includes AI scores, rule scores, final score, detailed analysis)
    analysis_path = Path(settings.storage_root) / settings.jobs_dir / job_id / "analysis.json"
    if analysis_path.exists():
        analysis_data = json.loads(analysis_path.read_text(encoding="utf-8"))
        # Also include job metadata for convenience
        analysis_data["job_metadata"] = {
            "job_id": st.get("job_id"),
            "filename": st.get("filename"),
            "sha256": st.get("sha256"),
            "mime": st.get("mime"),
            "size": st.get("size"),
            "status": st.get("status"),
            "created_at": st.get("created_at"),
            "finished_at": st.get("finished_at"),
        }
        return analysis_data
    
    # Fallback to result.json if analysis.json doesn't exist yet
    result_path = Path(settings.storage_root) / settings.jobs_dir / job_id / "result.json"
    if result_path.exists():
        return json.loads(result_path.read_text(encoding="utf-8"))
    
    raise HTTPException(404, f"Results not ready for job {job_id}. Analysis may still be running.")

@app.get("/api/results/{job_id}.pdf")
def job_result_pdf(job_id: str):
    if not settings.enable_pdf_export:
        raise HTTPException(501, "PDF export disabled")
    path = ensure_pdf(job_id)
    if not path.exists():
        raise HTTPException(404, "Not ready")
    # If fallback wrote a .txt, return it as octet-stream
    media_type = "application/pdf" if path.suffix.lower() == ".pdf" else "application/octet-stream"
    return FileResponse(str(path), media_type=media_type, filename=path.name)

@app.get("/api/results/{job_id}.stix")
def job_result_stix(job_id: str):
    if not settings.enable_stix_export:
        raise HTTPException(501, "STIX export disabled")
    path = ensure_stix(job_id)
    if not path.exists():
        raise HTTPException(404, "Not ready")
    return FileResponse(str(path), media_type="application/json", filename=path.name)

@app.get("/api/results/{job_id}/gemini-file-analysis")
def job_gemini_file_analysis(job_id: str):
    """
    Get Gemini AI direct file analysis results.
    This is the analysis of the actual file content (not just metadata).
    """
    if not settings.enable_gemini_summary:
        raise HTTPException(501, "Gemini analysis disabled")
    
    try:
        st = read_job(job_id)
        if st.get("status") != "success":
            return {
                "job_id": job_id,
                "status": st.get("status"),
                "message": f"File analysis not available for job with status '{st.get('status')}'. Wait for analysis to complete.",
                "error_message": st.get("error_message")
            }
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")
    
    # Check if file analysis exists
    job_dir = Path(settings.storage_root) / settings.jobs_dir / job_id
    file_analysis_path = job_dir / "gemini_file_analysis.json"
    
    if not file_analysis_path.exists():
        raise HTTPException(404, f"Gemini file analysis not available for job {job_id}. Analysis may still be running or Gemini API key not configured.")
    
    try:
        return json.loads(file_analysis_path.read_text(encoding="utf-8"))
    except Exception as e:
        raise HTTPException(500, f"Failed to read file analysis: {str(e)}")

@app.get("/api/results/{job_id}/gemini-summary")
def job_gemini_summary(job_id: str):
    """
    Get AI-powered analysis summary in JSON format.
    Generates summary on-demand if not cached.
    """
    if not settings.enable_gemini_summary:
        raise HTTPException(501, "Gemini summary disabled")
    
    # First check if job exists and is completed
    try:
        st = read_job(job_id)
        if st.get("status") != "success":
            return {
                "job_id": job_id,
                "status": st.get("status"),
                "message": f"Cannot generate summary for job with status '{st.get('status')}'. Wait for analysis to complete.",
                "error_message": st.get("error_message")
            }
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")
    
    try:
        summary = ensure_gemini_summary(job_id)
        return summary
    except Exception as e:
        raise HTTPException(500, f"Failed to generate summary: {str(e)}")

@app.get("/api/results/{job_id}/gemini-summary.json")
def job_gemini_summary_json(job_id: str):
    """
    Download AI-powered analysis summary as JSON file.
    """
    if not settings.enable_gemini_summary:
        raise HTTPException(501, "Gemini summary disabled")
    try:
        summary = ensure_gemini_summary(job_id)
        job_dir = Path(settings.storage_root) / settings.jobs_dir / job_id
        summary_path = job_dir / "gemini_summary.json"
        
        if not summary_path.exists():
            # Write the summary if it doesn't exist
            summary_path.write_text(
                json.dumps(summary, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
        
        return FileResponse(
            str(summary_path),
            media_type="application/json",
            filename=f"gemini_summary_{job_id}.json"
        )
    except Exception as e:
        raise HTTPException(500, f"Failed to generate summary: {str(e)}")

@app.get("/api/results/{job_id}/gemini-summary.pdf")
def job_gemini_summary_pdf(job_id: str):
    """
    Download AI-powered analysis summary as PDF file.
    """
    if not settings.enable_gemini_summary:
        raise HTTPException(501, "Gemini summary disabled")
    if not settings.enable_pdf_export:
        raise HTTPException(501, "PDF export disabled")
    
    try:
        path = ensure_gemini_summary_pdf(job_id)
        if not path.exists():
            raise HTTPException(404, "Summary not available")
        
        # If fallback returned JSON, return it as JSON
        if path.suffix.lower() == ".json":
            return FileResponse(
                str(path),
                media_type="application/json",
                filename=f"gemini_summary_{job_id}.json"
            )
        
        return FileResponse(
            str(path),
            media_type="application/pdf",
            filename=f"gemini_summary_{job_id}.pdf"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to generate PDF summary: {str(e)}")

@app.get("/api/results/{job_id}")
def job_results_redirect(job_id: str):
    """
    Generic results endpoint - provides job status and available result formats.
    Must be defined AFTER all specific routes (e.g., .json, .pdf, /gemini-summary) for proper routing.
    """
    try:
        st = read_job(job_id)
        # Best-effort: generate exports on first query so frontend can show download buttons
        if st.get("status") == "success":
            if settings.enable_pdf_export:
                try:
                    ensure_pdf(job_id)
                except Exception as e:
                    logger.warning(f"ensure_pdf failed for {job_id}: {e}")
            if settings.enable_stix_export:
                try:
                    ensure_stix(job_id)
                except Exception as e:
                    logger.warning(f"ensure_stix failed for {job_id}: {e}")
            if settings.enable_gemini_summary and settings.gemini_api_key:
                try:
                    ensure_gemini_summary(job_id)
                except Exception as e:
                    logger.warning(f"ensure_gemini_summary failed for {job_id}: {e}")

        # Return available result formats
        available = {
            "job_id": job_id,
            "status": st.get("status"),
            "available_formats": []
        }
        
        job_dir = Path(settings.storage_root) / settings.jobs_dir / job_id
        if (job_dir / "result.json").exists():
            available["available_formats"].append("json")
        if (job_dir / "report.pdf").exists() or (job_dir / "report.txt").exists():
            available["available_formats"].append("pdf")
        if (job_dir / "result.stix.json").exists():
            available["available_formats"].append("stix")
        if (job_dir / "gemini_summary.json").exists():
            available["available_formats"].append("gemini-summary")
        
        available["endpoints"] = {
            "status": f"/api/jobs/{job_id}",
            "json": f"/api/results/{job_id}.json" if "json" in available["available_formats"] else None,
            "pdf": f"/api/results/{job_id}.pdf" if "pdf" in available["available_formats"] else None,
            "stix": f"/api/results/{job_id}.stix" if "stix" in available["available_formats"] else None,
            "gemini_summary": f"/api/results/{job_id}/gemini-summary" if "gemini-summary" in available["available_formats"] else None,
        }
        
        return available
    except FileNotFoundError:
        raise HTTPException(404, f"Job {job_id} not found. Make sure the job exists and has completed analysis.")
    except Exception as e:
        raise HTTPException(500, f"Error reading job: {str(e)}")

# ---- Feedback API and Dashboard ----

def _jobs_root() -> Path:
    return Path(settings.storage_root) / settings.jobs_dir


def _md5_file(p: Path) -> str:
    try:
        import hashlib as _hl
        md5 = _hl.md5()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024*1024), b''):
                md5.update(chunk)
        return md5.hexdigest()
    except Exception:
        return ''


@app.get('/api/jobs/{job_id}/feedback')
def get_feedback(job_id: str):
    try:
        st = read_job(job_id)
    except Exception:
        raise HTTPException(404, 'Not found')
    items = st.get('feedback') or []
    if not isinstance(items, list):
        items = []
    return {'items': items}


@app.post('/api/jobs/{job_id}/feedback')
def add_feedback(job_id: str, payload: dict):
    msg = (payload or {}).get('message')
    role = (payload or {}).get('role') or 'user'
    is_false_positive = (payload or {}).get('false_positive', False)
    request_reanalysis = (payload or {}).get('request_reanalysis', False)
    
    if not msg or not isinstance(msg, str) or not msg.strip():
        raise HTTPException(400, 'message required')
    try:
        st = read_job(job_id)
    except Exception:
        raise HTTPException(404, 'Not found')
    items = st.get('feedback') or []
    if not isinstance(items, list):
        items = []
    items.append({
        'message': msg.strip(),
        'role': role,
        'false_positive': is_false_positive,
        'request_reanalysis': request_reanalysis,
        'created_at': datetime.datetime.utcnow().isoformat() + 'Z',
    })
    st['feedback'] = items
    
    # Mark as false positive if requested
    if is_false_positive:
        st['flagged_false_positive'] = True
    
    write_job(job_id, st)
    
    # Audit log
    log_action("feedback_submitted", job_id=job_id, details={
        "false_positive": is_false_positive,
        "request_reanalysis": request_reanalysis,
        "message_length": len(msg),
    })
    
    # TODO: Trigger re-analysis if request_reanalysis is True
    
    return {'ok': True, 'count': len(items)}


@app.get('/api/feedbacks')
def list_feedbacks() -> dict:
    root = _jobs_root()
    out = []
    if root.exists():
        for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not d.is_dir():
                continue
            try:
                st = json.loads((d / 'status.json').read_text(encoding='utf-8'))
            except Exception:
                continue
            fbs = st.get('feedback') or []
            if not isinstance(fbs, list) or not fbs:
                continue
            job_id = st.get('job_id') or d.name
            rp = raw_path(job_id)
            out.append({
                'job_id': job_id,
                'filename': st.get('filename'),
                'sha256': st.get('sha256'),
                'md5': _md5_file(rp) if rp.exists() else '',
                'mime': st.get('mime'),
                'size': st.get('size'),
                'final_score': st.get('final_score'),
                'risk_level': st.get('risk_level'),
                'feedback': fbs,
            })
    return {'items': out}


# ========== ADMIN API ENDPOINTS ==========

@app.get("/api/admin/weights")
def get_weights(_: bool = Depends(_verify_admin_token)):
    """Get current risk aggregation weights."""
    weights = settings.load_weights()
    log_action("weights_queried", details=weights)
    return weights

@app.put("/api/admin/weights")
def update_weights(payload: dict, _: bool = Depends(_verify_admin_token)):
    """Update risk aggregation weights."""
    
    rule_score = payload.get("rule_score")
    ai_score = payload.get("ai_score")
    
    if rule_score is None or ai_score is None:
        raise HTTPException(400, "Both rule_score and ai_score are required")
    
    if not (0 <= rule_score <= 1) or not (0 <= ai_score <= 1):
        raise HTTPException(400, "Weights must be between 0 and 1")
    
    # Normalize weights (should sum to 1.0)
    total = rule_score + ai_score
    if total == 0:
        raise HTTPException(400, "Weights cannot both be zero")
    
    weights = {
        "rule_score": round(rule_score / total, 3),
        "ai_score": round(ai_score / total, 3),
    }
    
    settings.save_weights(weights)
    
    log_action("weights_updated", details={
        "old_weights": settings.load_weights(),
        "new_weights": weights,
    })
    
    return {"message": "Weights updated successfully", "weights": weights}

@app.get("/api/admin/audit")
def get_audit_logs(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    action: Optional[str] = None,
    user_id: Optional[str] = None,
    job_id: Optional[str] = None,
    limit: int = 1000,
    _: bool = Depends(_verify_admin_token),
):
    """Get audit logs with optional filters."""
    
    logs = query_audit_logs(
        start_date=start_date,
        end_date=end_date,
        action=action,
        user_id=user_id,
        job_id=job_id,
        limit=limit,
    )
    
    log_action("audit_logs_queried", details={
        "filters": {
            "start_date": start_date,
            "end_date": end_date,
            "action": action,
            "user_id": user_id,
            "job_id": job_id,
        },
        "results_count": len(logs),
    })
    
    return {"count": len(logs), "logs": logs}

@app.get("/admin/audit-viewer", response_class=HTMLResponse)
def audit_viewer_html():
    """Simple HTML viewer for audit logs (admin interface)."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Zorbox Audit Log Viewer</title>
        <style>
            body { font-family: ui-sans-serif, system-ui; padding: 20px; background: #0a0a0f; color: #fff; }
            .container { max-width: 1400px; margin: 0 auto; }
            h1 { font-size: 24px; margin-bottom: 20px; }
            .filters { background: #111118; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
            .filters input, .filters select { padding: 8px; margin: 5px; background: #1a1a25; color: #fff; border: 1px solid #333; }
            .filters button { padding: 10px 20px; background: #00d4ff; color: #000; border: none; cursor: pointer; }
            table { width: 100%; border-collapse: collapse; background: #111118; }
            th, td { border: 1px solid #333; padding: 10px; text-align: left; }
            th { background: #151520; }
            code { font-family: monospace; background: #1a1a25; padding: 2px 6px; border-radius: 3px; }
            .log-entry { font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔍 Zorbox Audit Log Viewer</h1>
            <div class="filters">
                <input type="date" id="startDate" placeholder="Start Date">
                <input type="date" id="endDate" placeholder="End Date">
                <input type="text" id="action" placeholder="Action filter">
                <input type="text" id="jobId" placeholder="Job ID filter">
                <button onclick="loadLogs()">Load Logs</button>
                <button onclick="loadLogs(true)">Load All</button>
            </div>
            <div id="status"></div>
            <table id="logTable">
                <thead>
                    <tr>
                        <th>Timestamp</th>
                        <th>Action</th>
                        <th>Job ID</th>
                        <th>User ID</th>
                        <th>Details</th>
                    </tr>
                </thead>
                <tbody id="logBody"></tbody>
            </table>
        </div>
        <script>
            async function loadLogs(showAll = false) {
                const status = document.getElementById('status');
                status.textContent = 'Loading...';
                
                const params = new URLSearchParams();
                if (!showAll) {
                    if (document.getElementById('startDate').value) {
                        params.append('start_date', document.getElementById('startDate').value);
                    }
                    if (document.getElementById('endDate').value) {
                        params.append('end_date', document.getElementById('endDate').value);
                    }
                    if (document.getElementById('action').value) {
                        params.append('action', document.getElementById('action').value);
                    }
                    if (document.getElementById('jobId').value) {
                        params.append('job_id', document.getElementById('jobId').value);
                    }
                }
                
                const token = prompt('Enter admin token:');
                if (!token) {
                    status.textContent = 'Token required';
                    return;
                }
                
                try {
                    const url = '/api/admin/audit' + (params.toString() ? '?' + params.toString() : '');
                    const response = await fetch(url, {
                        headers: { 'Authorization': 'Bearer ' + token }
                    });
                    
                    if (!response.ok) {
                        throw new Error('Failed to load logs: ' + response.statusText);
                    }
                    
                    const data = await response.json();
                    const tbody = document.getElementById('logBody');
                    tbody.innerHTML = '';
                    
                    data.logs.forEach(log => {
                        const row = tbody.insertRow();
                        row.innerHTML = `
                            <td>${log.timestamp}</td>
                            <td><code>${log.action}</code></td>
                            <td><code>${log.job_id || '-'}</code></td>
                            <td>${log.user_id || '-'}</td>
                            <td class="log-entry"><pre>${JSON.stringify(log.details, null, 2)}</pre></td>
                        `;
                    });
                    
                    status.textContent = `Loaded ${data.count} log entries`;
                } catch (error) {
                    status.textContent = 'Error: ' + error.message;
                }
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.get('/dashboard', response_class=HTMLResponse)
def dashboard() -> str:
    data = list_feedbacks().get('items', [])
    import html as _html
    def esc(x):
        return _html.escape(str(x)) if x is not None else ''
    rows = []
    for it in data:
        rows.append(
            f"<tr>"
            f"<td><code>{esc(it.get('job_id'))}</code></td>"
            f"<td>{esc(it.get('filename'))}</td>"
            f"<td><code>{esc(it.get('md5'))}</code></td>"
            f"<td><code>{esc(it.get('sha256'))}</code></td>"
            f"<td>{esc(it.get('mime'))}</td>"
            f"<td>{esc(it.get('size'))}</td>"
            f"<td>{esc(it.get('final_score'))}</td>"
            f"<td>{esc(it.get('risk_level'))}</td>"
            f"<td>{len(it.get('feedback') or [])}</td>"
            f"</tr>"
        )
    html = f'''
    <style>
      body{{font-family:ui-sans-serif,system-ui,Segoe UI,Arial; padding:20px; background:#0a0a0f; color:#fff}}
      a{{color:#00d4ff}}
      .wrap{{max-width:1200px;margin:0 auto}}
      h1{{font-size:24px;margin:0 0 12px 0}}
      .hint{{opacity:.7;margin-bottom:12px}}
      table{{border-collapse:collapse;width:100%;background:#111118;border:1px solid rgba(255,255,255,.1)}}
      th,td{{border-bottom:1px solid rgba(255,255,255,.08);padding:8px 10px;text-align:left;font-size:14px}}
      th{{background:#151520}}
      code{{font-family:ui-monospace, SFMono-Regular, Menlo, Consolas, monospace}}
    </style>
    <div class="wrap">
      <h1>Zorbox Feedback Dashboard</h1>
      <div class="hint">Aggregated feedback. API: <a href="/api/feedbacks">/api/feedbacks</a></div>
      <table>
        <thead>
          <tr>
            <th>Job ID</th><th>Filename</th><th>MD5</th><th>SHA256</th><th>MIME</th><th>Size</th><th>Score</th><th>Risk</th><th>Feedbacks</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows) or '<tr><td colspan=9>No feedback yet</td></tr>'}
        </tbody>
      </table>
    </div>
    ''' 
    return html

# Serve root-level static files (favicon, etc.) from frontend dist
@app.get("/{filename:path}")
async def serve_static_or_frontend(filename: str, request: Request):
    """
    Serve static files from frontend dist or index.html for SPA routing.
    First checks if the path is a static file in dist, otherwise serves index.html.
    """
    # Skip API routes and other backend endpoints - let them 404 naturally
    if any(filename.startswith(prefix) for prefix in ["api", "docs", "redoc", "openapi.json", "admin", "dashboard", "health", "assets"]):
        raise HTTPException(status_code=404, detail="Not found")
    
    # Check if this is a static file request (has extension)
    if "." in filename and not filename.endswith(".html"):
        static_file_path = FRONTEND_DIST_PATH / filename
        if static_file_path.exists() and static_file_path.is_file():
            return FileResponse(str(static_file_path))
    
    # For all other routes (including root "/"), serve index.html for SPA routing
    index_path = FRONTEND_DIST_PATH / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    else:
        raise HTTPException(status_code=404, detail="Frontend not available")
