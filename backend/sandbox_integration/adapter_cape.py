from __future__ import annotations

"""
CAPEv2 integration (MVP stub)
Similar surface to Cuckoo; disabled by default. Best-effort helpers to submit and fetch report.
"""

from typing import Optional, Dict, Any
import time

try:
    import requests
except Exception:  # pragma: no cover
    requests = None  # type: ignore

from orchestrator.config import settings


def is_enabled() -> bool:
    return bool(settings.enable_cape and settings.cape_base_url and requests)


def submit_sample(file_path: str) -> Optional[str]:
    if not is_enabled():
        return None
    url = f"{settings.cape_base_url}/tasks/create/file"
    with open(file_path, "rb") as f:
        files = {"file": (file_path.split("/")[-1], f)}
        try:
            r = requests.post(url, files=files, timeout=30)
            if r.ok:
                data = r.json()
                return str(data.get("task_id"))
        except Exception:
            return None
    return None


def get_report(task_id: str, wait_sec: int = 0) -> Optional[Dict[str, Any]]:
    if not is_enabled():
        return None
    url = f"{settings.cape_base_url}/tasks/report/{task_id}"
    if wait_sec:
        time.sleep(wait_sec)
    try:
        r = requests.get(url, timeout=30)
        if r.ok:
            return r.json()
    except Exception:
        return None
    return None

