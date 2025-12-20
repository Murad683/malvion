from __future__ import annotations

import io
import json
import math
import re
import zipfile
from pathlib import Path
from typing import Dict, Any, Tuple, List

# opsional: PE faylları üçün dərinləşdirmə
try:
    import pefile  # pip install pefile (istəyə görə)
except Exception:
    pefile = None

# opsional: YARA inteqrasiyası (graceful fallback)
try:
    import yara  # type: ignore
except Exception:
    yara = None

SUSPICIOUS_STRINGS = [
    # JS/PS1 obfuskasiya + zərərli patternlər
    r"charCodeAt\(",
    r"fromCharCode\(",
    r"atob\(",
    r"btoa\(",
    r"eval\(",
    r"new Function\(",
    r"document\.write\(",
    r"XMLHttpRequest\(",
    r"fetch\(",
    r"IEX\s*\(",
    r"Invoke-Expression",
    r"powershell\s*-enc",
    r"BitsTransfer",
    r"DownloadString",
    r"URLDownloadToFile",
]

URL_REGEX = re.compile(
    r"https?://[A-Za-z0-9\-\._~:/\?#\[\]@!\$&'\(\)\*\+,;=%]+",
    re.IGNORECASE,
)

# Uzantı → ilkin risk bazası (ballara kiçik təsir)
# Increased baselines for more aggressive scoring
EXT_BASELINE = {
    ".exe": 35,  # Increased from 30
    ".dll": 30,  # Increased from 25
    ".js": 25,   # Increased from 20
    ".ps1": 30,  # Increased from 25
    ".vbs": 30,  # Increased from 25
    ".cmd": 25,  # Increased from 20
    ".bat": 25,  # Increased from 20
    ".zip": 15,  # Increased from 10 - archives can contain malware
    ".rar": 18,  # Increased from 12
    ".7z": 18,   # Increased from 12
    ".docm": 25,  # Increased from 22
    ".xlsm": 25,  # Increased from 22
    ".pptm": 25,  # Increased from 22
    ".docx": 10,   # Increased from 8
    ".xlsx": 10,   # Increased from 8
    ".pptx": 10,   # Increased from 8
    ".pdf": 8,    # Increased from 6
    ".doc": 10,   # Old Word documents
    ".xls": 10,   # Old Excel documents
    ".ppt": 10,   # Old PowerPoint documents
    ".txt": 5,    # Text files - low baseline but can contain scripts
    ".rtf": 8,    # Rich Text Format - can contain malware
    ".scr": 40,   # Screensaver files often used for malware
    ".com": 35,   # COM files
    ".pif": 40,   # PIF files often malicious
}

# Dinamik trace açar sözləri (adapter_native rawTrace-dən)
TRACE_WEIGHTS = {
    "connect(": 10,
    "HttpOpenRequest": 8,
    "URLDownloadToFile": 12,
    "CreateProcess": 12,
    "WriteFile": 5,
    "RegSetValue": 8,
    "VirtualAlloc": 10,
    "LoadLibrary": 5,
    "socket(": 7,
    "WSA": 6,
    "DnsQuery": 7,
}

def _calc_entropy(bytez: bytes, sample: int = 4096) -> float:
    """Sadə Shannon entropiya (sürət üçün nümunə götürmə ilə)."""
    if not bytez:
        return 0.0
    data = bytez if len(bytez) <= sample else bytez[:sample]
    freq = {}
    for b in data:
        freq[b] = freq.get(b, 0) + 1
    ent = 0.0
    for c in freq.values():
        p = c / len(data)
        ent -= p * math.log(p, 2)
    return ent  # 0..8

def _read_head(path: Path, n: int = 8192) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read(n)
    except Exception:
        return b""

def _scan_strings(text: str) -> Dict[str, Any]:
    hits = 0
    for pat in SUSPICIOUS_STRINGS:
        if re.search(pat, text, flags=re.IGNORECASE):
            hits += 1
    url_list = URL_REGEX.findall(text)
    # unikallaşdır
    dedup_urls = list(dict.fromkeys(url_list))
    return {"suspect_hits": hits, "url_count": len(dedup_urls), "urls": dedup_urls}

