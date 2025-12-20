# Orchestrator Service (FastAPI)

Endpoints are documented in `docs/api_contract.md`.

Quick start (local):

- Install deps: `pip install -r backend/requirements.txt`
- Run API: `uvicorn orchestrator.main:app --reload`

Environment (pydantic settings):

- `STORAGE_ROOT` default `C:\\zorbox_storage` (Windows) or `/data` in Docker
- `MAX_UPLOAD_MB` default 10
- `ALLOWLIST_FILE`, `BLOCKLIST_FILE` for URL downloader
- Sandbox toggles: `ENABLE_NATIVE_ENGINE`, `ENABLE_CUCKOO`, `CUCKOO_BASE_URL`, `ENABLE_CAPE`, `CAPE_BASE_URL`, `ENABLE_STRELKA`, `STRELKA_GATEWAY_URL`
- Exports: `ENABLE_PDF_EXPORT`, `ENABLE_STIX_EXPORT`

Notes:

- Archives: optional `password` can be sent on upload/analyze-url; currently used for bookkeeping and scoring (encrypted ZIP detection) without extraction.
- PDF export requires `reportlab`; if missing, a text fallback is produced.
