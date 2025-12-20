from __future__ import annotations
import re
from pathlib import Path

# MIME üçün yalnız python-magic istifadə edəcəyik (Windows uyğundur)
try:
    import magic  # from python-magic-bin
except Exception:
    magic = None

SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")

def sanitize_filename(name: str) -> str:
    """
    Unicode-u təhlükəsiz ASCII-ya çevirən sadə sanitizasiya.
    Orijinal adı status.json-da saxlayırıq, diskdə isə təhlükəsiz ad istifadə edirik.
    """
    # boşluqları tireyə çevir
    name = name.replace(" ", "-")
    # qalan hər şeyi _ ilə əvəzlə
    safe = SAFE_NAME_RE.sub("_", name)
    # ən pis halda fallback
    return safe or "upload.bin"

def detect_mime_from_path(path: Path) -> str:
    """
    Yalnız python-magic istifadə et. Tapılmazsa, application/octet-stream dön.
    Windows-da 'file' utili yoxdur – ona görə heç vaxt subprocess çağırmırıq.
    """
    if magic:
        try:
            m = magic.Magic(mime=True)
            return m.from_file(str(path))
        except Exception:
            pass
    return "application/octet-stream"