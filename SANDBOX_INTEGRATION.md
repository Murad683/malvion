# Sandbox Integration Guide

## 📋 Overview

This guide explains how to integrate and configure open-source sandboxes with the Zorbox Sandbox DevSec platform.

## ✅ Currently Implemented

The project currently has adapter stubs for:
- ✅ **Native Engine** (Firejail + strace) - Fully implemented
- ✅ **Cuckoo Sandbox** - API adapter ready
- ✅ **CAPEv2** - API adapter ready  
- ✅ **Strelka** - API adapter ready

## 🔧 Configuration

All sandbox configurations are done via environment variables in `.env` file:

```env
# Enable/disable sandboxes
ENABLE_NATIVE_ENGINE=true
ENABLE_CUCKOO=false
ENABLE_CAPE=false
ENABLE_STRELKA=false

# Sandbox URLs
CUCKOO_BASE_URL=http://localhost:8090
CAPE_BASE_URL=http://127.0.0.1:5000
STRELKA_GATEWAY_URL=http://localhost:57314
```

## 🚀 How to Import/Setup Each Sandbox

### 1. Native Engine (Firejail + strace) ✅

**Status:** Already working, no setup needed (uses system tools)

**How it works:**
- Uses `firejail` for process isolation
- Uses `strace` for system call tracing
- Falls back to mock if tools not available

**Installation (Linux):**
```bash
# Ubuntu/Debian
sudo apt-get install firejail strace

# Verify installation
firejail --version
strace --version
```

**Windows:** Falls back to mock mode automatically.

**Configuration:** Already enabled by default (`ENABLE_NATIVE_ENGINE=true`)

---

### 2. Cuckoo Sandbox

**Status:** Adapter ready, needs Cuckoo Sandbox installation

**Installation Steps:**

1. **Install Cuckoo Sandbox:**
   ```bash
   # Using Docker (recommended)
   docker pull cuckoosandbox/cuckoo
   docker run -d -p 8090:8090 cuckoosandbox/cuckoo
   
   # Or manual installation
   git clone https://github.com/cuckoosandbox/cuckoo.git
   cd cuckoo
   pip install -r requirements.txt
   ```

2. **Start Cuckoo:**
   ```bash
   # Using Docker
   docker start cuckoo-container
   
   # Or manual
   cuckoo -d
   ```

3. **Configure in `.env`:**
   ```env
   ENABLE_CUCKOO=true
   CUCKOO_BASE_URL=http://localhost:8090
   ```

4. **Test Connection:**
   ```bash
   curl http://localhost:8090/api/tasks/list
   ```

**API Endpoints Used:**
- `POST /tasks/create/file` - Submit sample
- `GET /tasks/report/{task_id}` - Get report

**Notes:**
- Cuckoo requires a Windows VM for full analysis
- For MVP, you can run in headless mode
- Check Cuckoo documentation for VM setup

---

### 3. CAPEv2 (Community Automated Platform for Everything)

**Status:** Adapter ready, needs CAPEv2 installation

**Installation Steps:**

1. **Install CAPEv2:**
   ```bash
   # Using Docker (recommended)
   git clone https://github.com/kevoreilly/CAPEv2.git
   cd CAPEv2
   docker-compose up -d
   
   # Or follow CAPEv2 installation guide
   ```

2. **Start CAPEv2:**
   ```bash
   # Using Docker Compose
   docker-compose up -d
   
   # Check status
   docker-compose ps
   ```

3. **Configure in `.env`:**
   ```env
   ENABLE_CAPE=true
   CAPE_BASE_URL=http://127.0.0.1:5000
   ```

4. **Test Connection:**
   ```bash
   curl http://127.0.0.1:5000/api/tasks/list
   ```

**API Endpoints Used:**
- `POST /tasks/create/file` - Submit sample
- `GET /tasks/report/{task_id}` - Get report

**Notes:**
- CAPEv2 is a fork of Cuckoo with enhanced features
- Requires similar VM setup as Cuckoo
- Better support for x64, shellcode, and VBA

---

### 4. Strelka

**Status:** Adapter ready, needs Strelka installation

**Installation Steps:**

1. **Install Strelka:**
   ```bash
   # Strelka uses Docker Compose
   git clone https://github.com/target/strelka.git
   cd strelka
   
   # Configure docker-compose.yml
   docker-compose up -d
   ```

