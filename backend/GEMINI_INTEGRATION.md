# Gemini AI Integration - Implementation Summary

## Overview

Gemini AI API has been successfully integrated into the Zorbox Sandbox system to generate intelligent, human-readable analysis summaries from technical malware analysis results.

## What Was Implemented

### 1. Gemini Service Module (`gemini_service/summarizer.py`)
   - **AI Summary Generation**: Uses Google's Gemini API to convert technical analysis data into actionable insights
   - **Structured Output**: Generates summaries with:
     - Executive Summary
     - Key Findings
     - Threat Assessment
     - Indicators of Compromise (IOCs)
     - Security Recommendations
     - Technical Details
   - **Caching**: Summaries are cached to avoid redundant API calls
   - **Graceful Fallback**: If Gemini API is unavailable, falls back to rule-based summaries

### 2. API Endpoints
   - `GET /api/results/{job_id}/gemini-summary` - Get summary as JSON
   - `GET /api/results/{job_id}/gemini-summary.json` - Download summary as JSON file
   - `GET /api/results/{job_id}/gemini-summary.pdf` - Download formatted PDF report

### 3. Configuration
   - Added `gemini_api_key` setting (reads from `GEMINI_API_KEY` environment variable)
   - Added `gemini_model` setting (default: `gemini-1.5-flash`)
   - Added `enable_gemini_summary` toggle (default: `True`)

### 4. Automatic Generation
   - Summaries are automatically generated after analysis completes (if enabled and API key is configured)
   - Non-blocking: If Gemini fails, the job still succeeds

### 5. PDF Export
   - Professional PDF reports with AI-generated summaries
   - Includes all summary sections in a formatted, readable layout

## Setup Instructions

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

This installs `google-generativeai==0.8.3`

### 2. Get Gemini API Key
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Copy the API key

### 3. Configure Environment
Set the environment variable:

**Windows (PowerShell):**
```powershell
$env:GEMINI_API_KEY="your-api-key-here"
```

**Linux/Mac:**
```bash
export GEMINI_API_KEY="your-api-key-here"
```

**Or create a `.env` file in the backend directory:**

**IMPORTANT:** `.env` files use `KEY=value` format - do NOT use `export` keyword (that's only for shell scripts).

Correct `.env` format:
```
GEMINI_API_KEY="your-api-key-here"
```

Or without quotes (if no special characters):
```
GEMINI_API_KEY=your-api-key-here
```

**Common mistake:** Don't write `export GEMINI_API_KEY="..."` in `.env` files - that's shell syntax, not `.env` syntax!

### 4. Start the Server
```bash
uvicorn orchestrator.main:app --reload
```

## Usage Examples

### Get Summary via API
```bash
# Get JSON summary
curl http://localhost:8000/api/results/{job_id}/gemini-summary

# Download JSON file
curl -O http://localhost:8000/api/results/{job_id}/gemini-summary.json

# Download PDF report
curl -O http://localhost:8000/api/results/{job_id}/gemini-summary.pdf
```

### Use in Code
```python
from gemini_service.summarizer import ensure_gemini_summary

summary = ensure_gemini_summary(job_id)
print(summary["executive_summary"])
print(summary["key_findings"])
print(summary["recommendations"])
```

## Summary Structure

The generated summary includes:

```json
{
  "executive_summary": "2-3 sentence overview...",
  "key_findings": [
    "Finding 1",
    "Finding 2",
    ...
  ],
  "threat_assessment": "Detailed threat description...",
  "indicators_of_compromise": {
    "yara_matches": [...],
    "suspicious_urls": [...],
    "pe_suspicious_apis": ...
  },
  "recommendations": [
    "Recommendation 1",
    "Recommendation 2",
    ...
  ],
  "technical_details": "Technical explanation...",
  "generated_by": "gemini-ai",
  "model": "gemini-1.5-flash",
  "job_id": "..."
}
```

## Features

✅ **Intelligent Analysis**: AI interprets technical data and provides contextual insights  
✅ **Multiple Formats**: JSON and PDF export options  
✅ **Caching**: Summaries cached to avoid redundant API calls  
✅ **Error Handling**: Graceful fallback if API is unavailable  
✅ **Non-Blocking**: Summary generation doesn't block job completion  
✅ **Configurable**: Can be enabled/disabled via settings  

## Model Options

The following Gemini models are supported:
- `gemini-1.5-flash` (default) - Fast and cost-effective
- `gemini-1.5-pro` - More powerful, better for complex analysis
- `gemini-pro` - Legacy model

Change via `GEMINI_MODEL` environment variable or `config.py`.

## Notes

- API calls are made to Google's Gemini API (internet connection required)
- Rate limits apply based on your Google AI Studio quota
- The `gemini-1.5-flash` model is recommended for balance of speed and quality
- Summaries are generated on-demand or automatically after analysis
- If the API key is not set, endpoints will return an error or fallback summary

## Files Modified/Created

- ✅ `backend/gemini_service/__init__.py` - New module
- ✅ `backend/gemini_service/summarizer.py` - Core AI service
- ✅ `backend/gemini_service/README.md` - Service documentation
- ✅ `backend/reporter_service/exporters.py` - Added PDF export function
- ✅ `backend/orchestrator/config.py` - Added Gemini settings
- ✅ `backend/orchestrator/main.py` - Added API endpoints and auto-generation
- ✅ `backend/requirements.txt` - Added google-generativeai package

## Testing

To test the integration:

1. Upload a file or analyze a URL via the API
2. Wait for analysis to complete
3. Request the Gemini summary:
   ```bash
   curl http://localhost:8000/api/results/{job_id}/gemini-summary
   ```
4. Or download the PDF:
   ```bash
   curl -O http://localhost:8000/api/results/{job_id}/gemini-summary.pdf
   ```

The summary will be automatically generated if `enable_gemini_summary` is `True` and `GEMINI_API_KEY` is set.