def _inspect_zip(path: Path, password: Optional[str] = None) -> Dict[str, Any]:
    res: Dict[str, Any] = {
        "members": 0, 
        "exe_like": 0, 
        "script_like": 0, 
        "office_like": 0, 
        "encrypted": 0,
        "double_extension": 0,
        "suspicious_names": 0,
        "large_files": 0,
        "total_size": 0
    }
    try:
        pwd = password.encode("utf-8") if password else None
        with zipfile.ZipFile(path, "r") as z:
            enc = 0
            suspicious_patterns = ["invoice", "document", "readme", "receipt", "scan", "photo", "image"]
            
            for zi in z.infolist():
                res["members"] += 1
                res["total_size"] += zi.file_size
                
                # encrypted bayraq
                if zi.flag_bits & 0x1:
                    enc += 1
                
                low = zi.filename.lower()
                
                # Check for double extensions (common malware tactic)
                if low.count(".") > 1 and any(low.endswith(ext) for ext in [".exe", ".scr", ".bat", ".cmd", ".com", ".pif"]):
                    # e.g., "document.pdf.exe"
                    if any(pat in low for pat in [".pdf.", ".jpg.", ".png.", ".doc.", ".xls.", ".txt."]):
                        res["double_extension"] += 1
                
                # Suspicious filenames
                if any(pat in low for pat in suspicious_patterns):
                    if low.endswith((".exe", ".scr", ".bat", ".cmd", ".js", ".vbs")):
                        res["suspicious_names"] += 1
                
                # Large files in archive (could be packed malware)
                if zi.file_size > 5 * 1024 * 1024:  # > 5MB
                    res["large_files"] += 1
                
                if low.endswith((".exe", ".dll", ".scr", ".com", ".pif", ".bat", ".cmd")):
                    res["exe_like"] += 1
                if low.endswith((".js", ".ps1", ".vbs", ".jar")):
                    res["script_like"] += 1
                if low.endswith((".docm", ".xlsm", ".pptm", ".docx", ".xlsx", ".pptx")):
                    res["office_like"] += 1
                    
            res["encrypted"] = enc
            
            # If archive contains executables, it's highly suspicious
            if res["exe_like"] > 0 or res["script_like"] > 0:
                res["contains_executables"] = True
            else:
                res["contains_executables"] = False
                
    except zipfile.BadZipFile:
        # Not a valid ZIP
        pass
    except Exception as e:
        logger.warning(f"Error inspecting ZIP {path}: {e}")
    return res

def _try_yara_scan(path: Path) -> List[str]:
    """
    Scan file with YARA rules. Also scans archive contents if it's a ZIP.
    """
    if not yara:
        logger.debug("YARA module not available")
        return []
    matches = []
    try:
        # yara-rules qovluğu repo kökündədir: backend/../../yara-rules
        rules_dir = Path(__file__).resolve().parents[2] / "yara-rules"
        if not rules_dir.exists():
            logger.warning(f"YARA rules directory not found: {rules_dir}")
            return []
        # bütün .yar fayllarını birləşdir
        files = {f.name: str(f) for f in rules_dir.glob("*.yar")}
        if not files:
            logger.warning(f"No YARA rule files found in {rules_dir}")
            return []
        logger.info(f"Compiling {len(files)} YARA rule files: {list(files.keys())}")
        compiled = yara.compile(filepaths=files)  # type: ignore
        
        # Scan the main file
        file_matches = compiled.match(str(path))  # type: ignore
        matches.extend([m.rule for m in file_matches])
        
        # If it's a ZIP, also scan archive contents
        if path.suffix.lower() == ".zip":
            try:
                import zipfile
                import tempfile
                with zipfile.ZipFile(path, "r") as z:
                    for zi in z.infolist():
                        if zi.file_size > 100 * 1024 * 1024:  # Skip files > 100MB
                            continue
                        # Extract and scan suspicious files
                        if any(zi.filename.lower().endswith(ext) for ext in [".exe", ".dll", ".scr", ".bat", ".cmd", ".js", ".vbs", ".ps1"]):
                            try:
                                with tempfile.NamedTemporaryFile(delete=False) as tmp:
                                    tmp.write(z.read(zi))
                                    tmp_path = Path(tmp.name)
                                    zip_matches = compiled.match(str(tmp_path))  # type: ignore
                                    matches.extend([m.rule for m in zip_matches])
                                    tmp_path.unlink()
                            except Exception as e:
                                logger.debug(f"Could not scan archive member {zi.filename}: {e}")
            except Exception as e:
                logger.debug(f"Could not scan ZIP contents: {e}")
        
        # Deduplicate matches
        rule_names = list(dict.fromkeys(matches))
        if rule_names:
            logger.info(f"YARA matches found: {rule_names}")
        else:
            logger.debug(f"No YARA matches for {path}")
        return rule_names
    except Exception as e:
        logger.error(f"Error in YARA scan: {e}", exc_info=True)
        return []

def _inspect_pe(path: Path) -> Dict[str, Any]:
    out = {"is_pe": False, "imports_hits": 0, "suspicious_sections": 0}
    if not pefile:
        return out
    try:
        pe = pefile.PE(str(path))
        out["is_pe"] = True
        # importlarda şübhəli API-lər
        wanted = [
            b"URLDownloadToFile", b"WinHttpOpen", b"WinHttpConnect",
            b"InternetOpen", b"InternetConnect", b"HttpOpenRequest",
            b"VirtualAlloc", b"WriteProcessMemory", b"CreateRemoteThread",
            b"RegSetValue", b"RegCreateKey", b"ShellExecute",
        ]
        found = 0
        if hasattr(pe, "DIRECTORY_ENTRY_IMPORT"):
            for entry in pe.DIRECTORY_ENTRY_IMPORT:
                for imp in entry.imports:
                    if imp.name and any(w in imp.name for w in wanted):
                        found += 1
        out["imports_hits"] = found

        # entropiyası yüksək section-lar
        s_susp = 0
        for s in pe.sections:
            try:
                d = bytes(s.get_data()[:4096])
                if _calc_entropy(d, sample=len(d)) > 7.0:
                    s_susp += 1
            except Exception:
                pass
        out["suspicious_sections"] = s_susp

    except Exception:
        pass
    return out

