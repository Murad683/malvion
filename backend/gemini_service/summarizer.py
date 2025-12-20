
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import base64
import mimetypes

from orchestrator.config import settings

logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logger.warning("google-generativeai not installed. Gemini features disabled.")


def _format_analysis_for_gemini(analysis: Dict[str, Any], minimal: Dict[str, Any]) -> str:
    """
    Formats analysis data into a structured prompt for Gemini.
    """
    static = analysis.get("static", {})
    dynamic = analysis.get("dynamic", {})
    
    prompt = f"""You are a cybersecurity analyst expert. Analyze the following malware analysis results and provide a comprehensive, actionable summary.

FILE INFORMATION:
- Filename: {minimal.get('filename', 'Unknown')}
- SHA256: {minimal.get('sha256', 'N/A')}
- MIME Type: {minimal.get('mime', 'N/A')}
- Final Risk Score: {minimal.get('final_score', 0)}/100
- Risk Level: {minimal.get('risk_level', 'UNKNOWN')}

STATIC ANALYSIS RESULTS:
- File Extension: {static.get('ext', 'N/A')}
- Entropy: {static.get('entropy', 0)} (high entropy >7.0 suggests packing/obfuscation)
- Suspicious String Patterns Found: {static.get('suspicious_strings', {}).get('suspect_hits', 0)}
- URLs Detected: {static.get('suspicious_strings', {}).get('url_count', 0)}
- YARA Rule Matches: {', '.join(static.get('yara_matches', [])) if static.get('yara_matches') else 'None'}

PE FILE ANALYSIS:
- Is PE: {static.get('pe_info', {}).get('is_pe', False)}
- Suspicious API Imports: {static.get('pe_info', {}).get('imports_hits', 0)}
- High-Entropy Sections (packed): {static.get('pe_info', {}).get('suspicious_sections', 0)}

ARCHIVE ANALYSIS:
- ZIP Members: {static.get('zip_info', {}).get('members', 0)}
- Executable Files in Archive: {static.get('zip_info', {}).get('exe_like', 0)}
- Script Files in Archive: {static.get('zip_info', {}).get('script_like', 0)}
- Encrypted Files: {static.get('zip_info', {}).get('encrypted', 0)}

DYNAMIC ANALYSIS:
- Trace Score: {dynamic.get('trace_score', 0)}
- Dynamic Trace Available: {dynamic.get('rawTracePresent', False)}
- Trace Behavioral Indicators: {json.dumps(dynamic.get('trace_hits', {}), indent=2) if dynamic.get('trace_hits') else 'None'}

SCORING BREAKDOWN:
- Rule-based Score: {static.get('static_score', 0)}/100
- AI-based Score: {analysis.get('ai_score', 0)}/100
- Final Aggregated Score: {analysis.get('final_score', 0)}/100

Please provide a structured analysis summary in JSON format with the following sections:
1. "executive_summary" - 2-3 sentence overview for decision makers
2. "key_findings" - Array of 3-5 most critical findings
3. "threat_assessment" - Detailed threat description
4. "indicators_of_compromise" - Specific IOCs and suspicious artifacts
5. "recommendations" - Actionable security recommendations
6. "technical_details" - Technical explanation for security analysts

Format the response as valid JSON only, no markdown code blocks."""
    
    return prompt


