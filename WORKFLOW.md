# Zorbox Sandbox DevSec - Sistem Axını (Workflow)

## MVP Proses Axını

### 1. Fayl Yüklə və ya URL Daxil Et

**Frontend:**
- İstifadəçi fayl yükləyir (drag & drop və ya file picker)
- Və ya URL daxil edir
- Arxiv şifrəsi təmin edə bilər (ZIP/7Z/RAR üçün)

**Backend Endpoints:**
- `POST /api/upload` - Fayl yükləmə
- `POST /api/analyze-url` - URL analizi

**Proses:**
- Fayl validasiyası (ölçü, format, extension)
- Job ID yaradılır
- Audit log qeydə alınır

---

### 2. URL-dən Avtomatik Yükləmə (Əgər URL Təqdim Edilibsə)

**Backend:** `orchestrate()` funksiyası daxilində

**Proses:**
- URL-dən fayl endirilir (retry mexanizmi ilə)
- Domain allowlist/blocklist yoxlanışı
- Max size limit (default: 10MB)
- Timeout (default: 30s)
- Retry sayı (default: 3 dəfə)
- Download metadata saxlanılır

**Artifacts:**
- `download_headers.json`
- `download_meta.json`

---

### 3. Fayl Storage və Safepath-a Yerləşdirilir; İlkin Qarantiya Yoxlamaları

**Storage:**
- Fayl `storage_root/jobs/{job_id}/raw.bin` yoluna yazılır
- Quarantine mode - izolyasiya edilmiş qovluq
- Immutable permissions
- Non-executable environment

**İlkin Yoxlamalar:**
- **File Magic (libmagic):** Real MIME type müəyyən edilir
- **SHA256 Hash:** Fayl hash hesablanır
- **MD5 Hash:** Əlavə hash (opsional)
- **Size Check:** Max 10MB limit
- **MIME vs Extension Mismatch:** Suspicious fayllar üçün flag

**Database:**
- `status.json` - Job metadata
- SHA256, MIME, size, filename saxlanılır
- Mismatch flag qeydə alınır

---

### 4. Fayl Sandbox və/ya Statik-Analiz Boru Xəttinə Qoyulur

**Static Analysis Pipeline:**
- **PE File Analysis** (pefile):
  - Import library-lər
  - Suspicious API-lər (URLDownloadToFile, CreateRemoteThread, vb.)
  - High-entropy sections (packing detection)
- **Office File Analysis** (oletools):
  - Macro detection
  - VBA code extraction
  - Suspicious keyword scanning
- **PDF Analysis** (pdfminer):
  - JavaScript detection
  - Embedded objects
  - Metadata extraction
- **JavaScript Analysis** (jsbeautifier):
  - Deobfuscation
  - Suspicious function detection
- **Archive Analysis:**
  - ZIP/7Z/RAR extraction
  - File listing
  - Encrypted file detection
- **YARA Rule Matching:**
  - Custom YARA rules
  - Malware family detection
- **String Extraction:**
  - Suspicious patterns (eval, base64, vb.)
  - URL extraction
  - IOC detection

**Dynamic Analysis (Optional):**
- **Native Engine:**
  - Firejail sandbox
  - Syscall tracing (strace)
  - Behavioral monitoring
- **Cuckoo/CAPEv2 Integration:**
  - Full VM sandbox
  - Network isolation
  - Behavioral report

**Artifacts:**
- `static_analysis.json` - Statik analiz nəticələri
- `dynamic.json` - Dinamik analiz nəticələri

---

### 5. Analiz Nəticələri YARA/IOC/Heuristic və AI-Score ilə Qiymətləndirilir

**Threat Intelligence Enrichment:**
- **YARA Database:**
  - Rule matching
  - Confidence scores
  - Malware family identification
- **VirusTotal Integration** (optional):
  - SHA256 lookup
  - Detection rates
  - Scan results
- **Local TI Feeds:**
  - IOC matching
  - Reputation scoring
  - Historical data

**AI Scoring (Gemini):**
- Analysis metadata Gemini AI-ya göndərilir
- AI score hesablanır (0-100)
- Explainability - hansı faktorlar risk yaratır

**Artifacts:**
- `ti_enrichment.json` - TI enrichment nəticələri
- `gemini_file_analysis.json` - Direkt fayl analizi (Gemini)
- `gemini_summary.json` - AI xülasəsi

---

### 6. Risk Balı Hesablanır (Rule-Based + AI Hybrid)

**Rule-Based Scoring:**
- Extension baseline
- Entropy scoring
- Suspicious string patterns
- PE import analysis
- YARA matches
- Archive contents
- Static score (0-100)

**AI Scoring:**
- Gemini AI tərəfindən hesablanır
- Static və dynamic analiz metadata-sı əsasında
- AI score (0-100)

**Final Aggregation:**
```
final_score = weight_rule_score * rule_score + weight_ai_score * ai_score
```
Default weights:
- `rule_score`: 0.6 (60%)
- `ai_score`: 0.4 (40%)

Weights admin UI-dən dəyişdirilə bilər.

**Risk Level:**
- **LOW:** 0-29
- **MEDIUM:** 30-59
- **HIGH:** 60-79
- **CRITICAL:** 80-100

