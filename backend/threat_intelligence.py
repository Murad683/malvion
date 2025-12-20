"""
Threat Intelligence Enrichment Service.
Enriches analysis results with threat intelligence from various sources.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


def enrich_with_yara_db(sha256: str, file_path: Path, yara_matches: List[str]) -> Dict[str, Any]:
    """
    Enrich with YARA database information.
    This is a placeholder - in production, this would query a YARA rules database.
    """
    result = {
        "yara_rules_matched": yara_matches,
        "rule_count": len(yara_matches),
        "confidence_scores": {},
    }
    
    # Assign confidence scores based on rule names (example logic)
    for rule in yara_matches:
        if "malware" in rule.lower() or "trojan" in rule.lower():
            result["confidence_scores"][rule] = 0.9
        elif "suspicious" in rule.lower() or "packer" in rule.lower():
            result["confidence_scores"][rule] = 0.7
        else:
            result["confidence_scores"][rule] = 0.5
    
    return result


def enrich_with_virustotal(sha256: str, api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Enrich with VirusTotal API (if API key is provided).
    """
    result = {
        "vt_available": False,
        "positives": 0,
        "total": 0,
        "scan_date": None,
        "permalink": None,
        "detections": {},
    }
    
    if not api_key:
        return result
    
    try:
        import requests
        
        url = f"https://www.virustotal.com/vtapi/v2/file/report"
        params = {
            "apikey": api_key,
            "resource": sha256,
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("response_code") == 1:  # File found
                result["vt_available"] = True
                result["positives"] = data.get("positives", 0)
                result["total"] = data.get("total", 0)
                result["scan_date"] = data.get("scan_date")
                result["permalink"] = data.get("permalink")
                
                scans = data.get("scans", {})
                for engine, scan_result in scans.items():
                    if scan_result.get("detected"):
                        result["detections"][engine] = scan_result.get("result", "Malware")
            elif data.get("response_code") == 0:
                # File not found in VT
                result["vt_available"] = False
                
    except ImportError:
        logger.debug("requests not available for VirusTotal")
    except Exception as e:
        logger.warning(f"Error querying VirusTotal: {e}")
    
    return result


def enrich_with_local_ti_feeds(sha256: str, iocs: List[str]) -> Dict[str, Any]:
    """
    Enrich with local threat intelligence feeds.
    This is a placeholder - in production, this would query local TI databases.
    """
    result = {
        "local_ti_matches": [],
        "reputation": "unknown",
        "ioc_matches": {},
    }
    
    # Placeholder: Check against local IOC files if they exist
    ti_dir = Path(__file__).parent.parent.parent / "ti_feeds"
    if ti_dir.exists():
        # Example: Check SHA256 against known bad hashes
        for ti_file in ti_dir.glob("*.txt"):
            try:
                content = ti_file.read_text(encoding="utf-8")
                if sha256.lower() in content.lower():
                    result["local_ti_matches"].append(ti_file.name)
                    result["reputation"] = "malicious"
            except Exception:
                pass
    
    # Check IOCs against local feeds
    for ioc in iocs:
        if ti_dir.exists():
            for ti_file in ti_dir.glob("*.txt"):
                try:
                    content = ti_file.read_text(encoding="utf-8")
                    if ioc.lower() in content.lower():
                        if ioc not in result["ioc_matches"]:
                            result["ioc_matches"][ioc] = []
                        result["ioc_matches"][ioc].append(ti_file.name)
                except Exception:
                    pass
    
    return result


def enrich_indicators(
    static_analysis: Dict[str, Any],
    dynamic_analysis: Dict[str, Any],
    sha256: str,
    file_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Main enrichment function that combines all TI sources.
    
    Args:
        static_analysis: Static analysis results
        dynamic_analysis: Dynamic analysis results
        sha256: File SHA256 hash
        file_path: Optional file path
    
    Returns:
        Enriched indicators and reputation data
    """
    # Extract IOCs from analysis
    iocs = []
    
    # URLs from static analysis
    urls = static_analysis.get("suspicious_strings", {}).get("urls", [])
    iocs.extend(urls[:10])  # Limit to top 10 URLs
    
    # YARA matches
    yara_matches = static_analysis.get("yara_matches", [])
    
    # VirusTotal enrichment
    vt_api_key = os.getenv("VIRUSTOTAL_API_KEY")
    vt_result = enrich_with_virustotal(sha256, vt_api_key)
    
    # Local TI enrichment
    local_ti_result = enrich_with_local_ti_feeds(sha256, iocs)
    
    # YARA DB enrichment
    yara_result = enrich_with_yara_db(sha256, file_path or Path(""), yara_matches)
    
    # Combine results
    enriched = {
        "sha256": sha256,
        "yara_enrichment": yara_result,
        "virustotal": vt_result,
        "local_ti": local_ti_result,
        "top_iocs": iocs[:5],  # Top 5 IOCs
        "reputation_score": _calculate_reputation_score(vt_result, local_ti_result, yara_result),
    }
    
    return enriched


def _calculate_reputation_score(
    vt_result: Dict[str, Any],
    local_ti_result: Dict[str, Any],
    yara_result: Dict[str, Any],
) -> float:
    """
    Calculate a reputation score (0.0 = safe, 1.0 = malicious).
    """
    score = 0.0
    
    # VirusTotal contribution
    if vt_result.get("vt_available"):
        positives = vt_result.get("positives", 0)
        total = vt_result.get("total", 0)
        if total > 0:
            vt_ratio = positives / total
            score += vt_ratio * 0.5  # VT contributes up to 50%
    
    # Local TI contribution
    if local_ti_result.get("reputation") == "malicious":
        score += 0.3  # Local TI contributes 30%
    
    # YARA contribution
    rule_count = yara_result.get("rule_count", 0)
    if rule_count > 0:
        yara_confidence = sum(yara_result.get("confidence_scores", {}).values()) / rule_count
        score += min(yara_confidence * 0.2, 0.2)  # YARA contributes up to 20%
    
    return min(score, 1.0)

