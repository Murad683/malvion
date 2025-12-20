# API Contract (MVP)

- POST `/api/upload`
  - Multipart form: `file` (required), `password` (optional, archive password)
  - Response: `{ job_id, status }`

- POST `/api/analyze-url`
  - JSON: `{ url: string, password?: string }`
  - Response: `{ job_id, status }`

- GET `/api/jobs/{job_id}`
  - Response: `{ job_id, filename, mime, size, status, final_score, risk_level, error_message }`

- GET `/api/results/{job_id}.json`
  - Minimal result JSON for UI (filename, sha256, mime, final_score, risk_level)

- GET `/api/results/{job_id}.pdf`
  - Returns PDF report if `REPORTLAB` present and PDF export enabled; otherwise a text fallback

- GET `/api/results/{job_id}.stix`
  - Returns STIX 2.1 bundle JSON containing file hash and extracted URLs (if any)

Notes:
- Max upload size configurable via `MAX_UPLOAD_MB` (env).
- URL downloads respect allowlist/blocklist; SSRF-safe and size-capped.
