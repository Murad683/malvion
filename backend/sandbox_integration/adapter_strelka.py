from __future__ import annotations

"""
Strelka integration (simple HTTP uploader)
"""

from typing import Optional, Dict, Any

try:
    import requests
except Exception:  # pragma: no cover
    requests = None  # type: ignore

from orchestrator.config import settings


def is_enabled() -> bool:
    return bool(settings.enable_strelka and settings.strelka_gateway_url and requests)


def scan_file(file_path: str) -> Optional[Dict[str, Any]]:
    if not is_enabled():
        return None

    url = f"{settings.strelka_gateway_url.rstrip('/')}/scan/upload"
    headers = {}
    if settings.strelka_api_key:
        headers["Authorization"] = f"Bearer {settings.strelka_api_key}"

    try:
        with open(file_path, "rb") as f:
            files = {"file": (file_path.split("/")[-1], f, "application/octet-stream")}
            r = requests.post(url, files=files, headers=headers, timeout=60)
            if r.ok:
                return r.json()
    except Exception:
        return None
    return None

