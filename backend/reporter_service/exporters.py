from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

from orchestrator.config import settings

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    REPORTLAB = True
except Exception:
    REPORTLAB = False


def _job_dir(job_id: str) -> Path:
    return Path(settings.storage_root) / settings.jobs_dir / job_id


def _read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_pdf(job_id: str) -> Path:
    job = _job_dir(job_id)
    minimal_path = job / "result.json"
    analysis_path = job / "analysis.json"
    out_pdf = job / "report.pdf"

    if out_pdf.exists():
        return out_pdf

    minimal = _read_json(minimal_path) if minimal_path.exists() else {}
    analysis = _read_json(analysis_path) if analysis_path.exists() else {}

    if REPORTLAB and settings.enable_pdf_export:
        c = canvas.Canvas(str(out_pdf), pagesize=A4)
        width, height = A4
        x, y = 40, height - 40

        def line(txt: str):
            nonlocal y
            c.drawString(x, y, txt[:110])
            y -= 14
            if y < 40:
                c.showPage()
                y = height - 40

        c.setTitle(f"Zorbox Report - {minimal.get('filename', job_id)}")
        c.setFont("Helvetica-Bold", 14)
        line("Zorbox Sandbox Report (MVP)")
        c.setFont("Helvetica", 10)
        line("")
        line(f"Job ID: {job_id}")
        line(f"Filename: {minimal.get('filename')}  |  SHA256: {minimal.get('sha256')}")
        line(f"MIME: {minimal.get('mime')}  |  Size: {analysis.get('size','?')}")
        line(f"Final Score: {minimal.get('final_score')}  |  Risk: {minimal.get('risk_level')}")
        line("")
        line("Static Analysis:")
        st = (analysis.get("static") or {})
        line(f"  Ext: {st.get('ext')}  | Entropy: {st.get('entropy')}")
        ss = st.get("suspicious_strings") or {}
        line(f"  Suspicious strings: {ss.get('suspect_hits')}  | URLs: {ss.get('url_count')}")
        line(f"  ZIP: members={((st.get('zip_info') or {}).get('members'))} enc={((st.get('zip_info') or {}).get('encrypted'))}")
        pe = st.get("pe_info") or {}
        line(f"  PE: is_pe={pe.get('is_pe')} imports_hits={pe.get('imports_hits')} packed_secs={pe.get('suspicious_sections')}")
        ym = st.get("yara_matches") or []
        if ym:
            line(f"  YARA: {', '.join(ym)[:100]}")
        line("")
        line("Dynamic Analysis:")
        dy = (analysis.get("dynamic") or {})
        line(f"  Trace Score: {dy.get('trace_score')} | Present: {dy.get('rawTracePresent')}")
        line("")
        line("Aggregation:")
        line(f"  Rule score: {analysis.get('static',{}).get('static_score')}  |  AI score: {analysis.get('ai_score')}")
        line(f"  Final: {analysis.get('final_score')}  |  Level: {analysis.get('risk_level')}")

        c.showPage()
        c.save()
        return out_pdf
    else:
        # Fallback: write a plain text summary (if PDF disabled/missing reportlab)
        fallback = job / "report.txt"
        payload = {
            "minimal": minimal,
            "analysis": analysis,
            "note": "Install reportlab and set ENABLE_PDF_EXPORT=1 to get a PDF report.",
        }
        fallback.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return fallback


def ensure_stix(job_id: str) -> Path:
    job = _job_dir(job_id)
    result_json = job / "result.json"
    analysis_json = job / "analysis.json"
    out_stix = job / "result.stix.json"
    if out_stix.exists():
        return out_stix

    minimal = _read_json(result_json) if result_json.exists() else {}
    analysis = _read_json(analysis_json) if analysis_json.exists() else {}

    # Minimal STIX Bundle (manual) - avoids heavy deps if not available
    urls = (analysis.get("static") or {}).get("suspicious_strings", {}).get("urls", [])
    sha256 = minimal.get("sha256")
    filename = minimal.get("filename")

    bundle = {
        "type": "bundle",
        "id": f"bundle--{job_id}",
        "spec_version": "2.1",
        "objects": [
            {
                "type": "observed-data",
                "id": f"observed-data--{job_id}",
                "number_observed": 1,
                "first_observed": None,
                "last_observed": None,
                "objects": {
                    "0": {
                        "type": "file",
                        "name": filename,
                        "hashes": {"SHA-256": sha256},
                    }
                },
            },
        ],
    }

    if urls:
        for i, u in enumerate(urls):
            bundle["objects"].append(
                {
                    "type": "indicator",
                    "id": f"indicator--{job_id}-{i}",
                    "pattern": f"[url:value = '{u}']",
                    "pattern_type": "stix",
                }
            )

    out_stix.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_stix


