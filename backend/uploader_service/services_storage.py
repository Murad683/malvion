from __future__ import annotations

from pathlib import Path
from typing import Tuple
import hashlib
import time
import io
import re

try:
    import magic  # python-magic-bin on Windows
except Exception:
    magic = None

from orchestrator.config import settings


def _safe_filename(name: str) -> str:
    """Windows/unix üçün təhlükəsiz fayl adı."""
    if not name:
        return "upload.bin"
    name = name.strip().replace("\\", "_").replace("/", "_")
    name = re.sub(r"[^\w\-. ()@#+=,]", "_", name)
    return name or "upload.bin"


def _sha256_stream(stream: io.BufferedReader) -> str:
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def _detect_mime(path: Path) -> str:
    if magic:
        try:
            return magic.Magic(mime=True).from_file(str(path))
        except Exception:
            pass
    return "application/octet-stream"


def save_to_temp(fileobj, filename: str) -> Tuple[Path, str, int, str, str]:
    """
    Yüklənmiş faylı storage_root/tmp-ə yazır və meta qaytarır.
    Return: (tmp_path, sha256, size, mime, safe_filename)
    """
    tmp_dir = Path(settings.storage_root) / settings.tmp_dir
    tmp_dir.mkdir(parents=True, exist_ok=True)

    safe_name = _safe_filename(filename)
    tmp_path = tmp_dir / f"tmp-{int(time.time()*1000)}-{safe_name}"

    # fileobj UploadFile.file kimi oxuna bilən obyekt olur
    # Həm yazırıq, həm də eyni vaxtda hash hesablayırıq
    sha = hashlib.sha256()
    size = 0

    with tmp_path.open("wb") as out:
        while True:
            chunk = fileobj.read(1024 * 64)
            if not chunk:
                break
            out.write(chunk)
            sha.update(chunk)
            size += len(chunk)

    mime = _detect_mime(tmp_path)
    return tmp_path, sha.hexdigest(), size, mime, safe_name