**Explainability:**
- Risk səbəbləri siyahısı
- Hansı faktorlar risk yaratdı
- YARA matches
- Behavioral indicators

**Artifacts:**
- `result.json` - Minimal nəticələr
- `analysis.json` - Tam analiz (AI scores, static, dynamic, TI)

---

### 7. Hesabatlar Yaradılır (UI + PDF + JSON + STIX)

**JSON Report:**
- `GET /api/results/{job_id}.json`
- Minimal və ya tam format

**PDF Report:**
- `GET /api/results/{job_id}.pdf`
- ReportLab ilə yaradılır
- Professional layout
- Charts və vizualizasiyalar

**STIX 2.1 Report:**
- `GET /api/results/{job_id}.stix`
- Threat intelligence sharing format
- IOCs structured format

**AI Summary PDF:**
- `GET /api/results/{job_id}/gemini-summary.pdf`
- Human-readable AI xülasəsi
- Executive summary
- Key findings
- Recommendations

**UI Visualization:**
- Interactive dashboard
- Risk level indicators
- Score breakdown
- Timeline of behaviors
- YARA hits list
- IOC extraction
- Download buttons

---

### 8. İstifadəçi və ya Administrator Interface-də Nəticələr Görsənir və Feedback Əlavə Edə Bilər

**User Interface:**
- Real-time status polling
- Progress indicator
- Results visualization
- Risk level badges
- Score displays
- AI summary sections

**Feedback System:**
- `POST /api/jobs/{job_id}/feedback`
- Rəy göndərmə
- False positive işarələmə
- Re-analysis request

**Admin Interface:**
- Weight configuration
- Audit log viewer
- System statistics
- Job management

**Audit Logging:**
- Bütün əməliyyatlar loglanır
- Immutable audit trail
- Timestamp, user ID, job ID
- Action details
- `GET /api/admin/audit` - Log query
- `GET /admin/audit-viewer` - HTML interface

---

## Tam Workflow Xəritəsi

```
┌─────────────────┐
│  User Upload    │
│  (File/URL)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Job Creation   │
│  & Validation   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────┐
│  URL Download   │────▶│  Storage &       │
│  (if URL)       │     │  Quarantine      │
└─────────────────┘     └────────┬─────────┘
                                 │
                                 ▼
                    ┌────────────────────────────┐
                    │  Initial Sanity Checks     │
                    │  - File Magic              │
                    │  - SHA256/MD5              │
                    │  - Size/MIME               │
                    └────────┬───────────────────┘
                             │
                             ▼
                    ┌────────────────────────────┐
                    │  Archive Extraction        │
                    │  (ZIP/7Z/RAR)             │
                    │  - Password handling       │
                    │  - File listing            │
                    └────────┬───────────────────┘
                             │
                             ▼
          ┌────────────────────────────────────────┐
          │  Static Analysis Pipeline              │
          │  - PE Analysis                         │
          │  - Office/Macro                        │
          │  - PDF/JavaScript                      │
          │  - YARA Rules                          │
          │  - String Extraction                   │
          └────────┬───────────────────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  Dynamic Analysis          │
          │  (Sandbox Execution)       │
          │  - Syscall Tracing         │
          │  - Behavioral Monitoring   │
          └────────┬───────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  Threat Intelligence       │
          │  - VirusTotal              │
          │  - Local TI Feeds          │
          │  - YARA DB                 │
          └────────┬───────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  AI Scoring (Gemini)       │
          │  - Metadata Analysis       │
          │  - Direct File Analysis    │
          └────────┬───────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  Risk Aggregation          │
          │  - Rule Score + AI Score   │
          │  - Final Risk Level        │
          │  - Explainability          │
          └────────┬───────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  Report Generation         │
          │  - JSON                    │
          │  - PDF                     │
          │  - STIX                    │
          │  - AI Summary              │
          └────────┬───────────────────┘
                   │
                   ▼
          ┌────────────────────────────┐
          │  UI Display & Feedback     │
          │  - Results Visualization   │
          │  - User Feedback           │
          │  - Admin Management        │
          └────────────────────────────┘
```

## Əsas Xüsusiyyətlər

✅ Tam workflow implementasiyası  
✅ Static və dynamic analiz  
✅ AI-powered scoring  
✅ Threat intelligence integration  
✅ Comprehensive reporting  
✅ User feedback system  
✅ Admin management  
✅ Audit logging  
✅ Explainability  

## API Endpoints

- `POST /api/upload` - Fayl yükləmə
- `POST /api/analyze-url` - URL analizi
- `GET /api/jobs/{job_id}` - Job status
- `GET /api/analysis?job_id={job_id}` - Tam analiz nəticələri
- `GET /api/results/{job_id}.json` - JSON report
- `GET /api/results/{job_id}.pdf` - PDF report
- `GET /api/results/{job_id}.stix` - STIX report
- `GET /api/results/{job_id}/gemini-summary` - AI summary
- `POST /api/jobs/{job_id}/feedback` - Feedback göndərmə
- `GET /api/admin/weights` - Weight konfiqurasiyası
- `PUT /api/admin/weights` - Weight yeniləmə
- `GET /api/admin/audit` - Audit logs

---

**Proses tam təsvir olunduğu kimi işləyir və bütün addımlar düzgün implementasiya edilib!** ✅

