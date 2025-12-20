# 🧰 Zorbox Sandbox DevSec - Live Demo: https://malvion.netlify.app/

**Advanced Threat Analysis Platform for Malicious File and URL Analysis**

Zorbox Sandbox DevSec is a comprehensive security analysis platform designed to analyze files and URLs for malicious behavior. It integrates static and dynamic analysis, threat intelligence, AI-driven scoring (using Google Gemini AI), and provides detailed, human-readable reports.

## 🎯 Features

### Core Functionalities

- **📤 File & URL Submission**
  - Upload files up to 10MB for analysis
  - Submit URLs for automatic download and analysis
  - Support for password-protected archives (ZIP, 7Z, RAR)

- **🔍 Comprehensive Analysis**
  - **Static Analysis**: PE file inspection, Office macro detection, PDF analysis, JavaScript deobfuscation, YARA rule matching
  - **Dynamic Analysis**: Behavioral sandbox analysis with syscall tracing
  - **Threat Intelligence**: Integration with VirusTotal and local TI feeds
  - **AI-Powered Analysis**: Google Gemini AI for intelligent threat assessment

- **📊 Risk Scoring**
  - Rule-based scoring with configurable weights
  - AI-powered scoring using Gemini
  - Transparent explainability for all risk factors
  - Final risk level: LOW / MEDIUM / HIGH / CRITICAL

- **📄 Reporting**
  - JSON, PDF, and STIX 2.1 formatted reports
  - AI-generated human-readable summaries
  - Interactive web UI with visualizations
  - Downloadable reports in multiple formats

- **🔄 Feedback Loop**
  - Mark false positives
  - Request re-analysis
  - Audit trail of all actions

- **👤 Admin Features**
  - Configurable risk aggregation weights
  - Comprehensive audit logging
  - Admin dashboard for system management

## 📦 Sandbox Integration

The platform supports multiple sandbox engines for comprehensive analysis:

### Currently Integrated:
- ✅ **Native Engine** - Firejail + strace based dynamic analysis (working)
- 🔧 **Cuckoo Sandbox** - Adapter ready, needs installation
- 🔧 **CAPEv2** - Adapter ready, needs installation
- 🔧 **Strelka** - Adapter ready, needs installation

### Setup Instructions:
See **[SANDBOX_INTEGRATION.md](./SANDBOX_INTEGRATION.md)** for detailed setup guide, or **[SANDBOX_SETUP_QUICKSTART.md](./SANDBOX_SETUP_QUICKSTART.md)** for quick start.

### Configuration:
All sandboxes are configured via `.env` file:
```env
ENABLE_NATIVE_ENGINE=true
ENABLE_CUCKOO=false
ENABLE_CAPE=false
ENABLE_STRELKA=false

CUCKOO_BASE_URL=http://localhost:8090
CAPE_BASE_URL=http://127.0.0.1:5000
STRELKA_GATEWAY_URL=http://localhost:57314
```

## 🏗️ Architecture

```
zorbox-sandbox-devsec/
├── backend/                 # FastAPI backend
│   ├── orchestrator/       # Main API and orchestration
│   ├── static_analyzer/    # Static analysis modules
│   ├── sandbox_integration/# Dynamic analysis adapters
│   ├── threat_intelligence/# TI enrichment
│   ├── gemini_service/     # AI integration
│   ├── reporter_service/   # Report generation
│   └── audit_service.py    # Audit logging
├── frontend/               # React frontend (TypeScript)
├── yara-rules/            # YARA detection rules
└── docs/                  # Documentation
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+ (recommended: 3.11+)
- Node.js 18+ (for frontend)
- Windows, Linux, or macOS

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd zorbox-sandbox-devsec
   ```

2. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```

3. **Configure Environment**
   ```bash
   cd backend
   cp .env.example .env
   # Edit .env and add your GEMINI_API_KEY and ADMIN_TOKEN
   ```
   
   **Required Settings:**
   - `GEMINI_API_KEY` - Get from https://makersuite.google.com/app/apikey
   - `ADMIN_TOKEN` - Generate a secure random token (see `backend/ENV_SETUP.md`)
   
   See `backend/ENV_SETUP.md` for detailed setup instructions.

4. **Start Backend**
   ```bash
   # From backend directory
   uvicorn orchestrator.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Frontend Setup** (Optional)
   ```bash
   cd frontend
   npm install
   npm run dev -- --host --port 5173
   ```

### Docker Deployment

```bash
docker-compose up --build
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the `backend/` directory. See `.env.example` for all available options.

**Required:**
- `GEMINI_API_KEY` - Your Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))

**Recommended:**
- `ADMIN_TOKEN` - Random token for admin API access
- `VIRUSTOTAL_API_KEY` - Optional, for threat intelligence enrichment

### File Storage

Files are stored in `STORAGE_ROOT` (default: `C:\Users\User\Documents\zorbox_storage` on Windows). The structure:
```
storage_root/
├── jobs/           # Analysis jobs (one folder per job)
├── tmp/            # Temporary uploads
├── audit_logs/     # Audit trail logs
└── weights/        # Risk aggregation weights
```

## 📡 API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### Interactive API Docs
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Key Endpoints

#### File Upload
```http
POST /api/upload
Content-Type: multipart/form-data

