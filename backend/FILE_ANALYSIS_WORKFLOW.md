# File Analysis Workflow

## Complete Analysis Flow

The Zorbox Sandbox now performs a comprehensive two-stage analysis process:

### Stage 1: Sandbox Analysis
1. **File Upload** → User uploads file or provides URL
2. **Static Analysis** → Rule-based analysis (PE, Office, Scripts, Archives, YARA)
3. **Dynamic Analysis** → Sandbox execution with behavioral tracking
4. **Rule Score Calculation** → `rule_score` from static analysis results

### Stage 2: Gemini AI Analysis (After Sandbox)
5. **AI Scoring** → Gemini calculates `ai_score` from analysis metadata
6. **File Upload to Gemini** → Actual file is sent to Gemini AI for direct analysis
7. **File Analysis** → Gemini analyzes the file content itself
8. **Combined Summary** → Summary generated from both sandbox and Gemini results

### Final Score Calculation
```python
final_score = 0.6 * rule_score + 0.4 * ai_score
```

## Workflow Details

### 1. User Upload
- File is saved to temporary storage
- Job ID is created
- File metadata (SHA256, MIME type, size) is extracted

### 2. Sandbox Analysis
- **Static Analysis**: 
  - PE file inspection (imports, sections, entropy)
  - Office document analysis
  - Script analysis (obfuscation, suspicious patterns)
  - Archive inspection
  - YARA rule matching
- **Dynamic Analysis**:
  - File executed in isolated sandbox
  - Behavioral trace captured
  - System calls monitored
- **Rule Score**: Calculated from static analysis indicators

### 3. AI Scoring (During Sandbox Analysis)
- Gemini AI receives analysis metadata
- Calculates `ai_score` (0-100) based on:
  - Entropy levels
  - Suspicious patterns
  - YARA matches
  - PE indicators
  - Dynamic behaviors

### 4. File Upload to Gemini (After Sandbox Completes)
- Actual file is uploaded to Gemini AI
- File size checked (max 20MB for direct upload)
- For larger files: text content analysis fallback
- Gemini performs deep file analysis:
  - Malware indicators
  - Obfuscation techniques
  - Network indicators
  - Behavioral patterns
  - MITRE ATT&CK mapping
  - Threat categorization

### 5. Results Storage
Results are stored as artifacts:
- `result.json` - Minimal result summary
- `analysis.json` - Full analysis from sandbox
- `gemini_file_analysis.json` - Direct file analysis from Gemini
- `gemini_summary.json` - Combined summary report

## API Endpoints

### Get Gemini File Analysis
```
GET /api/results/{job_id}/gemini-file-analysis
```

Returns the direct file analysis performed by Gemini AI on the uploaded file.

**Response Structure:**
```json
{
  "file_analysis": {
    "threat_category": "trojan",
    "confidence": "high",
    "malware_family": "example-family",
    "obfuscation_detected": true,
    "obfuscation_methods": ["packing", "encoding"],
    "network_indicators": ["http://malicious.com"],
    "behavioral_indicators": ["file_creation", "registry_modification"],
    "mitre_techniques": ["T1055", "T1562"],
    "detailed_findings": "...",
    "recommendations": ["..."]
  },
  "risk_assessment": {
    "risk_level": "HIGH",
    "risk_score": 75,
    "justification": "..."
  },
  "file_name": "sample.exe",
  "file_size": 12345,
  "analyzed_by": "gemini-ai",
  "model": "gemini-1.5-flash"
}
```

### Other Endpoints
- `GET /api/results/{job_id}/gemini-summary` - Combined summary
- `GET /api/results/{job_id}.json` - Full results
- `GET /api/jobs/{job_id}` - Job status

## File Size Handling

- **Files ≤ 20MB**: Uploaded directly to Gemini for full analysis
- **Files > 20MB**: 
  - First 100KB is read
  - Text-based analysis performed
  - Results include a note about size limitation

## Error Handling

- If Gemini API is unavailable → Falls back to rule-based scoring
- If file upload fails → Error logged, job continues
- If analysis fails → Error stored, summary still generated

## Benefits

1. **Dual Analysis**: Both rule-based and AI-based analysis
2. **Deep File Inspection**: Gemini analyzes actual file content, not just metadata
3. **Context-Aware**: Gemini receives sandbox analysis context for better insights
4. **Comprehensive Results**: Multiple analysis perspectives combined
5. **No Storage Required**: AI scores calculated on-the-fly

## Configuration

Ensure `GEMINI_API_KEY` is set in your `.env` file:
```
GEMINI_API_KEY=your-api-key-here
```

Enable Gemini features in `config.py`:
```python
enable_gemini_summary: bool = Field(default=True)
gemini_model: str = Field(default="gemini-1.5-flash")
```

