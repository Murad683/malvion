"""
Audit logging service for Zorbox Sandbox.
Provides immutable audit trails for all system actions.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from orchestrator.config import settings

logger = logging.getLogger(__name__)


def _audit_log_dir() -> Path:
    return Path(settings.storage_root) / "audit_logs"


def log_action(
    action: str,
    user_id: Optional[str] = None,
    job_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> None:
    """
    Log an audit action.
    
    Args:
        action: Action name (e.g., "file_uploaded", "url_submitted", "report_downloaded", "weights_updated")
        user_id: User identifier (if available)
        job_id: Job identifier (if applicable)
        details: Additional details as a dict
        ip_address: IP address of the requester
    """
    try:
        log_dir = _audit_log_dir()
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create log entry
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": action,
            "user_id": user_id,
            "job_id": job_id,
            "ip_address": ip_address,
            "details": details or {},
        }
        
        # Write to daily log file
        today = datetime.utcnow().strftime("%Y-%m-%d")
        log_file = log_dir / f"audit_{today}.jsonl"
        
        # Append as JSONL (one JSON object per line)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            
    except Exception as e:
        logger.error(f"Failed to write audit log: {e}")


def query_audit_logs(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    action: Optional[str] = None,
    user_id: Optional[str] = None,
    job_id: Optional[str] = None,
    limit: int = 1000,
) -> List[Dict[str, Any]]:
    """
    Query audit logs with filters.
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        action: Filter by action name
        user_id: Filter by user ID
        job_id: Filter by job ID
        limit: Maximum number of entries to return
    
    Returns:
        List of audit log entries
    """
    results = []
    log_dir = _audit_log_dir()
    
    if not log_dir.exists():
        return results
    
    # Parse date range
    start_dt = None
    end_dt = None
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            # Include the entire end date
            from datetime import timedelta
            end_dt = end_dt + timedelta(days=1)
        except ValueError:
            pass
    
    # Iterate through log files
    log_files = sorted(log_dir.glob("audit_*.jsonl"), reverse=True)
    
    for log_file in log_files:
        # Check if file is in date range
        file_date_str = log_file.stem.replace("audit_", "")
        try:
            file_date = datetime.strptime(file_date_str, "%Y-%m-%d")
            if start_dt and file_date < start_dt:
                continue
            if end_dt and file_date >= end_dt:
                continue
        except ValueError:
            continue
        
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        entry = json.loads(line)
                        # Apply filters
                        if action and entry.get("action") != action:
                            continue
                        if user_id and entry.get("user_id") != user_id:
                            continue
                        if job_id and entry.get("job_id") != job_id:
                            continue
                        results.append(entry)
                        if len(results) >= limit:
                            return results
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.warning(f"Error reading audit log file {log_file}: {e}")
            continue
    
    return results