def _score_from_trace(raw_trace_text: str) -> Tuple[int, Dict[str, int]]:
    score = 0
    details: Dict[str, int] = {}
    for key, w in TRACE_WEIGHTS.items():
        c = raw_trace_text.count(key)
        if c:
            details[key] = c
            score += min(100, c * w)
    return min(score, 100), details

def _read_text_safely(path: Path, limit: int = 256_000) -> str:
    try:
        with open(path, "rb") as f:
            data = f.read(limit)
        # Sadə tekst dekod – binary olsa da bəzi JS/PS1 üçün iş görür
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""

def analyze_file_static(path: Path, password: Optional[str] = None) -> Dict[str, Any]:
    """
    Faylın özündən çıxarılan xüsusiyyətlər + ilkin bal.
    Enhanced with Office, PDF, JS, and additional archive support.
    """
    ext = path.suffix.lower()
    base = EXT_BASELINE.get(ext, 5)
    head = _read_head(path)
    ent = _calc_entropy(head)
    text = _read_text_safely(path)
    strings = _scan_strings(text)
    zip_info = _inspect_zip(path, password=password)
    pe_info = _inspect_pe(path) if ext in (".exe", ".dll") else {"is_pe": False}
    yara_matches = _try_yara_scan(path)
    
    # Enhanced static analysis
    office_info = {}
    pdf_info = {}
    js_info = {}
    archive_7z_info = {}
    archive_rar_info = {}
    
    try:
        from enhanced_static_analyzer import (
            analyze_office_file, analyze_pdf_file, analyze_javascript_file,
            extract_from_7z, extract_from_rar
        )
        
        # Office files
        if ext in (".doc", ".docm", ".docx", ".xls", ".xlsm", ".xlsx", ".ppt", ".pptm", ".pptx"):
            office_info = analyze_office_file(path, password)
        
        # PDF files
        if ext == ".pdf":
            pdf_info = analyze_pdf_file(path)
        
        # JavaScript files
        if ext == ".js":
            js_info = analyze_javascript_file(path)
        
        # 7z archives
        if ext == ".7z":
            archive_7z_info = extract_from_7z(path, password)
        
        # RAR archives
        if ext in (".rar", ".r00"):
            archive_rar_info = extract_from_rar(path, password)
            
    except ImportError:
        logger.debug("Enhanced static analyzer modules not available")
    except Exception as e:
        logger.warning(f"Error in enhanced static analysis: {e}")

    score = base

    # entropiya (zip/pe-də yüksək ola bilər)
    if ent > 7.5:
        score += 15  # Very high entropy - likely packed/encrypted
    elif ent > 7.0:
        score += 12
    elif ent > 6.5:
        score += 8
    elif ent > 6.0:
        score += 5

    # şübhəli sətrlər
    score += min(25, strings["suspect_hits"] * 5)  # Increased from 4 to 5
    # url-lar
    if strings["url_count"] > 0:
        score += min(20, strings["url_count"] * 3)  # Increased from 2 to 3

    # zip içində exe/script - MUCH MORE AGGRESSIVE SCORING
    if zip_info.get("contains_executables") or zip_info["exe_like"] > 0 or zip_info["script_like"] > 0:
        # Archive containing executables is HIGHLY suspicious - MAJOR RED FLAG
        score += 50  # Increased base penalty from 35 to 50
        score += min(30, zip_info["exe_like"] * 15)  # Increased from 10 to 15 per exe
        score += min(25, zip_info["script_like"] * 10)  # Increased from 8 to 10 per script
        
        # Double extension = VERY suspicious - almost always malware
        if zip_info.get("double_extension", 0) > 0:
            score += 30  # Increased from 20 - double extension is a major red flag
        
        # Suspicious filenames with executables
        if zip_info.get("suspicious_names", 0) > 0:
            score += 20  # Increased from 15
            
        # Minimum score floor for archives with executables
        # If we detected executables in archive, it should be at least 60 points
        current_min = 50  # base + minimum from executables
        if score < current_min:
            score = current_min
            
    # Encrypted archives are suspicious (especially with executables)
    if zip_info.get("encrypted", 0) > 0:
        score += 15  # Increased from 10
        # If encrypted AND contains executables, that's very suspicious
        if zip_info.get("contains_executables"):
            score += 20  # Additional penalty

    # PE analiz
    if pe_info.get("is_pe"):
        score += min(20, pe_info.get("imports_hits", 0) * 3)
        score += min(15, pe_info.get("suspicious_sections", 0) * 5)

    # YARA uyğunluqları - MUCH MORE IMPORTANT
    if len(yara_matches) > 0:
        # YARA matches are strong indicators
        score += min(40, len(yara_matches) * 10)  # Increased from 5 to 10 per match
        # If YARA matches, this is likely malware
        if any("malware" in m.lower() or "trojan" in m.lower() or "virus" in m.lower() for m in yara_matches):
            score += 30  # Additional penalty for malware-specific YARA hits

    # Enhanced analysis scoring
    if office_info.get("has_macros"):
        score += 10
    if office_info.get("suspicious_macros"):
        score += 15
    
    if pdf_info.get("has_javascript"):
        score += 8
    if pdf_info.get("js_count", 0) > 3:
        score += 5
    
    if js_info.get("is_obfuscated"):
        score += 12
    if len(js_info.get("suspicious_functions", [])) > 0:
        score += min(10, len(js_info["suspicious_functions"]) * 2)
    
    # Use 7z or RAR info if available
    if archive_7z_info.get("members", 0) > 0:
        score += min(15, archive_7z_info.get("exe_like", 0) * 7 + archive_7z_info.get("script_like", 0) * 5)
        zip_info = archive_7z_info  # Use 7z info instead
    elif archive_rar_info.get("members", 0) > 0:
        score += min(15, archive_rar_info.get("exe_like", 0) * 7 + archive_rar_info.get("script_like", 0) * 5)
        zip_info = archive_rar_info  # Use RAR info instead
    
    # Final score clamping with minimum floor for suspicious archives
    # If archive contains executables, enforce minimum of 50
    if ext in (".zip", ".rar", ".7z") and zip_info.get("contains_executables"):
        score = max(50, score)  # Minimum 50 for archives with executables
    
    score = max(0, min(score, 100))
    
    logger.info(f"Final static score for {path.name}: {score} (base={base}, ext={ext}, exe_in_zip={zip_info.get('exe_like', 0)}, yara={len(yara_matches)})")
    
    return {
        "ext": ext,
        "entropy": round(ent, 3),
        "suspicious_strings": strings,
        "zip_info": zip_info,
        "pe_info": pe_info,
        "yara_matches": yara_matches,
        "office_info": office_info,
        "pdf_info": pdf_info,
        "js_info": js_info,
        "static_score": score,
    }