2. **Check Strelka Gateway:**
   ```bash
   # Default gateway runs on port 57314
   curl http://localhost:57314/health
   ```

3. **Configure in `.env`:**
   ```env
   ENABLE_STRELKA=true
   STRELKA_GATEWAY_URL=http://localhost:57314
   ```

4. **Test Connection:**
   ```bash
   curl http://localhost:57314/health
   ```

**API Endpoints Used:**
- `POST /scan` - Scan file (to be implemented based on Strelka API)

**Notes:**
- Strelka is primarily for file metadata and YARA scanning
- Good for static analysis complement
- Lighter weight than Cuckoo/CAPE

---

## 🔌 Integration Architecture

The system uses adapter pattern:

```
File Upload
    ↓
Orchestrator
    ↓
┌─────────────────────────────────┐
│  Sandbox Integration Layer      │
│  ┌─────────┬─────────┬────────┐│
│  │ Native  │ Cuckoo  │ CAPE   ││
│  │ Engine  │ Adapter │ Adapter││
│  └─────────┴─────────┴────────┘│
└─────────────────────────────────┘
    ↓
Results Aggregation
    ↓
Risk Scoring
```

## 📝 Code Structure

### Current Adapters Location:
```
backend/sandbox_integration/
├── adapter_native.py    # ✅ Working
├── adapter_cuckoo.py    # 🔧 Ready, needs Cuckoo setup
├── adapter_cape.py      # 🔧 Ready, needs CAPEv2 setup
└── adapter_strelka.py   # 🔧 Ready, needs Strelka setup
```

### How Adapters Work:

Each adapter provides:
- `is_enabled()` - Check if sandbox is configured
- `submit_sample(file_path)` - Submit file for analysis
- `get_report(task_id)` - Retrieve analysis results

Example usage:
```python
from sandbox_integration.adapter_cuckoo import submit_sample, get_report

if is_enabled():
    task_id = submit_sample("/path/to/file.exe")
    if task_id:
        report = get_report(task_id, wait_sec=30)
```

## 🛠️ Adding New Sandboxes

To add a new sandbox adapter:

1. **Create adapter file:**
   ```python
   # backend/sandbox_integration/adapter_newsandbox.py
   from orchestrator.config import settings
   
   def is_enabled() -> bool:
       return bool(settings.enable_newsandbox and settings.newsandbox_url)
   
   def submit_sample(file_path: str) -> Optional[str]:
       # Implementation
       pass
   
   def get_report(task_id: str) -> Optional[Dict[str, Any]]:
       # Implementation
       pass
   ```

2. **Add to config:**
   ```python
   # backend/orchestrator/config.py
   enable_newsandbox: bool = Field(default=False)
   newsandbox_url: str | None = Field(default=None)
   ```

3. **Add to .env.example:**
   ```env
   ENABLE_NEWSANDBOX=false
   NEWSANDBOX_URL=http://localhost:PORT
   ```

4. **Integrate in orchestrator:**
   ```python
   # backend/orchestrator/main.py
   if settings.enable_newsandbox:
       from sandbox_integration.adapter_newsandbox import submit_sample, get_report
       # Use sandbox...
   ```

## 🐳 Docker Setup for Sandboxes

### Quick Start with Docker Compose

Create `docker-compose.sandboxes.yml`:

```yaml
version: '3.8'

services:
  cuckoo:
    image: cuckoosandbox/cuckoo:latest
    ports:
      - "8090:8090"
    volumes:
      - cuckoo_data:/cuckoo
    environment:
      - CUCKOO_WEB_PORT=8090
    networks:
      - sandbox_net

  cape:
    image: capev2/cape:latest
    ports:
      - "5000:5000"
    volumes:
      - cape_data:/cape
    networks:
      - sandbox_net

  strelka:
    build:
      context: ./strelka
    ports:
      - "57314:57314"
    volumes:
      - strelka_data:/strelka
    networks:
      - sandbox_net

volumes:
  cuckoo_data:
  cape_data:
  strelka_data:

networks:
  sandbox_net:
    driver: bridge
```

Start all sandboxes:
```bash
docker-compose -f docker-compose.sandboxes.yml up -d
```

## ✅ Testing Sandbox Integration

### Test Native Engine:
```bash
# Upload a test file via API
curl -X POST http://localhost:8000/api/upload \
  -F "file=@test.exe"

# Check job status
curl http://localhost:8000/api/jobs/{job_id}
```

