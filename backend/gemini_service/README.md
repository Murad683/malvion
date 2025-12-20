# Gemini AI Service

AI-powered analysis summary generation using Google's Gemini API.

## Features

- **Intelligent Summaries**: Converts technical analysis data into human-readable, actionable insights
- **Multiple Formats**: JSON and PDF export options
- **Caching**: Summaries are cached to avoid redundant API calls
- **Graceful Fallback**: Falls back to rule-based summaries if Gemini is unavailable

## Configuration

Set the following environment variable:

```bash
export GEMINI_API_KEY="your-api-key-here"
```

Or configure in `orchestrator/config.py`:

```python
gemini_api_key: str | None = Field(default=None, validation_alias="GEMINI_API_KEY")
gemini_model: str = Field(default="gemini-1.5-flash")  # or "gemini-1.5-pro", "gemini-pro"
enable_gemini_summary: bool = Field(default=True)
```

## API Endpoints

### Get Summary (JSON)
```
GET /api/results/{job_id}/gemini-summary
```
Returns the AI-generated summary as JSON.

### Download Summary (JSON File)
```
GET /api/results/{job_id}/gemini-summary.json
```
Downloads the summary as a JSON file.

### Download Summary (PDF)
```
GET /api/results/{job_id}/gemini-summary.pdf
```
Downloads a formatted PDF report with the AI summary.

## Summary Structure

The generated summary includes:

- **executive_summary**: 2-3 sentence overview for decision makers
- **key_findings**: Array of 3-5 most critical findings
- **threat_assessment**: Detailed threat description
- **indicators_of_compromise**: Specific IOCs and suspicious artifacts
- **recommendations**: Actionable security recommendations
- **technical_details**: Technical explanation for security analysts

## Automatic Generation

If `enable_gemini_summary` is enabled and `gemini_api_key` is set, summaries are automatically generated after analysis completes. If generation fails, the job still succeeds (non-blocking).

## Usage Example

```python
from gemini_service.summarizer import ensure_gemini_summary

# Generate or retrieve cached summary
summary = ensure_gemini_summary(job_id)
print(summary["executive_summary"])
```

## Requirements

- `google-generativeai>=0.8.3`
- Valid Gemini API key from Google AI Studio

