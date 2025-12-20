"""Robust URL downloader for ZORBOX fetcher-service.

Env-driven defaults (if function args are None):
- FETCHER_TIMEOUT_SECONDS (default: 30)
- FETCHER_RETRIES (default: 3)
- FETCHER_MAX_SIZE_BYTES (default: 10485760 = 10MB)

Usage keeps requests synchronous and streams to disk with size limits
and backoff retries (1s, 2s, 4s) on network/5xx errors.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


class DownloadError(Exception):
    pass


class DomainNotAllowed(DownloadError):
    pass


class MaxSizeExceeded(DownloadError):
    pass


class HttpStatusError(DownloadError):
    def __init__(self, status_code: int, message: str = ""):
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code


def _get_env_int(name: str, default: int) -> int:
    try:
        v = os.getenv(name)
        return int(v) if v is not None else default
    except Exception:
        return default


def _parse_host(url: str) -> str:
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        raise ValueError("Only http/https URLs are supported")
    if not p.hostname:
        raise ValueError("Invalid URL (missing host)")
    return p.hostname.lower()


def _domain_matches(rule: str, host: str) -> bool:
    rule = (rule or "").strip().lower()
    host = (host or "").strip().lower()
    if not rule or not host:
        return False
    if rule.startswith("*."):
        suf = rule[2:]
        return host == suf or host.endswith("." + suf)
    # exact or suffix match boundary
    return host == rule or host.endswith("." + rule)


def _is_domain_allowed(host: str, allowlist: Optional[List[str]], blocklist: Optional[List[str]]) -> bool:
    if blocklist:
        for r in blocklist:
            if _domain_matches(r, host):
                return False
    if allowlist:
        return any(_domain_matches(r, host) for r in allowlist)
    return True  # no allowlist provided → allow by default


def download_url(
    url: str,
    dest_path: str,
    *,
    timeout_sec: int | None = None,
    retries: int | None = None,
    max_size_bytes: int | None = None,
    allowlist: Optional[List[str]] = None,
    blocklist: Optional[List[str]] = None,
) -> Dict[str, object]:
    """
    Download a URL to a file path with strict size and retry controls.

    Args:
        url: Source URL (http/https).
        dest_path: Absolute or relative destination file path.
        timeout_sec: Per connect/read timeout seconds; defaults from env.
        retries: Number of retry attempts on network/5xx; defaults from env.
        max_size_bytes: Hard cap; defaults from env (10MB).
        allowlist: Optional domain allowlist (supports exact, suffix, and "*.domain").
        blocklist: Optional domain blocklist (same matching rules).

    Returns:
        {"path": str, "status_code": int, "headers": dict, "downloaded_bytes": int}

    Raises:
        ValueError: Invalid URL or domain not allowed.
        DomainNotAllowed: Host blocked or not in allowlist.
        MaxSizeExceeded: Content-Length or streamed bytes exceed max.
        HttpStatusError: Non-success HTTP response (4xx/5xx).
        TimeoutError: Request timed out.
        DownloadError: Other network/IO errors after retries.
    """

    host = _parse_host(url)
    if not _is_domain_allowed(host, allowlist, blocklist):
        raise DomainNotAllowed(f"Domain not allowed: {host}")

    timeout = timeout_sec if timeout_sec is not None else _get_env_int("FETCHER_TIMEOUT_SECONDS", 30)
    retry_times = retries if retries is not None else _get_env_int("FETCHER_RETRIES", 3)
    max_bytes = max_size_bytes if max_size_bytes is not None else _get_env_int("FETCHER_MAX_SIZE_BYTES", 10 * 1024 * 1024)

    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    # attempts = 1 + retry_times (e.g., retries=3 → up to 4 total tries)
    max_attempts = max(1, retry_times + 1)
    last_exc: Optional[Exception] = None

    for attempt in range(1, max_attempts + 1):
        try:
            logger.info("Downloading %s (attempt %d/%d)", url, attempt, max_attempts)
            with requests.get(url, stream=True, timeout=(timeout, timeout), allow_redirects=True) as resp:
                status = resp.status_code

                # Non-retryable 4xx
                if 400 <= status < 500:
                    # 408 is technically a timeout response; treat as non-retryable by spec
                    raise HttpStatusError(status, message=resp.reason or "Client error")

                # Retry on 5xx
                if 500 <= status < 600:
                    raise HttpStatusError(status, message=resp.reason or "Server error")

                # Success path
                cl = resp.headers.get("Content-Length")
                if cl:
                    try:
                        cl_int = int(cl)
                        if cl_int > max_bytes:
                            raise MaxSizeExceeded(f"Content-Length {cl_int} exceeds limit {max_bytes}")
                    except ValueError:
                        pass

                written = 0
                try:
                    with dest.open("wb") as out:
                        for chunk in resp.iter_content(chunk_size=64 * 1024):
                            if not chunk:
                                continue
                            out.write(chunk)
                            written += len(chunk)
                            if written > max_bytes:
                                raise MaxSizeExceeded(f"Downloaded bytes {written} exceeds limit {max_bytes}")
                except Exception:
                    # Clean up partial files on any stream/write error
                    try:
                        if dest.exists():
                            dest.unlink()
                    except Exception:
                        pass
                    raise

                logger.info("Downloaded %s → %s (%d bytes)", url, dest, written)
                return {
                    "path": str(dest),
                    "status_code": status,
                    "headers": dict(resp.headers),
                    "downloaded_bytes": int(written),
                }

        except requests.Timeout as ex:
            last_exc = ex
            logger.warning("Timeout fetching %s (attempt %d/%d)", url, attempt, max_attempts)
            if attempt >= max_attempts:
                raise TimeoutError(f"Timeout after {attempt} attempts") from ex
        except HttpStatusError as ex:
            # Retry only on 5xx; for 4xx fail immediately
            last_exc = ex
            if 500 <= getattr(ex, "status_code", 0) < 600 and attempt < max_attempts:
                backoff = min(2 ** (attempt - 1), 4)
                time.sleep(backoff)
                continue
            raise
        except requests.RequestException as ex:
            # Network errors → retry
            last_exc = ex
            logger.warning("Network error fetching %s (attempt %d/%d): %s", url, attempt, max_attempts, ex)
            if attempt < max_attempts:
                backoff = min(2 ** (attempt - 1), 4)
                time.sleep(backoff)
                continue
            raise DownloadError(f"Network error after {attempt} attempts: {ex}") from ex

    # Should not reach here; raise last seen exception
    if last_exc:
        raise last_exc
    raise DownloadError("Unknown download failure")