Parameters:
- file: File (required)
- password: string (optional, for encrypted archives)

Response:
{
  "job_id": "abc123...",
  "status": "queued"
}
```

#### URL Analysis
```http
POST /api/analyze-url
Content-Type: application/json

Body:
{
  "url": "https://example.com/file.exe",
  "password": "optional_password"
}

Response:
{
  "job_id": "abc123...",
  "status": "queued"
}
```

#### Job Status
```http
GET /api/jobs/{job_id}

Response:
{
  "job_id": "abc123...",
  "filename": "sample.exe",
  "status": "success",
  "final_score": 75,
  "risk_level": "HIGH",
  "sha256": "...",
  "mime": "application/x-msdownload",
  "size": 12345
}
```

#### Get Analysis Results
```http
GET /api/results/{job_id}.json

Response:
{
  "job_id": "abc123...",
  "filename": "sample.exe",
  "sha256": "...",
  "final_score": 75,
  "risk_level": "HIGH"
}
```

#### Get AI Summary
```http
GET /api/results/{job_id}/gemini-summary

Response:
{
  "executive_summary": "...",
  "key_findings": [...],
  "threat_assessment": "...",
  "indicators_of_compromise": {...},
  "recommendations": [...]
}
```

#### Submit Feedback
```http
POST /api/jobs/{job_id}/feedback
Content-Type: application/json

Body:
{
  "message": "This is a false positive",
  "false_positive": true,
  "request_reanalysis": false
}
```

#### Admin: Get/Update Weights
```http
GET /api/admin/weights
Authorization: Bearer {admin_token}

PUT /api/admin/weights
Authorization: Bearer {admin_token}
Content-Type: application/json

Body:
{
  "rule_score": 0.6,
  "ai_score": 0.4
}
```

#### Admin: Audit Logs
```http
GET /api/admin/audit?start_date=2024-01-01&end_date=2024-12-31
Authorization: Bearer {admin_token}

GET /admin/audit-viewer
# HTML interface for viewing audit logs
```

### Report Downloads

- **JSON**: `GET /api/results/{job_id}.json`
- **PDF**: `GET /api/results/{job_id}.pdf`
- **STIX**: `GET /api/results/{job_id}.stix`
- **AI Summary PDF**: `GET /api/results/{job_id}/gemini-summary.pdf`

## 🔧 Analysis Pipeline

The analysis follows this workflow:

1. **Submission** → File uploaded or URL provided
2. **Initial Checks** → File magic, hash calculation (SHA256/MD5), MIME detection
3. **Storage** → File quarantined in isolated storage
4. **Archive Extraction** → If archive, extract and analyze contents (ZIP/7Z/RAR)
5. **Static Analysis**:
   - PE file analysis (imports, sections, entropy)
   - Office macro detection (oletools)
   - PDF analysis (JavaScript, embedded objects)
   - JavaScript deobfuscation and analysis
   - YARA rule matching
   - String extraction and URL detection
6. **Dynamic Analysis** (Optional):
   - Native sandbox execution
   - Syscall tracing
   - Behavioral monitoring
7. **Threat Intelligence**:
   - VirusTotal lookup
   - Local TI feed matching
   - YARA database enrichment
8. **AI Scoring**:
   - Gemini AI analyzes features
   - Generates AI score (0-100)
   - Provides explainability
9. **Risk Aggregation**:
   - Weighted combination of rule score and AI score
   - Final risk level determination
10. **File Analysis** (Gemini):
    - Direct file upload to Gemini for deep analysis
    - Identifies malware families, techniques, recommendations
11. **Report Generation**:
    - JSON, PDF, STIX formats
    - AI-generated human-readable summary

## 🎨 Frontend

The React frontend provides:

- File upload interface
- URL submission form
- Job status monitoring
- Interactive results visualization
- Timeline of behaviors
- YARA hits list
- IOC extraction
- Download reports

Access at: http://localhost:5173 (development) or http://localhost:3000 (production)

## 🛡️ Security Considerations

- **Quarantine**: All uploaded files are stored in isolated, non-executable directories
- **Access Control**: Immutable file permissions on stored samples
- **Audit Logging**: All actions are logged with timestamps and user/job IDs
- **Admin Authentication**: Token-based admin API access
- **Domain Filtering**: Allowlist/blocklist support for URL downloads
- **Size Limits**: Configurable file size limits (default: 10MB)
- **Retention Policy**: Implement cleanup policies for old jobs (not included in MVP)

## 📋 Supported File Types

- **Executables**: `.exe`, `.dll`
- **Scripts**: `.ps1`, `.js`, `.vbs`, `.bat`, `.cmd`
- **Office**: `.docx`, `.docm`, `.xlsx`, `.xlsm`, `.pptx`, `.pptm`
- **Archives**: `.zip`, `.7z`, `.rar`
- **Documents**: `.pdf`

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📝 License

[Add your license here]

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📞 Support

For issues, questions, or contributions, please open an issue on GitHub.

## 🎓 Acknowledgments

- Google Gemini AI for intelligent threat analysis
- FastAPI for the robust API framework
- All open-source tools used in the analysis pipeline

---

**⚠️ Warning**: This platform analyzes potentially malicious files. Always use in a secure, isolated environment. Do not use on production systems without proper security measures.