def analyze_dynamic(raw_trace_json_path: Path | None) -> Dict[str, Any]:
    if not raw_trace_json_path or not raw_trace_json_path.exists():
        return {"trace_score": 0, "trace_hits": {}, "rawTracePresent": False}
    try:
        data = json.loads(raw_trace_json_path.read_text(encoding="utf-8"))
        raw = data.get("rawTrace", "")
        tscore, hits = _score_from_trace(raw)
        return {"trace_score": tscore, "trace_hits": hits, "rawTracePresent": True}
    except Exception:
        return {"trace_score": 0, "trace_hits": {}, "rawTracePresent": False}

def _risk_level(final_score: int) -> str:
    if final_score < 30:
        return "LOW"
    if final_score < 60:
        return "MEDIUM"
    if final_score < 80:
        return "HIGH"
    return "CRITICAL"

import logging

logger = logging.getLogger(__name__)


def _calculate_gemini_ai_score(static_analysis: Dict[str, Any], dynamic_analysis: Dict[str, Any]) -> int:
    """
    Calculate AI score directly using Gemini API.
    Returns a score from 0-100 based on AI analysis of static and dynamic features.
    """
    try:
        import google.generativeai as genai
        from orchestrator.config import settings
        
        if not settings.gemini_api_key:
            logger.warning("Gemini API key not configured, falling back to rule-based scoring")
            return static_analysis["static_score"]
        
        logger.debug(f"Calling Gemini API for AI scoring (model: {settings.gemini_model})")
        
        # Configure Gemini
        genai.configure(api_key=settings.gemini_api_key)
        
        # List available models to find working one - filter to stable models only
        available_models = []
        # Preferred stable models (not preview/experimental to avoid quota issues)
        preferred_models = [
            "gemini-1.5-flash",
            "gemini-1.5-pro", 
            "gemini-flash-latest",
            "gemini-pro-latest",
        ]
        
        try:
            all_models = []
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    model_id = m.name.replace('models/', '')
                    all_models.append(model_id)
            
            # Filter to preferred stable models first
            for preferred in preferred_models:
                if preferred in all_models:
                    available_models.append(preferred)
            
            # Only add other models if preferred ones not found
            if not available_models:
                # Add any other non-preview models (stable only)
                for model_id in all_models:
                    # Exclude preview, experimental, and special purpose models
                    excluded_patterns = ["-preview", "-exp", "-thinking", "-image", "-tts", "-robotics", "-computer-use", "gemma", "learnlm"]
                    if not any(pattern in model_id for pattern in excluded_patterns):
                        if model_id not in available_models:
                            available_models.append(model_id)
                            if len(available_models) >= 3:  # Limit to 3 models
                                break
            
            logger.debug(f"Filtered Gemini models (stable only): {available_models[:5]}")
        except Exception as e:
            logger.debug(f"Could not list models: {e}")
            # Use default fallback list
            available_models = []
        
        # Normalize model name
        model_name = settings.gemini_model
        if model_name.startswith("models/"):
            model_name = model_name.replace("models/", "")
        
        # Build list of models to try - prioritize available models
        models_to_try = []
        
        # If we have available models, use them first
        if available_models:
            # Add configured model first if available
            if model_name in available_models:
                models_to_try.append(model_name)
            # Add all other available models
            for avail in available_models:
                if avail not in models_to_try:
                    models_to_try.append(avail)
        
        # Fallback to common model names if list failed
        if not models_to_try:
            # Try common model names in order of preference (stable models only)
            fallback_models = [
                "gemini-1.5-flash",      # Fast and reliable, lower quota usage
                "gemini-flash-latest",   # Latest stable flash
                "gemini-1.5-pro",        # More capable but uses more quota
                "gemini-pro-latest",     # Latest stable pro
            ]
            models_to_try = [model_name] if model_name in fallback_models else []
            models_to_try.extend([m for m in fallback_models if m not in models_to_try])
        
        # Limit to first 3 models to avoid quota issues
        models_to_try = models_to_try[:3]
        logger.info(f"Will try Gemini models in order (limited to 3): {models_to_try}")
        
        # Try each model until one works
        model = None
        last_error = None
        for model_to_try in models_to_try:
            try:
                # Test if model can be initialized
                model = genai.GenerativeModel(model_name=model_to_try)
                logger.info(f"✅ Successfully initialized Gemini model: {model_to_try}")
                break
            except Exception as e:
                logger.debug(f"Model {model_to_try} failed to initialize: {e}")
                last_error = e
                continue
        
        if model is None:
            logger.error(f"❌ All Gemini models failed to initialize. Tried: {', '.join(models_to_try)}. Last error: {last_error}")
            # Don't raise, return fallback score instead
            logger.warning("⚠️  Falling back to rule-based score due to Gemini API issues")
            return static_analysis["static_score"]
        
        # Format prompt for detailed AI analysis
        yara_matches = static_analysis.get('yara_matches', [])
        zip_info = static_analysis.get('zip_info', {})
        pe_info = static_analysis.get('pe_info', {})
        suspicious_strings = static_analysis.get('suspicious_strings', {})
        
        # Extract detailed information for context
        entropy = static_analysis.get('entropy', 0)
        file_ext = static_analysis.get('ext', 'N/A')
        rule_score = static_analysis.get('static_score', 0)
        
        # Format comprehensive prompt for intelligent analysis
        # Add unique identifier to prevent caching/same responses - use file-specific data
        import hashlib
        import time
        # Create unique ID from file characteristics + timestamp for variation
        file_hash = static_analysis.get('sha256', '')[:8] if 'sha256' in static_analysis else ''
        unique_data = f"{file_ext}_{entropy:.4f}_{len(yara_matches)}_{zip_info.get('exe_like', 0)}_{zip_info.get('contains_executables', False)}"
        unique_id = hashlib.md5(f"{unique_data}_{int(time.time() * 1000) % 10000}".encode()).hexdigest()[:8]
        
        # Calculate combination score to make prompt unique
        combo_score = (len(yara_matches) * 10) + (zip_info.get('exe_like', 0) * 5) + (int(entropy * 10)) + (pe_info.get('imports_hits', 0) * 3)
        
        prompt = f"""Sən siber təhlükəsizlik üzrə ekspert mütəxəssissən. HƏR FAYL UNİKALDİR və fərqli analiz tələb edir. 
Bu fayl üçün UNIQUE ID: {unique_id}. Kombinasiya göstəricisi: {combo_score}.

XƏBƏRDARLIQ: Əgər bu fayl üçün digər fayllarla eyni bal versənsə, SƏHV EDIRSƏN. Hər fayl öz xüsusiyyətlərinə görə fərqli bal almalıdır.

ƏSAS PRİNSİP: Rule-based bal {rule_score}-dir (bunu təkrar etmə!). SƏNİN MƏQSƏDİN: Bu faylın spesifik xüsusiyyətlərinə əsasən FƏRQLİ və DƏQİQ bal verməkdir. 

HƏR FAYL FƏRQLİDİR - aşağıdakı kombinasiyalara diqqət yetir:
1. Pattern recognition - xüsusiyyətlər arasındakı KONKRET korrelyasiyaları gör
2. Context awareness - BU faylın tipi və kombinasiyaları
3. Behavioral analysis - BU faylın dinamik davranışı
4. Risk amplification - BU fayldakı konkret amillərin kombinasiyası

DETALLI ANALİZ MƏLUMATLARI (BU FAYL ÜÇÜN):

Fayl Əsaslı - BU FAYLIN XÜSUSİYYƏTLƏRİ:
- Fayl tipi/uzantısı: {file_ext}
- Entropiya: {entropy:.4f} (normal: 0-6.0, şübhəli: 6.5-7.0, yüksək şübhəli: 7.0-7.5, çox təhlükəli: >7.5)
  → QEYD: Bu {entropy:.4f} entropiyası {('çox yüksək' if entropy > 7.5 else 'yüksək' if entropy > 7.0 else 'orta' if entropy > 6.5 else 'normal')} səviyyəsindədir.
- Rule-based bal (yalnız istinad, təkrar etmə): {rule_score}

Statik Analiz:
- Şübhəli string pattern sayı: {suspicious_strings.get('suspect_hits', 0)}
- Yüklənmiş URL sayı: {suspicious_strings.get('url_count', 0)}
- YARA qayda uyğunluqları: {len(yara_matches)} {'[' + ', '.join(yara_matches[:5]) + ']' if yara_matches else 'yoxdur'}

PE Fayl Analizi (Windows executable):
- PE fayldır: {pe_info.get('is_pe', False)}
- Şübhəli API importları: {pe_info.get('imports_hits', 0)} (network, memory manipulation, registry və s.)
- Yüksək entropiyalı section-lar: {pe_info.get('suspicious_sections', 0)} (packing/obfuscation göstəricisi)

Arxiv Analizi:
- Arxivdə faylların sayı: {zip_info.get('members', 0)}
- Executable fayllar (.exe, .scr, .com): {zip_info.get('exe_like', 0)}
- Script fayllar (.bat, .ps1, .vbs, .js): {zip_info.get('script_like', 0)}
- Şifrələnmiş fayllar: {zip_info.get('encrypted', 0)}
- İkiqat uzantılı fayllar (.pdf.exe, .jpg.scr): {zip_info.get('double_extension', 0)}
- Şübhəli adlı fayllar: {zip_info.get('suspicious_names', 0)}
- Executable ehtiva edir: {zip_info.get('contains_executables', False)}

Dinamik Analiz (Sandbox):
- Trace balı (0-100): {dynamic_analysis.get('trace_score', 0)}
- Davranış göstəriciləri var: {dynamic_analysis.get('rawTracePresent', False)}

KORRELYASİYA VƏ PATTERN ANALİZİ:

1. ENTROPY + PE ANALİZİ:
   - Yüksək entropiya (>7.5) + PE fayl = packing/obfuscation → yüksək risk
   - Yüksək entropiya + şübhəli API-lər = yüksək ehtimal ki, malware

2. ARXİV + EXECUTABLE KOMBİNASİYASI:
   - Arxivdə .exe + ikiqat uzantı = təhlükəsi çox yüksək (90+)
   - Arxivdə .exe + şifrələnmiş = təhlükəsi yüksək (70+)
   - Arxivdə çoxlu executable = daha çox risk (hər bir +5-10 bal)

3. YARA + DİGƏR GÖSTƏRİCİLƏR:
   - YARA uyğunluğu + yüksək entropiya = çox yüksək risk (80+)
   - YARA + arxivdə executable = kritik risk (85+)
   - YARA + şübhəli API-lər = yüksək risk (75+)

4. NETWORK + BEHAVIORAL:
   - URL-lər + dinamik trace = network activity göstəricisi → orta-yüksək risk
   - Çoxlu URL + executable = yüksək risk (60+)

5. FAYL TİPİ KONTEXTİ:
   - .exe/.dll + yüksək entropiya = təhlükəli (70+)
   - .zip/.rar/.7z + içində executable = çox təhlükəli (60-90, sayından asılı)
   - .js/.ps1 + şübhəli pattern-lər = orta-yüksək risk (50-70)

BAL ARALIQLARI (məntiqli bölgü):

0-24: Çox aşağı risk - tamamilə təmiz fayl, heç bir göstərici yox
25-39: Aşağı risk - minimal şübhəli göstəricilər, lakin normal fayl ola bilər
40-54: Orta risk - bir neçə şübhəli amil var, diqqət lazımdır
55-69: Yüksək risk - çoxlu şübhəli amillər, yəqin ki malware
70-84: Çox yüksək risk - güclü təhlükə göstəriciləri, yüksək ehtimal ki, malware
85-100: Kritik risk - açıq-aşkar malware davranışı və pattern-ləri

MİNİMUM BAL QAYDALARI (kombinasiyalar üçün):
- Arxivdə executable varsa: minimum 55
- İkiqat uzantı varsa: minimum 65
- YARA uyğunluğu varsa: minimum 55
- YARA + executable: minimum 75
- Şifrələnmiş arxiv + executable: minimum 70
- YARA + yüksək entropiya (>7.5): minimum 80
- YARA + executable + yüksək entropiya: minimum 90

CAVAB FORMATI (JSON):
Aşağıdakı JSON formatında cavab ver:
{{"score": 0-100 arası tam ədəd, "reasoning": "Qısa izahat - nə görə bu bal verildi", "key_factors": ["əsas amil 1", "əsas amil 2", "əsas amil 3"]}}

ÖNƏMLİ QAYDALAR: 
- HƏR FAYL FƏRQLİDİR - bu faylın spesifik kombinasiyalarını analiz et
- Rule-based balı ({rule_score}) TƏKRAR ETMƏ - öz analizini apar
- Bu faylın spesifik xüsusiyyətlərinə əsasən bal ver: {file_ext} + entropiya {entropy:.2f} + kombinasiyalar
- Kombinasiyaları qiymətləndir - tək amil deyil, BU faylın konkret birləşmələri vacibdir
- Məntiqi və əsaslandırılmış, LƏKİ FƏRQLİ bal ver (rule-based-dan fərqli)
- BU faylın kontekstini nəzərə al (tip: {file_ext}, entropiya: {entropy:.2f}, YARA: {len(yara_matches)}, executable: {zip_info.get('contains_executables', False)})

YADDA SAXLA: Əgər eyni bal verirsənsə, səhv edirsən. Hər fayl unikaldır və fərqli kombinasiyalara malikdir.
BU FAYL ÜÇÜN UNIQUE ID: {unique_id} - bu faylın spesifik analizini apar.

İndi BU faylın spesifik xüsusiyyətlərinə əsasən analiz et və JSON formatında FƏRQLİ cavab ver:"""

        # Try to generate with current model, fallback to others if it fails
        response = None
        models_attempted = [model_name]
        last_error = None
        
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.7,  # Higher temperature for more diverse/varied responses
                    "top_p": 0.9,
                    "top_k": 40,
                    "max_output_tokens": 250,  # Allow for detailed JSON response
                }
            )
        except Exception as generate_error:
            last_error = generate_error
            error_msg = str(generate_error)
            
            # Check for quota errors - don't try other models if quota exceeded
            if "429" in error_msg or "quota" in error_msg.lower() or "exceeded" in error_msg.lower():
                logger.warning(f"⚠️  Gemini API quota exceeded. Falling back to rule-based scoring.")
                return static_analysis["static_score"]
            
            logger.warning(f"Model {model_name} failed to generate AI score: {error_msg[:200]}")
            
            # If model not found or v1beta issue, try other available models
            if "not found" in error_msg.lower() or "v1beta" in error_msg.lower():
                # Try all available models as fallbacks
                for fallback_model_name in models_to_try:
                    if fallback_model_name == model_name:
                        continue
                    try:
                        logger.info(f"Trying fallback model for AI scoring: {fallback_model_name}")
                        fallback_model = genai.GenerativeModel(model_name=fallback_model_name)
                        response = fallback_model.generate_content(
                            prompt,
                            generation_config={
                                "temperature": 0.7,
                                "top_p": 0.9,
                                "top_k": 40,
                                "max_output_tokens": 250,
                            }
                        )
                        logger.info(f"✅ Successfully generated AI score with fallback model: {fallback_model_name}")
                        break
                    except Exception as fallback_error:
                        error_msg_fallback = str(fallback_error)
                        # Check for quota errors in fallback too
                        if "429" in error_msg_fallback or "quota" in error_msg_fallback.lower() or "exceeded" in error_msg_fallback.lower():
                            logger.warning(f"⚠️  Gemini API quota exceeded for fallback model {fallback_model_name}. Using rule-based score.")
                            return static_analysis["static_score"]
                        logger.debug(f"Fallback model {fallback_model_name} also failed: {fallback_error}")
                        last_error = fallback_error
                        continue
        
        if response is None:
            error_msg_str = str(last_error) if last_error else "Unknown error"
            # Check for quota errors
            if "429" in error_msg_str or "quota" in error_msg_str.lower() or "exceeded" in error_msg_str.lower():
                logger.warning(f"⚠️  Gemini API quota exceeded for all models. Using rule-based score.")
                return static_analysis["static_score"]
            
            logger.error(f"❌ Could not generate AI score with any Gemini model. Tried: {', '.join(models_attempted)}. Last error: {error_msg_str[:200]}")
            return static_analysis["static_score"]
        
        # Extract score from response - handle blocked content and errors
        response_text = ""
        ai_score = None
        reasoning = None
        key_factors = []
        
        # Check if response was blocked or has issues
        try:
            # Check finish_reason and content availability
            if hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                    # Check if response was blocked or truncated
                    # finish_reason values: 1=STOP (ok), 2=MAX_TOKENS, 3=SAFETY, 4=RECITATION, etc.
                    if finish_reason != 1:  # Not STOP (normal completion)
                        reason_map = {2: "MAX_TOKENS (truncated)", 3: "SAFETY (blocked)", 4: "RECITATION (blocked)"}
                        reason = reason_map.get(finish_reason, f"finish_reason={finish_reason}")
                        logger.warning(f"⚠️  Gemini response blocked/incomplete: {reason}. Using rule-based score.")
                        return static_analysis["static_score"]
                    
                    # Check if candidate has content/parts
                    if not hasattr(candidate, 'content') or not candidate.content or not hasattr(candidate.content, 'parts'):
                        logger.warning("⚠️  Gemini response has no content parts. Using rule-based score.")
                        return static_analysis["static_score"]
            
            # Try to get response text safely
            try:
                response_text = response.text.strip() if hasattr(response, 'text') else ""
            except ValueError as text_error:
                # This happens when finish_reason != 1 and trying to access .text
                error_msg = str(text_error)
                if "finish_reason" in error_msg or "Part" in error_msg:
                    logger.warning(f"⚠️  Cannot access Gemini response text (finish_reason issue). Using rule-based score.")
                    return static_analysis["static_score"]
                raise
            
            if not response_text:
                logger.warning("⚠️  Empty response from Gemini. Using rule-based score.")
                return static_analysis["static_score"]
                
        except Exception as ve:
            # Handle any other errors when checking response
            error_msg = str(ve)
            if "finish_reason" in error_msg or "Part" in error_msg:
                logger.warning(f"⚠️  Gemini response error: {error_msg[:150]}. Using rule-based score.")
                return static_analysis["static_score"]
            # Re-raise if it's not a response parsing error
            raise
        
        # Try to parse JSON response first
        try:
            import json as json_lib
            # Try to find JSON in response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result = json_lib.loads(json_str)
                ai_score = result.get('score')
                reasoning = result.get('reasoning', '')
                key_factors = result.get('key_factors', [])
                
                if ai_score is not None:
                    ai_score = int(ai_score)
                    ai_score = max(0, min(100, ai_score))
                    logger.info(f"✅ Gemini AI score (JSON): {ai_score} | Reasoning: {reasoning[:80]} | Factors: {', '.join(key_factors[:3])}")
                    return ai_score
        except Exception as json_error:
            logger.debug(f"JSON parsing failed, trying fallback: {json_error}")
        
        # Fallback: Extract number from text
        try:
            # Remove any non-digit characters except for negative sign
            score_str = ''.join(c for c in response_text if c.isdigit())
            if score_str:
                ai_score = int(score_str)
                # If we got a very large number, try to find a number between 0-100
                if ai_score > 100:
                    # Try to find numbers in the text that are 0-100
                    import re
                    numbers = re.findall(r'\b([0-9]|[1-9][0-9]|100)\b', response_text)
                    if numbers:
                        ai_score = int(numbers[0])
                
                ai_score = max(0, min(100, ai_score))
                logger.info(f"✅ Gemini AI score (parsed): {ai_score} (from response: '{response_text[:100]}')")
                return ai_score
        except (ValueError, AttributeError):
            pass
        
        # If all parsing fails
        logger.warning(f"⚠️  Failed to parse Gemini score response: '{response_text[:200]}', using fallback")
        return static_analysis["static_score"]
            
    except ImportError:
        logger.warning("⚠️  google-generativeai not available, using fallback scoring")
        return static_analysis["static_score"]
    except Exception as e:
        logger.error(f"❌ Error calculating Gemini AI score: {type(e).__name__}: {e}, using fallback")
        # Log more details for debugging
        if hasattr(e, 'response') and hasattr(e.response, 'text'):
            logger.debug(f"Gemini API error response: {e.response.text[:200]}")
        # Fallback to rule-based scoring
        return static_analysis["static_score"]


