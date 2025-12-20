import json, uuid, datetime
from pathlib import Path
from orchestrator.config import settings

STATUS_FILE = "status.json"
RAW_FILE = "raw.bin"

def _job_dir(job_id: str) -> Path:
    return Path(settings.storage_root) / settings.jobs_dir / job_id

def _status_path(job_id: str) -> Path:
    return _job_dir(job_id) / STATUS_FILE

def _now() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"

def create_job(filename: str, sha256: str, mime: str, size: int, archive_password: str | None = None) -> str:
    job_id = uuid.uuid4().hex
    d = _job_dir(job_id)
    d.mkdir(parents=True, exist_ok=True)
    state = {
        "job_id": job_id, "filename": filename, "sha256": sha256, "mime": mime, "size": size,
        "status": "queued", "created_at": _now(), "started_at": None, "finished_at": None,
        "dynamic_report_path": None, "rule_score": None, "final_score": None,
        "risk_level": None, "error_message": None,
        "archive_password": archive_password,
    }
    _status_path(job_id).write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    return job_id

def read_job(job_id: str) -> dict:
    status_file = _status_path(job_id)
    if not status_file.exists():
        raise FileNotFoundError(f"Job {job_id} not found at {status_file}")
    return json.loads(status_file.read_text(encoding="utf-8"))

def write_job(job_id: str, state: dict) -> None:
    _status_path(job_id).write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

def update_status(job_id: str, **fields):
    s = read_job(job_id); s.update(fields); write_job(job_id, s)

def raw_path(job_id: str) -> Path:
    return _job_dir(job_id) / RAW_FILE

def move_into_job(job_id: str, temp_path: Path):
    dest = raw_path(job_id)
    dest.write_bytes(temp_path.read_bytes())
    try: temp_path.unlink(missing_ok=True)
    except Exception: pass
    return str(dest)

def attach_artifact(job_id: str, name: str, content: str | bytes) -> str:
    p = _job_dir(job_id) / name
    if isinstance(content, str): p.write_text(content, encoding="utf-8")
    else: p.write_bytes(content)
    return str(p)
