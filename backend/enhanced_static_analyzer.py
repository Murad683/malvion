"""
Enhanced static analysis tools integration.
Provides support for Office files, PDFs, JavaScript, and additional archive formats.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


def analyze_office_file(file_path: Path, password: Optional[str] = None) -> Dict[str, Any]:
    """
    Analyze Office files (DOCX, XLSX, PPTX, DOCM, XLSM, PPTM) for macros and suspicious content.
    Uses oletools for OLE file analysis.
    """
    result = {
        "has_macros": False,
        "macro_count": 0,
        "suspicious_macros": False,
        "vba_code": [],
        "ole_streams": [],
        "extracted_strings": [],
    }
    
    ext = file_path.suffix.lower()
    if ext not in (".doc", ".docm", ".xls", ".xlsm", ".ppt", ".pptm", ".docx", ".xlsx", ".pptx"):
        return result
    
    # Try oletools for OLE-based files
    try:
        from oletools.olevba import VBA_Parser
        from oletools import olefile
        
        # Check if it's an OLE file
        if olefile.isOleFile(str(file_path)):
            parser = VBA_Parser(str(file_path))
            if parser.detect_vba_macros():
                result["has_macros"] = True
                result["macro_count"] = len(parser.vba_modules) if parser.vba_modules else 0
                
                # Check for suspicious keywords
                suspicious_keywords = [
                    "shell", "execute", "wscript", "createobject",
                    "getobject", "run", "eval", "exec", "download",
                    "http", "ftp", "powershell", "cmd", "regwrite"
                ]
                
                for module_path, stream_path, vba_filename, vba_code in parser.extract_macros():
                    result["vba_code"].append({
                        "module": vba_filename,
                        "code_length": len(vba_code) if vba_code else 0,
                    })
                    
                    if vba_code:
                        vba_lower = vba_code.lower()
                        for keyword in suspicious_keywords:
                            if keyword in vba_lower:
                                result["suspicious_macros"] = True
                                break
                
                # Extract strings from VBA
                if parser.vba_modules:
                    for module_path, stream_path, vba_filename, vba_code in parser.extract_macros():
                        if vba_code:
                            # Simple string extraction (improve as needed)
                            import re
                            strings = re.findall(r'["\']([^"\']+)["\']', vba_code)
                            result["extracted_strings"].extend(strings[:20])  # Limit to 20 strings
                
                parser.close()
                
    except ImportError:
        logger.debug("oletools not available, skipping Office macro analysis")
    except Exception as e:
        logger.warning(f"Error analyzing Office file: {e}")
    
    return result


def analyze_pdf_file(file_path: Path) -> Dict[str, Any]:
    """
    Analyze PDF files for suspicious content, JavaScript, embedded objects, etc.
    """
    result = {
        "has_javascript": False,
        "js_count": 0,
        "has_embedded_files": False,
        "page_count": 0,
        "suspicious_objects": [],
        "metadata": {},
    }
    
    if file_path.suffix.lower() != ".pdf":
        return result
    
    try:
        from pdfminer.high_level import extract_text
        from pdfminer.pdfparser import PDFParser
        from pdfminer.pdfdocument import PDFDocument
        
        # Try to extract metadata
        with open(file_path, "rb") as f:
            parser = PDFParser(f)
            document = PDFDocument(parser)
            
            if document.info:
                result["metadata"] = {
                    str(k): str(v) for k, v in document.info[0].items()
                }
            
            # Check for JavaScript
            if "/JavaScript" in str(document.catalog) if hasattr(document, "catalog") else "":
                result["has_javascript"] = True
            
            # Count pages (basic)
            try:
                page_count = len(list(document.get_pages()))
                result["page_count"] = page_count
            except Exception:
                pass
            
    except ImportError:
        logger.debug("pdfminer not available, skipping PDF analysis")
    except Exception as e:
        logger.warning(f"Error analyzing PDF: {e}")
    
    # Try pdfid for additional analysis
    try:
        import subprocess
        result_id = subprocess.run(
            ["pdfid.py", str(file_path)],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result_id.returncode == 0:
            # Parse pdfid output (simplified)
            output = result_id.stdout
            if "/JavaScript" in output:
                result["has_javascript"] = True
                result["js_count"] = output.count("/JavaScript")
    except Exception:
        pass  # pdfid not available or failed
    
    return result


def analyze_javascript_file(file_path: Path) -> Dict[str, Any]:
    """
    Analyze JavaScript files for obfuscation and suspicious patterns.
    Uses jsbeautifier to deobfuscate and analyze.
    """
    result = {
        "is_obfuscated": False,
        "beautified_length": 0,
        "obfuscation_ratio": 0.0,
        "suspicious_functions": [],
    }
    
    if file_path.suffix.lower() != ".js":
        return result
    
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        original_length = len(content)
        
        # Try to beautify
        try:
            import jsbeautifier
            opts = jsbeautifier.default_options()
            opts.indent_size = 2
            beautified = jsbeautifier.beautify(content, opts)
            
            if beautified:
                result["beautified_length"] = len(beautified)
                # Calculate obfuscation ratio (if beautified is much longer, likely minified but not obfuscated)
                # If beautified is similar length but very dense, might be obfuscated
                if original_length > 0:
                    ratio = result["beautified_length"] / original_length
                    result["obfuscation_ratio"] = ratio
                    # Heuristic: if ratio is very low (< 0.5), might be highly obfuscated
                    if ratio < 0.5 and original_length > 100:
                        result["is_obfuscated"] = True
        except ImportError:
            logger.debug("jsbeautifier not available")
        
        # Check for suspicious function patterns
        suspicious_patterns = [
            "eval(", "Function(", "atob(", "btoa(", "unescape(",
            "String.fromCharCode", "document.write", "XMLHttpRequest",
            "fetch(", "WebSocket(", "ActiveXObject"
        ]
        
        content_lower = content.lower()
        for pattern in suspicious_patterns:
            if pattern.lower() in content_lower:
                result["suspicious_functions"].append(pattern)
        
    except Exception as e:
        logger.warning(f"Error analyzing JavaScript: {e}")
    
    return result


def extract_from_7z(file_path: Path, password: Optional[str] = None) -> Dict[str, Any]:
    """Extract metadata from 7z archives."""
    result = {
        "members": 0,
        "exe_like": 0,
        "script_like": 0,
        "encrypted": False,
        "file_list": [],
    }
    
    if file_path.suffix.lower() != ".7z":
        return result
    
    try:
        import py7zr
        with py7zr.SevenZipFile(file_path, mode='r', password=password) as archive:
            files = archive.getnames()
            result["members"] = len(files)
            result["file_list"] = files[:50]  # Limit to first 50 files
            
            for fname in files:
                fname_lower = fname.lower()
                if fname_lower.endswith((".exe", ".dll", ".scr")):
                    result["exe_like"] += 1
                if fname_lower.endswith((".js", ".ps1", ".vbs", ".bat", ".cmd")):
                    result["script_like"] += 1
            
            # Check if archive is encrypted
            try:
                info = archive.getnames()
                # If we can get names without password but read fails, it's encrypted
                if password:
                    result["encrypted"] = False  # Password provided
                else:
                    # Try to read first file without password to check encryption
                    pass  # py7zr will raise exception if encrypted
            except Exception:
                if not password:
                    result["encrypted"] = True
                    
    except ImportError:
        logger.debug("py7zr not available, skipping 7z analysis")
    except Exception as e:
        logger.debug(f"Error analyzing 7z archive: {e}")
        if "password" in str(e).lower() or "encrypted" in str(e).lower():
            result["encrypted"] = True
    
    return result


def extract_from_rar(file_path: Path, password: Optional[str] = None) -> Dict[str, Any]:
    """Extract metadata from RAR archives."""
    result = {
        "members": 0,
        "exe_like": 0,
        "script_like": 0,
        "encrypted": False,
        "file_list": [],
    }
    
    if file_path.suffix.lower() not in (".rar", ".r00"):
        return result
    
    try:
        import rarfile
        rf = rarfile.RarFile(file_path)
        result["encrypted"] = rf.needs_password()
        
        file_list = rf.namelist()
        result["members"] = len(file_list)
        result["file_list"] = file_list[:50]  # Limit to first 50 files
        
        for fname in file_list:
            fname_lower = fname.lower()
            if fname_lower.endswith((".exe", ".dll", ".scr")):
                result["exe_like"] += 1
            if fname_lower.endswith((".js", ".ps1", ".vbs", ".bat", ".cmd")):
                result["script_like"] += 1
                
        rf.close()
    except ImportError:
        logger.debug("rarfile not available, skipping RAR analysis")
    except Exception as e:
        logger.debug(f"Error analyzing RAR archive: {e}")
    
    return result