def compute_final_risk(sample_path: Path, dyn_report_path: Path | None, password: Optional[str] = None) -> Dict[str, Any]:
    """
    Statik + dinamik nəticələri birləşdirir və yekun bal çıxarır.
    Uses Gemini AI directly for scoring with configurable weights.
    """
    from orchestrator.config import settings
    
    st = analyze_file_static(sample_path, password=password)
    dy = analyze_dynamic(dyn_report_path)

    # Log analysis results for debugging
    logger.info(f"Static analysis for {sample_path.name}: score={st['static_score']}, yara_matches={st.get('yara_matches', [])}, zip_info={st.get('zip_info', {})}")

    # AI-score from Gemini (calculated on-the-fly, no storage)
    rule_score = st["static_score"]
    ai_score = _calculate_gemini_ai_score(st, dy)
    
    logger.info(f"Scoring: rule_score={rule_score}, ai_score={ai_score}")

    # Aggregation with configurable weights (default: 0.6 * rule_score + 0.4 * ai_score)
    weights = settings.load_weights()
    final = round(weights["rule_score"] * rule_score + weights["ai_score"] * ai_score)

    # ENFORCE MINIMUM SCORES for highly suspicious indicators
    # If archive contains executables, minimum final score is 60
    zip_info = st.get("zip_info", {})
    if st.get("ext") in (".zip", ".rar", ".7z") and zip_info.get("contains_executables"):
        final = max(60, final)  # Minimum 60 for archives with executables
        logger.warning(f"Enforcing minimum score of 60 for archive with executables. Calculated score was {final}")
    
    # If YARA matches found, minimum final score is 70
    if len(st.get("yara_matches", [])) > 0:
        final = max(70, final)  # Minimum 70 if YARA matches
        logger.warning(f"Enforcing minimum score of 70 due to YARA matches. Calculated score was {final}")

    final = int(max(0, min(final, 100)))
    level = _risk_level(final)
    
    # Build explainability reasons
    reasons: List[str] = []
    if st["entropy"] > 7.0:
        reasons.append("High entropy content")
    if st["suspicious_strings"]["suspect_hits"] > 0:
        reasons.append("Suspicious code patterns in text (JS/PS1 style)")
    if st["suspicious_strings"]["url_count"] > 0:
        reasons.append("Embedded URLs detected")
    if st["zip_info"]["exe_like"] or st["zip_info"]["script_like"]:
        reasons.append("Archive contains executable/script files")
    if st["pe_info"].get("is_pe"):
        if st["pe_info"].get("imports_hits", 0) > 0:
            reasons.append("PE imports include suspicious APIs")
        if st["pe_info"].get("suspicious_sections", 0) > 0:
            reasons.append("PE has high-entropy sections")
    if dy["trace_score"] > 0:
        reasons.append("Dynamic trace contains risky behaviors")
    if len(st.get("yara_matches", [])) > 0:
        reasons.append(f"YARA rule matches: {', '.join(st['yara_matches'][:3])}")

    return {
        "static": st,
        "dynamic": dy,
        "rule_score": rule_score,
        "ai_score": ai_score,
        "final_score": final,
        "risk_level": level,
        "reasons": reasons,
    }