### Test Cuckoo:
```bash
# 1. Check Cuckoo is running
curl http://localhost:8090/api/tasks/list

# 2. Enable in .env
ENABLE_CUCKOO=true
CUCKOO_BASE_URL=http://localhost:8090

# 3. Restart backend and upload file
```

### Test CAPEv2:
```bash
# 1. Check CAPEv2 is running
curl http://127.0.0.1:5000/api/tasks/list

# 2. Enable in .env
ENABLE_CAPE=true
CAPE_BASE_URL=http://127.0.0.1:5000

# 3. Restart backend
```

### Test Strelka:
```bash
# 1. Check Strelka health
curl http://localhost:57314/health

# 2. Enable in .env
ENABLE_STRELKA=true
STRELKA_GATEWAY_URL=http://localhost:57314

# 3. Restart backend
```

## 📊 Current Status Summary

| Sandbox | Status | Setup Required | Priority |
|---------|--------|----------------|----------|
| Native Engine | ✅ Working | Install firejail/strace | Must-have |
| Cuckoo | 🔧 Adapter ready | Install Cuckoo Sandbox | Must-have |
| CAPEv2 | 🔧 Adapter ready | Install CAPEv2 | Must-have |
| Strelka | 🔧 Adapter ready | Install Strelka | Nice-to-have |

## 🎯 Hackathon Requirements

According to the hackathon requirements, you need:

**Must-have for MVP:**
- ✅ Native Engine (Firejail-based) - **IMPLEMENTED**
- 🔧 Strelka - **ADAPTER READY**
- 🔧 Cuckoo Sandbox - **ADAPTER READY**
- 🔧 CAPEv2 - **ADAPTER READY**
- 🔧 Firejail-based Simple Sandbox - **PART OF NATIVE ENGINE**

**Nice-to-have:**
- ⏳ Litterbox (not yet implemented)
- ⏳ Viper (not yet implemented)
- ⏳ Qiling Framework (not yet implemented)

## 🚨 Troubleshooting

### Native Engine Issues:
- **Problem:** "firejail not found"
  - **Solution:** Install firejail: `sudo apt-get install firejail`
- **Problem:** "strace not found"
  - **Solution:** Install strace: `sudo apt-get install strace`
- **Windows:** Automatically falls back to mock mode

### Cuckoo Issues:
- **Problem:** Connection refused
  - **Solution:** Ensure Cuckoo is running: `docker ps | grep cuckoo`
- **Problem:** Task submission fails
  - **Solution:** Check Cuckoo logs: `docker logs cuckoo-container`
- **Problem:** No report available
  - **Solution:** Wait longer (analysis takes time), check task status

### CAPEv2 Issues:
- **Problem:** Similar to Cuckoo
  - **Solution:** Follow Cuckoo troubleshooting steps
- **Problem:** Port 5000 already in use
  - **Solution:** Change `CAPE_BASE_URL` to different port

### Strelka Issues:
- **Problem:** Gateway not responding
  - **Solution:** Check Strelka containers: `docker-compose ps`
- **Problem:** Scan endpoint not found
  - **Solution:** Check Strelka API documentation for correct endpoint

## 📚 Additional Resources

- **Cuckoo Documentation:** https://cuckoosandbox.org/docs/
- **CAPEv2 GitHub:** https://github.com/kevoreilly/CAPEv2
- **Strelka GitHub:** https://github.com/target/strelka
- **Firejail Documentation:** https://firejail.wordpress.com/documentation-2/

## 🔄 Next Steps

1. **For MVP (Must-have):**
   - ✅ Native Engine is working
   - Install and configure Cuckoo Sandbox
   - Install and configure CAPEv2
   - Install and configure Strelka

2. **For Bonus Points:**
   - Implement Litterbox adapter
   - Implement Viper adapter
   - Implement Qiling Framework adapter

3. **Testing:**
   - Test each sandbox individually
   - Test parallel execution
   - Verify result aggregation

## 💡 Tips for Hackathon

- **Start with Native Engine** - it's already working
- **Use Docker** - faster setup than manual installation
- **Focus on 4+ sandboxes** - requirement is "at least 4"
- **Test early** - sandbox setup can be tricky
- **Document everything** - judges will check setup

## 📞 Support

If you encounter issues:
1. Check sandbox-specific logs
2. Verify environment variables
3. Test sandbox APIs directly with curl
4. Check Docker container status
5. Review adapter code for API endpoint compatibility