def ensure_gemini_summary_pdf(job_id: str) -> Path:
    """
    Generate a PDF report from Gemini AI summary.
    Creates a professional, human-readable report.
    """
    job = _job_dir(job_id)
    out_pdf = job / "gemini_summary.pdf"
    
    if out_pdf.exists():
        return out_pdf
    
    # Import here to avoid circular dependency
    from gemini_service.summarizer import ensure_gemini_summary
    
    summary = ensure_gemini_summary(job_id)
    minimal_path = job / "result.json"
    minimal = _read_json(minimal_path) if minimal_path.exists() else {}
    
    if REPORTLAB and settings.enable_pdf_export and settings.enable_gemini_summary:
        c = canvas.Canvas(str(out_pdf), pagesize=A4)
        width, height = A4
        x, y = 50, height - 50
        line_height = 16
        margin_bottom = 50
        
        def line(txt: str, font_name: str = "Helvetica", font_size: int = 10, bold: bool = False):
            nonlocal y
            if y < margin_bottom:
                c.showPage()
                y = height - 50
            font_style = f"{font_name}-Bold" if bold else font_name
            c.setFont(font_style, font_size)
            # Word wrap for long lines
            words = txt.split()
            current_line = ""
            for word in words:
                test_line = current_line + (" " if current_line else "") + word
                if c.stringWidth(test_line, font_style, font_size) < width - 100:
                    current_line = test_line
                else:
                    if current_line:
                        c.drawString(x, y, current_line[:100])
                        y -= line_height
                        if y < margin_bottom:
                            c.showPage()
                            y = height - 50
                    current_line = word
            if current_line:
                c.drawString(x, y, current_line[:100])
            y -= line_height
        
        # Title
        c.setTitle(f"AI Analysis Summary - {minimal.get('filename', job_id)}")
        line("Zorbox Sandbox - AI-Powered Analysis Summary", "Helvetica", 16, bold=True)
        y -= 10
        
        # File Information
        line("", "Helvetica", 12)
        line("File Information", "Helvetica", 12, bold=True)
        line(f"Filename: {minimal.get('filename', 'Unknown')}")
        line(f"SHA256: {minimal.get('sha256', 'N/A')}")
        line(f"Risk Score: {minimal.get('final_score', 0)}/100 - {minimal.get('risk_level', 'UNKNOWN')}")
        line("", "Helvetica", 12)
        
        # Executive Summary
        if not summary.get("error"):
            line("Executive Summary", "Helvetica", 12, bold=True)
            exec_summary = summary.get("executive_summary", "No summary available.")
            line(exec_summary)
            line("", "Helvetica", 12)
            
            # Key Findings
            findings = summary.get("key_findings", [])
            if findings:
                line("Key Findings", "Helvetica", 12, bold=True)
                for idx, finding in enumerate(findings, 1):
                    line(f"{idx}. {finding}")
                line("", "Helvetica", 12)
            
            # Threat Assessment
            threat = summary.get("threat_assessment", "")
            if threat:
                line("Threat Assessment", "Helvetica", 12, bold=True)
                line(threat)
                line("", "Helvetica", 12)
            
            # Indicators of Compromise
            iocs = summary.get("indicators_of_compromise", {})
            if iocs and isinstance(iocs, dict):
                line("Indicators of Compromise", "Helvetica", 12, bold=True)
                if iocs.get("yara_matches"):
                    line(f"YARA Matches: {', '.join(iocs['yara_matches'][:5])}")
                if iocs.get("suspicious_urls"):
                    line(f"Suspicious URLs: {len(iocs['suspicious_urls'])} detected")
                if iocs.get("pe_suspicious_apis"):
                    line(f"PE Suspicious APIs: {iocs['pe_suspicious_apis']} found")
                line("", "Helvetica", 12)
            
            # Recommendations
            recommendations = summary.get("recommendations", [])
            if recommendations:
                line("Recommendations", "Helvetica", 12, bold=True)
                for idx, rec in enumerate(recommendations, 1):
                    line(f"{idx}. {rec}")
                line("", "Helvetica", 12)
            
            # Technical Details
            tech_details = summary.get("technical_details", "")
            if tech_details:
                line("Technical Details", "Helvetica", 12, bold=True)
                line(tech_details)
                line("", "Helvetica", 12)
            
            # Footer
            model_name = summary.get("model", "unknown")
            line(f"Generated by: {summary.get('generated_by', 'AI')} ({model_name})", "Helvetica", 8)
        else:
            line("Error generating AI summary", "Helvetica", 12, bold=True)
            line(summary.get("error", "Unknown error"))
            if summary.get("message"):
                line(summary.get("message"))
        
        c.showPage()
        c.save()
        return out_pdf
    else:
        # Fallback: return JSON file path
        return job / "gemini_summary.json"
