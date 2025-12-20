# Gemini API Integration Status

## ✅ Integration Overview

The backend uses Gemini AI in **three critical places**:

1. **AI Scoring** (`risk_engine.py`): Calculates AI-based risk scores (0-100) that combine with rule-based scores
2. **File Analysis** (`gemini_service/summarizer.py`): Direct file upload and analysis for deep inspection
3. **Summary Generation** (`gemini_service/summarizer.py`): Human-readable analysis summaries

## 🔍 How to Verify Gemini is Working

### Method 1: Health Check Endpoint (Recommended)

After starting the backend, check:
```bash
curl http://localhost:8000/api/health
```

You should see:
```json
{
  "status": "ok",
  "gemini": {
    "package_installed": true,
    "api_key_configured": true,
    "model": "gemini-1.5-flash",
    "summary_enabled": true,
    "status": "configured",
    "api_key_prefix": "AIzaSyA..."
  }
}
```

**Status values:**
- `"configured"` - ✅ Working correctly
- `"not_configured"` - ⚠️ GEMINI_API_KEY not set
- `"package_not_installed"` - ❌ google-generativeai not installed
- `"error"` - ❌ Configuration error (check error message)

### Method 2: Diagnostic Script

Run the diagnostic script:
```bash
cd backend
python check_gemini.py
```

This will check:
- ✅ Package installation
- ✅ Environment variable
- ✅ .env file
- ✅ Settings loading
- ✅ API connection

### Method 3: Startup Logs

When starting the backend, you should see:
```
✅ Gemini AI configured: model=AIzaSyA..., enabled=True
```

If you see warnings instead:
- `⚠️ Gemini AI package installed but GEMINI_API_KEY not set` - Add API key to .env
- `⚠️ google-generativeai package not installed` - Run: `pip install google-generativeai`

### Method 4: Analysis Logs

During file analysis, check backend logs for:
```
✅ Gemini AI score calculated: 75 (from response: '75')
```

If Gemini fails, you'll see:
```
⚠️ Gemini API key not configured, falling back to rule-based scoring
```
or
```
❌ Error calculating Gemini AI score: ...
```

## 🔧 Configuration Checklist

- [ ] `google-generativeai` package installed (`pip install google-generativeai`)
- [ ] `.env` file exists in `backend/` directory
- [ ] `GEMINI_API_KEY` set in `.env` file
- [ ] API key is valid (get from https://makersuite.google.com/app/apikey)
- [ ] Backend restarted after adding `.env` file

## 📊 How Gemini is Used

### 1. AI Scoring (`_calculate_gemini_ai_score`)

**Location:** `backend/risk_engine.py:482`

**When:** Called during every file analysis to compute AI-based risk score

**Process:**
1. Checks if `GEMINI_API_KEY` is configured
2. Formats static/dynamic analysis data into prompt
3. Calls Gemini API with scoring guidelines
4. Parses integer score (0-100) from response
5. Falls back to rule-based score if API fails

**Fallback:** If Gemini fails, uses `static_score` (rule-based)

**Logging:**
- ✅ Success: `"✅ Gemini AI score calculated: {score}"`
- ⚠️ Missing key: `"⚠️ Gemini API key not configured, falling back..."`
- ❌ Error: `"❌ Error calculating Gemini AI score: {error}"`

### 2. File Analysis (`analyze_file_with_gemini`)

**Location:** `backend/gemini_service/summarizer.py:237`

**When:** Called after sandbox analysis if `enable_gemini_summary=True`

**Process:**
1. Uploads actual file to Gemini (up to 20MB)
2. Gets AI analysis of file content
3. Returns detailed findings

**Fallback:** If file too large or upload fails, analyzes text content instead

### 3. Summary Generation (`ensure_gemini_summary`)

**Location:** `backend/gemini_service/summarizer.py:99`

**When:** Called after analysis completes to generate human-readable summary

**Process:**
1. Formats analysis JSON into prompt
2. Calls Gemini to generate summary
3. Parses JSON response with structured summary
4. Caches result to avoid redundant calls

**Fallback:** Returns basic rule-based summary if Gemini unavailable

## 🐛 Troubleshooting

### Problem: AI score always equals rule score

**Symptoms:** `ai_score` equals `rule_score` in analysis results

**Possible causes:**
1. **GEMINI_API_KEY not set** - Check `.env` file
2. **API key invalid** - Verify at https://makersuite.google.com/app/apikey
3. **Network issues** - Check internet connection
4. **API quota exceeded** - Check Google AI Studio quota

**Solution:**
```bash
# 1. Check health endpoint
curl http://localhost:8000/api/health

# 2. Run diagnostic script
python backend/check_gemini.py

# 3. Check backend logs for error messages
```

### Problem: Gemini summary not generated

**Symptoms:** No `gemini_summary.json` in job results

**Check:**
1. `enable_gemini_summary=True` in settings
2. `GEMINI_API_KEY` is set
3. Backend logs for errors

**Solution:**
- Check `/api/health` endpoint for Gemini status
- Review logs for "Gemini summary generation failed" messages

### Problem: "google-generativeai not available"

**Solution:**
```bash
pip install google-generativeai
```

Verify:
```python
python -c "import google.generativeai; print('OK')"
```

## 📈 Performance Notes

- **AI Scoring:** ~1-3 seconds per file (depends on model and network)
- **File Analysis:** ~5-30 seconds (depends on file size)
- **Summary Generation:** ~2-5 seconds per job

All Gemini operations are **non-blocking** - if they fail, the job still completes with rule-based analysis.

## 🎯 Current Status

Based on code review, Gemini integration is:
- ✅ **Properly implemented** with error handling
- ✅ **Correctly configured** via settings
- ✅ **Well-logged** for debugging
- ✅ **Has graceful fallbacks** if API unavailable

**To verify it's actually working:**
1. Check `/api/health` endpoint
2. Run `python backend/check_gemini.py`
3. Upload a test file and check logs for Gemini API calls
4. Verify `ai_score` differs from `rule_score` in results