def generate_summary(
    job_id: str,
    analysis_data: Optional[Dict[str, Any]] = None,
    minimal_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate an AI-powered analysis summary using Gemini.
    
    Args:
        job_id: Job identifier
        analysis_data: Full analysis.json data (if None, will be loaded)
        minimal_data: Minimal result.json data (if None, will be loaded)
    
    Returns:
        Dict with summary fields: executive_summary, key_findings, threat_assessment, etc.
    """
    if not GEMINI_AVAILABLE:
        return {
            "error": "Gemini API not available",
            "message": "Install google-generativeai package and set GEMINI_API_KEY"
        }
    
    if not settings.gemini_api_key:
        return {
            "error": "Gemini API key not configured",
            "message": "Set GEMINI_API_KEY environment variable"
        }
    
    try:
        # Load data if not provided
        job_dir = Path(settings.storage_root) / settings.jobs_dir / job_id
        if analysis_data is None:
            analysis_path = job_dir / "analysis.json"
            if analysis_path.exists():
                analysis_data = json.loads(analysis_path.read_text(encoding="utf-8"))
            else:
                return {"error": "Analysis data not found"}
        
        if minimal_data is None:
            minimal_path = job_dir / "result.json"
            if minimal_path.exists():
                minimal_data = json.loads(minimal_path.read_text(encoding="utf-8"))
            else:
                return {"error": "Result data not found"}
        
        # Initialize Gemini
        genai.configure(api_key=settings.gemini_api_key)
        
        # First, try to list available models to see what works
        available_models = []
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    model_id = m.name.replace('models/', '')
                    available_models.append(model_id)
            logger.info(f"Available Gemini models with generateContent: {available_models}")
        except Exception as list_error:
            logger.warning(f"Could not list models: {list_error}, will try common model names")
        
        # Normalize model name - handle different API versions
        model_name = settings.gemini_model
        if model_name.startswith("models/"):
            model_name = model_name.replace("models/", "")
        
        # Build list of models to try (prioritize available ones)
        models_to_try = [model_name]
        if available_models:
            # Add available models as fallbacks, but remove duplicates
            for avail in available_models:
                if avail not in models_to_try:
                    models_to_try.append(avail)
        else:
            # If we couldn't list models, try common fallbacks
            if "gemini-1.5-flash" in model_name or "gemini-1.5-pro" in model_name:
                models_to_try.extend(["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"])
            elif "gemini-pro" in model_name:
                models_to_try.extend(["gemini-1.5-flash", "gemini-1.5-pro"])
        
        # Try each model until one works
        model = None
        model_error = None
        for model_to_try in models_to_try:
            try:
                logger.debug(f"Trying Gemini model: {model_to_try}")
                model = genai.GenerativeModel(model_name=model_to_try)
                # Test if it actually works by checking if we can create it
                logger.info(f"✅ Successfully initialized Gemini model: {model_to_try}")
                break
            except Exception as e:
                error_msg = str(e)
                logger.debug(f"Model {model_to_try} failed: {error_msg}")
                model_error = e
                continue
        
        if model is None:
            raise Exception(f"Could not initialize any Gemini model. Tried: {', '.join(models_to_try)}. Last error: {model_error}")
        
        # Format prompt
        prompt = _format_analysis_for_gemini(analysis_data, minimal_data)
        
        # Generate response - with retry logic if model fails
        logger.info(f"Generating Gemini summary for job {job_id}")
        
        # Try to generate with current model, fallback to others if it fails
        response = None
        models_attempted = [model_name]
        last_error = None
        
        # First try with the model we selected
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,  # Lower temperature for more factual responses
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": 2048,
                }
            )
        except Exception as generate_error:
            last_error = generate_error
            error_msg = str(generate_error)
            logger.warning(f"Model {model_name} failed to generate content: {error_msg}")
            
            # If model not found or v1beta issue, try other available models
            if "not found" in error_msg.lower() or "v1beta" in error_msg.lower():
                # Try all available models as fallbacks
                for fallback_model_name in models_to_try:
                    if fallback_model_name == model_name:
                        continue  # Skip the one we already tried
                    try:
                        logger.info(f"Trying fallback model: {fallback_model_name}")
                        fallback_model = genai.GenerativeModel(model_name=fallback_model_name)
                        response = fallback_model.generate_content(
                            prompt,
                            generation_config={
                                "temperature": 0.3,
                                "top_p": 0.95,
                                "top_k": 40,
                                "max_output_tokens": 2048,
                            }
                        )
                        logger.info(f"✅ Successfully generated summary with fallback model: {fallback_model_name}")
                        break
                    except Exception as fallback_error:
                        logger.debug(f"Fallback model {fallback_model_name} also failed: {fallback_error}")
                        last_error = fallback_error
                        continue
        
        if response is None:
            raise Exception(f"Could not generate content with any Gemini model. Tried: {', '.join(models_attempted)}. Last error: {last_error}")
        
        # Parse JSON response
        response_text = response.text.strip()
        
        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        elif response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        summary_data = json.loads(response_text)
        
        # Add metadata
        summary_data["generated_by"] = "gemini-ai"
        summary_data["model"] = settings.gemini_model
        summary_data["job_id"] = job_id
        
        return summary_data
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini JSON response: {e}")
        logger.debug(f"Response text: {response_text[:500] if 'response_text' in locals() else 'N/A'}")
        return {
            "error": "Failed to parse AI response",
            "raw_response": response_text[:500] if 'response_text' in locals() else None,
            "fallback_summary": _generate_fallback_summary(analysis_data, minimal_data)
        }
    except Exception as e:
        logger.exception(f"Error generating Gemini summary: {e}")
        return {
            "error": str(e),
            "fallback_summary": _generate_fallback_summary(analysis_data, minimal_data)
        }


def _generate_fallback_summary(analysis: Dict[str, Any], minimal: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a basic summary when Gemini is unavailable.
    """
    static = analysis.get("static", {})
    dynamic = analysis.get("dynamic", {})
    risk_level = minimal.get("risk_level", "UNKNOWN")
    final_score = minimal.get("final_score", 0)
    
    findings = []
    if static.get("yara_matches"):
        findings.append(f"YARA rule matches detected: {', '.join(static['yara_matches'][:3])}")
    if static.get("pe_info", {}).get("is_pe") and static.get("pe_info", {}).get("imports_hits", 0) > 0:
        findings.append("Suspicious Windows API imports detected")
    if static.get("zip_info", {}).get("encrypted", 0) > 0:
        findings.append("Encrypted files found in archive")
    if dynamic.get("trace_score", 0) > 50:
        findings.append("Dynamic analysis detected high-risk behaviors")
    if static.get("entropy", 0) > 7.0:
        findings.append("High entropy detected - possible packing or obfuscation")
    
    if not findings:
        findings.append("No significant threats detected in automated analysis")
    
    recommendations = []
    if risk_level in ["HIGH", "CRITICAL"]:
        recommendations.append("Immediately isolate and contain this file")
        recommendations.append("Scan affected systems for IOCs")
        recommendations.append("Review network logs for suspicious connections")
    elif risk_level == "MEDIUM":
        recommendations.append("Review file in isolated environment")
        recommendations.append("Monitor for suspicious behavior")
    else:
        recommendations.append("File appears safe but monitor for unusual activity")
    
    return {
        "executive_summary": f"This file has been analyzed and assigned a risk score of {final_score}/100 ({risk_level} risk level). {'Multiple suspicious indicators were detected.' if final_score > 50 else 'Limited suspicious activity detected.'}",
        "key_findings": findings,
        "threat_assessment": f"Risk Level: {risk_level}. Static analysis score: {static.get('static_score', 0)}/100, AI analysis score: {analysis.get('ai_score', 0)}/100.",
        "indicators_of_compromise": {
            "yara_matches": static.get("yara_matches", []),
            "suspicious_urls": static.get("suspicious_strings", {}).get("urls", []),
            "pe_suspicious_apis": static.get("pe_info", {}).get("imports_hits", 0),
        },
        "recommendations": recommendations,
        "technical_details": f"File type: {static.get('ext', 'N/A')}, Entropy: {static.get('entropy', 0):.2f}, Dynamic trace score: {dynamic.get('trace_score', 0)}",
        "generated_by": "fallback",
        "note": "Gemini AI summary unavailable, using rule-based fallback"
    }


def analyze_file_with_gemini(file_path: Path, filename: str, analysis_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Send the actual file to Gemini AI for direct file analysis.
    This analyzes the file content itself, not just metadata.
    
    Args:
        file_path: Path to the file to analyze
        filename: Original filename
        analysis_context: Optional context from previous sandbox analysis
    
    Returns:
        Dict with file analysis results from Gemini
    """
    if not GEMINI_AVAILABLE:
        return {
            "error": "Gemini API not available",
            "message": "Install google-generativeai package"
        }
    
    if not settings.gemini_api_key:
        return {
            "error": "Gemini API key not configured",
            "message": "Set GEMINI_API_KEY environment variable"
        }
    
    try:
        genai.configure(api_key=settings.gemini_api_key)
        
        # List available models
        available_models = []
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    model_id = m.name.replace('models/', '')
                    available_models.append(model_id)
            logger.debug(f"Available models for file analysis: {available_models}")
        except Exception:
            pass
        
        # Normalize model name
        model_name = settings.gemini_model
        if model_name.startswith("models/"):
            model_name = model_name.replace("models/", "")
        
        # Build list of models to try
        models_to_try = [model_name]
        if available_models:
            for avail in available_models:
                if avail not in models_to_try:
                    models_to_try.append(avail)
        else:
            if "gemini-1.5" in model_name:
                models_to_try.extend(["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"])
            else:
                models_to_try.extend(["gemini-1.5-flash", "gemini-1.5-pro"])
        
        # Try each model
        model = None
        last_error = None
        for model_to_try in models_to_try:
            try:
                model = genai.GenerativeModel(model_name=model_to_try)
                logger.debug(f"✅ Using Gemini model for file analysis: {model_to_try}")
                break
            except Exception as e:
                last_error = e
                continue
        
        if model is None:
            raise Exception(f"Could not initialize Gemini model. Tried: {', '.join(models_to_try)}. Error: {last_error}")
        
        # Check file size (Gemini has limits - typically 20MB for most models)
        file_size = file_path.stat().st_size
        max_size = 20 * 1024 * 1024  # 20MB
        
        if file_size > max_size:
            logger.warning(f"File {filename} is too large ({file_size} bytes) for Gemini upload, using text-based analysis")
            # For large files, read a sample and analyze text content
            return _analyze_file_content_text(file_path, filename, model, analysis_context, models_to_try, model_name)
        
        # Determine MIME type - Gemini doesn't accept application/octet-stream
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if not mime_type:
            # Try to guess from extension
            ext = file_path.suffix.lower()
            mime_map = {
                '.txt': 'text/plain',
                '.pdf': 'application/pdf',
                '.doc': 'application/msword',
                '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                '.xls': 'application/vnd.ms-excel',
                '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                '.ppt': 'application/vnd.ms-powerpoint',
                '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                '.zip': 'application/zip',
                '.rar': 'application/x-rar-compressed',
                '.7z': 'application/x-7z-compressed',
                '.js': 'text/javascript',
                '.py': 'text/x-python',
                '.html': 'text/html',
                '.xml': 'application/xml',
                '.json': 'application/json',
            }
            mime_type = mime_map.get(ext)
        
        # If still no MIME type or it's binary/unsupported, use text-based analysis instead
        if not mime_type or mime_type == "application/octet-stream":
            logger.info(f"File {filename} has unsupported MIME type ({mime_type or 'unknown'}), using text-based analysis instead")
            return _analyze_file_content_text(file_path, filename, model, analysis_context, models_to_try, model_name)
        
        # Gemini supported MIME types check (common ones that work)
        supported_mimes = [
            'text/plain', 'text/html', 'text/javascript', 'text/x-python',
            'application/pdf', 'application/json', 'application/xml',
            'application/zip', 'application/vnd.openxmlformats-officedocument.*',
            'application/msword', 'application/vnd.ms-excel', 'application/vnd.ms-powerpoint'
        ]
        
        # For binary executables/archives that aren't in supported list, use text analysis
        if mime_type not in ['text/plain', 'text/html', 'text/javascript', 'text/x-python', 
                            'application/pdf', 'application/json', 'application/xml']:
            # Check if it's a ZIP that might work
            if not mime_type.startswith('application/zip') and not mime_type.startswith('application/vnd.openxmlformats'):
                logger.info(f"File {filename} MIME type {mime_type} may not be supported, using text-based analysis")
                return _analyze_file_content_text(file_path, filename, model, analysis_context, models_to_try, model_name)
        
        # Upload file to Gemini
        logger.info(f"Uploading file {filename} to Gemini for analysis (MIME: {mime_type})")
        try:
            uploaded_file = genai.upload_file(
                path=str(file_path),
                mime_type=mime_type
            )
        except Exception as upload_error:
            # If upload fails due to MIME type, fall back to text analysis
            if "MIME type" in str(upload_error) or "Unsupported" in str(upload_error):
                logger.warning(f"File upload failed due to MIME type: {upload_error}, using text-based analysis")
                return _analyze_file_content_text(file_path, filename, model, analysis_context, models_to_try, model_name)
            raise
        
        # Wait for file processing
        import time
        while uploaded_file.state.name == "PROCESSING":
            time.sleep(2)
            uploaded_file = genai.get_file(uploaded_file.name)
        
        if uploaded_file.state.name == "FAILED":
            raise Exception(f"File upload failed: {uploaded_file.error}")
        
        # Create analysis prompt
        context_str = ""
        if analysis_context:
            static = analysis_context.get("static", {})
            context_str = f"""
Previous analysis detected:
- File type: {static.get('ext', 'N/A')}
- Entropy: {static.get('entropy', 0)}
- Suspicious indicators: {static.get('suspicious_strings', {}).get('suspect_hits', 0)}
- YARA matches: {len(static.get('yara_matches', []))}
"""
        
        prompt = f"""You are a cybersecurity expert analyzing a potentially malicious file. Perform a deep analysis of this file and provide a comprehensive report.

{context_str}

Analyze this file for:
1. Malware indicators and suspicious patterns
2. Obfuscation techniques (encoding, packing, encryption)
3. Network indicators (URLs, IP addresses, C2 domains)
4. Behavioral indicators (file system, registry, network operations)
5. Code patterns that suggest malicious intent
6. Specific threat types (trojan, ransomware, backdoor, etc.)
7. MITRE ATT&CK techniques observed
8. Recommended risk level and justification

Provide your analysis in JSON format with the following structure:
{{
    "file_analysis": {{
        "threat_category": "category name",
        "confidence": "high/medium/low",
        "malware_family": "family name if identified",
        "obfuscation_detected": true/false,
        "obfuscation_methods": ["method1", "method2"],
        "network_indicators": ["url1", "ip1"],
        "behavioral_indicators": ["behavior1", "behavior2"],
        "mitre_techniques": ["T1234", "T5678"],
        "detailed_findings": "detailed analysis text",
        "recommendations": ["recommendation1", "recommendation2"]
    }},
    "risk_assessment": {{
        "risk_level": "LOW/MEDIUM/HIGH/CRITICAL",
        "risk_score": 0-100,
        "justification": "reasoning for the risk assessment"
    }}
}}

Format as valid JSON only, no markdown code blocks."""

        # Generate analysis with file - with retry logic
        logger.info(f"Requesting Gemini file analysis for {filename}")
        response = None
        last_gen_error = None
        
        try:
            response = model.generate_content(
                [uploaded_file, prompt],
                generation_config={
                    "temperature": 0.3,
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": 4096,
                }
            )
        except Exception as gen_error:
            last_gen_error = gen_error
            error_msg = str(gen_error)
            logger.warning(f"Model {model_name} failed during file analysis generation: {error_msg}")
            
            # Try fallback models if v1beta/not found error
            if "not found" in error_msg.lower() or "v1beta" in error_msg.lower():
                for fallback_name in models_to_try:
                    if fallback_name == model_name:
                        continue
                    try:
                        logger.info(f"Trying fallback model for file analysis: {fallback_name}")
                        fallback_model = genai.GenerativeModel(model_name=fallback_name)
                        response = fallback_model.generate_content(
                            [uploaded_file, prompt],
                            generation_config={
                                "temperature": 0.3,
                                "top_p": 0.95,
                                "top_k": 40,
                                "max_output_tokens": 4096,
                            }
                        )
                        logger.info(f"✅ File analysis succeeded with fallback: {fallback_name}")
                        break
                    except Exception:
                        continue
        
        if response is None:
            # Clean up uploaded file before raising error
            try:
                genai.delete_file(uploaded_file.name)
            except Exception:
                pass
            raise Exception(f"Could not generate file analysis. Error: {last_gen_error}")
        
        # Parse response
        response_text = response.text.strip()
        
        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        elif response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        analysis_result = json.loads(response_text)
        
        # Add metadata
        analysis_result["file_name"] = filename
        analysis_result["file_size"] = file_size
        analysis_result["analyzed_by"] = "gemini-ai"
        analysis_result["model"] = settings.gemini_model
        
        # Clean up uploaded file
        try:
            genai.delete_file(uploaded_file.name)
        except Exception:
            pass
        
        return analysis_result
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini file analysis JSON: {e}")
        return {
            "error": "Failed to parse AI response",
            "raw_response": response_text[:500] if 'response_text' in locals() else None
        }
    except Exception as e:
        logger.exception(f"Error analyzing file with Gemini: {e}")
        return {
            "error": str(e),
            "message": "File analysis failed, using fallback"
        }


def _analyze_file_content_text(file_path: Path, filename: str, model, analysis_context: Optional[Dict[str, Any]] = None, models_to_try: Optional[list] = None, model_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Fallback: Analyze file as text content when file is too large for upload.
    Reads first 100KB of file and analyzes it.
    """
    try:
        # Read file content (limit to 100KB for text analysis)
        max_read = 100 * 1024
        with open(file_path, "rb") as f:
            content_bytes = f.read(max_read)
        
        # Try to decode as text (if binary, will use base64)
        try:
            content_text = content_bytes.decode("utf-8", errors="ignore")
            content_repr = content_text[:5000]  # Limit text length
        except Exception:
            # Binary file - encode as base64 for analysis
            content_b64 = base64.b64encode(content_bytes[:5000]).decode("utf-8")
            content_repr = f"[Base64 encoded binary content, first 5000 bytes]: {content_b64}"
        
        prompt = f"""Analyze this file content snippet from a cybersecurity perspective:

Filename: {filename}
Content (first portion):
{content_repr}

{('Previous analysis detected suspicious indicators.' if analysis_context else '')}

Provide a brief JSON analysis with threat indicators, risk assessment, and recommendations."""

        # Try generation with retry logic
        response = None
        last_error = None
        
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,
                    "max_output_tokens": 2048,
                }
            )
        except Exception as gen_error:
            last_error = gen_error
            error_msg = str(gen_error)
            logger.warning(f"Model failed during text content analysis: {error_msg}")
            
            # Try fallback models if available
            if models_to_try and ("not found" in error_msg.lower() or "v1beta" in error_msg.lower()):
                for fallback_name in models_to_try:
                    if model_name and fallback_name == model_name:
                        continue
                    try:
                        logger.info(f"Trying fallback model for text analysis: {fallback_name}")
                        fallback_model = genai.GenerativeModel(model_name=fallback_name)
                        response = fallback_model.generate_content(
                            prompt,
                            generation_config={
                                "temperature": 0.3,
                                "max_output_tokens": 2048,
                            }
                        )
                        logger.info(f"✅ Text analysis succeeded with fallback: {fallback_name}")
                        break
                    except Exception:
                        continue
        
        if response is None:
            raise Exception(f"Could not generate text analysis. Error: {last_error}")
        
        response_text = response.text.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        elif response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        
        result = json.loads(response_text)
        result["note"] = "Large file - analyzed text content only"
        return result
        
    except Exception as e:
        logger.error(f"Text-based analysis failed: {e}")
        return {"error": str(e)}


def ensure_gemini_summary(job_id: str) -> Dict[str, Any]:
    """
    Get or generate Gemini summary for a job.
    Caches the result in a JSON file.
    """
    job_dir = Path(settings.storage_root) / settings.jobs_dir / job_id
    summary_path = job_dir / "gemini_summary.json"
    
    # Return cached if exists
    if summary_path.exists():
        try:
            return json.loads(summary_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning(f"Failed to load cached summary: {e}")
    
    # Generate new summary
    summary = generate_summary(job_id)
    
    # Cache it
    try:
        summary_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    except Exception as e:
        logger.warning(f"Failed to cache summary: {e}")
    
    return summary

