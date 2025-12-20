# 🚀 Sandbox Setup Quick Start Guide

## 📋 Quick Status Check

**Currently Working:**
- ✅ **Native Engine** (Firejail + strace) - Active and working

**Ready to Configure (Adapters Exist):**
- 🔧 **Cuckoo Sandbox** - Adapter ready, needs installation
- 🔧 **CAPEv2** - Adapter ready, needs installation  
- 🔧 **Strelka** - Adapter ready, needs installation

## ⚡ Quick Setup (Choose One Method)

### Method 1: Docker Compose (Recommended - Fastest)

```bash
# 1. Create docker-compose.sandboxes.yml (see below)
# 2. Start all sandboxes
docker-compose -f docker-compose.sandboxes.yml up -d

# 3. Update .env file
ENABLE_CUCKOO=true
ENABLE_CAPE=true
ENABLE_STRELKA=true
CUCKOO_BASE_URL=http://localhost:8090
CAPE_BASE_URL=http://127.0.0.1:5000
STRELKA_GATEWAY_URL=http://localhost:57314

# 4. Restart backend
```

### Method 2: Individual Setup (Step by Step)

See detailed instructions in `SANDBOX_INTEGRATION.md`

## 🔧 Configuration Steps

### Step 1: Update `.env` File

```env
# Enable sandboxes you want to use
ENABLE_NATIVE_ENGINE=true    # Already working
ENABLE_CUCKOO=true           # Enable after installing Cuckoo
ENABLE_CAPE=true             # Enable after installing CAPEv2
ENABLE_STRELKA=true          # Enable after installing Strelka

# Sandbox URLs (adjust ports if needed)
CUCKOO_BASE_URL=http://localhost:8090
CAPE_BASE_URL=http://127.0.0.1:5000
STRELKA_GATEWAY_URL=http://localhost:57314
```

### Step 2: Install Sandboxes

#### Option A: Docker (Easiest)

**Cuckoo:**
```bash
docker pull cuckoosandbox/cuckoo
docker run -d --name cuckoo -p 8090:8090 cuckoosandbox/cuckoo
```

**CAPEv2:**
```bash
git clone https://github.com/kevoreilly/CAPEv2.git
cd CAPEv2
docker-compose up -d
```

**Strelka:**
```bash
git clone https://github.com/target/strelka.git
cd strelka
docker-compose up -d
```

#### Option B: Manual Installation

See `SANDBOX_INTEGRATION.md` for detailed manual setup instructions.

### Step 3: Verify Installation

```bash
# Test Cuckoo
curl http://localhost:8090/api/tasks/list

# Test CAPEv2
curl http://127.0.0.1:5000/api/tasks/list

# Test Strelka
curl http://localhost:57314/health
```

### Step 4: Restart Backend

```bash
# Restart backend to load new sandbox configurations
uvicorn orchestrator.main:app --reload
```

## 📝 Current Implementation Status

### ✅ Native Engine
- **Status:** Fully implemented and working
- **Location:** `backend/sandbox_integration/adapter_native.py`
- **Uses:** Firejail + strace for system call tracing
- **Fallback:** Mock mode if tools not available
- **No setup needed** - works out of the box (if firejail/strace installed)

### 🔧 Cuckoo Sandbox
- **Status:** Adapter ready, integration code exists
- **Location:** `backend/sandbox_integration/adapter_cuckoo.py`
- **API Endpoints:**
  - `POST /tasks/create/file` - Submit file
  - `GET /tasks/report/{task_id}` - Get report
- **Setup Required:**
  1. Install Cuckoo Sandbox (Docker or manual)
  2. Configure in `.env`
  3. Test connection

### 🔧 CAPEv2
- **Status:** Adapter ready, integration code exists
- **Location:** `backend/sandbox_integration/adapter_cape.py`
- **API Endpoints:** Same as Cuckoo (compatible API)
- **Setup Required:**
  1. Install CAPEv2 (Docker or manual)
  2. Configure in `.env`
  3. Test connection

### 🔧 Strelka
- **Status:** Adapter ready, needs API endpoint verification
- **Location:** `backend/sandbox_integration/adapter_strelka.py`
- **API Endpoints:**
  - `POST /scan` - Scan file (verify with Strelka docs)
- **Setup Required:**
  1. Install Strelka (Docker)
  2. Configure in `.env`
  3. Verify API endpoint format
  4. Test connection

## 🔗 Integration with Orchestrator

**Current Implementation:**
- Only Native Engine is actively called in `orchestrator/main.py`
- Other sandboxes have adapters but need integration code

**To Enable All Sandboxes:**

The orchestrator currently uses:
```python
dyn_report_path_str = run_native(job_id, str(sample_path))
```

**You can enhance it to use multiple sandboxes:**
```python
# Example enhancement (to be added)
sandbox_results = []

# Native Engine
if settings.enable_native_engine:
    native_result = run_native(job_id, str(sample_path))
    sandbox_results.append(("native", native_result))

# Cuckoo
if settings.enable_cuckoo:
    from sandbox_integration.adapter_cuckoo import submit_sample, get_report
    task_id = submit_sample(str(sample_path))
    if task_id:
        report = get_report(task_id, wait_sec=60)
        sandbox_results.append(("cuckoo", report))

# CAPEv2
if settings.enable_cape:
    from sandbox_integration.adapter_cape import submit_sample, get_report
    task_id = submit_sample(str(sample_path))
    if task_id:
        report = get_report(task_id, wait_sec=60)
        sandbox_results.append(("cape", report))

# Strelka
if settings.enable_strelka:
    from sandbox_integration.adapter_strelka import scan_file
    strelka_result = scan_file(str(sample_path))
    if strelka_result:
        sandbox_results.append(("strelka", strelka_result))
```

## 🎯 Hackathon Requirements Checklist

**Must-have for MVP:**
- ✅ Native Engine (Firejail-based) - **WORKING**
- 🔧 Strelka - **ADAPTER READY, NEEDS SETUP**
- 🔧 Cuckoo Sandbox - **ADAPTER READY, NEEDS SETUP**
- 🔧 CAPEv2 - **ADAPTER READY, NEEDS SETUP**
- ✅ Firejail-based Simple Sandbox - **PART OF NATIVE ENGINE**

**For 4+ Sandboxes Bonus:**
- You currently have 4 adapters ready
- Need to install and configure at least 3 more (1 is already working)

## 🐳 Docker Compose Template

Save this as `docker-compose.sandboxes.yml`:

```yaml
version: '3.8'

services:
  cuckoo:
    image: cuckoosandbox/cuckoo:latest
    container_name: zorbox-cuckoo
    ports:
      - "8090:8090"
    volumes:
      - cuckoo_data:/cuckoo
    environment:
      - CUCKOO_WEB_PORT=8090
    restart: unless-stopped
    networks:
      - sandbox_net

  cape:
    build:
      context: ./CAPEv2
    container_name: zorbox-cape
    ports:
      - "5000:5000"
    volumes:
      - cape_data:/cape
    restart: unless-stopped
    networks:
      - sandbox_net
    # Note: Adjust build context based on your CAPEv2 location

  strelka-gateway:
    build:
      context: ./strelka
    container_name: zorbox-strelka
    ports:
      - "57314:57314"
    volumes:
      - strelka_data:/strelka
    restart: unless-stopped
    networks:
      - sandbox_net
    # Note: Adjust build context based on your Strelka location

volumes:
  cuckoo_data:
  cape_data:
  strelka_data:

networks:
  sandbox_net:
    driver: bridge
```

**Start all:**
```bash
docker-compose -f docker-compose.sandboxes.yml up -d
```

**Stop all:**
```bash
docker-compose -f docker-compose.sandboxes.yml down
```

## ✅ Verification Checklist

After setup, verify each sandbox:

- [ ] **Native Engine:** Upload file, check logs for "native-{job_id}" traces
- [ ] **Cuckoo:** `curl http://localhost:8090/api/tasks/list` returns JSON
- [ ] **CAPEv2:** `curl http://127.0.0.1:5000/api/tasks/list` returns JSON
- [ ] **Strelka:** `curl http://localhost:57314/health` returns OK
- [ ] **Backend:** Restart and check `/api/health` endpoint
- [ ] **Integration:** Upload a test file and verify sandbox results in job output

## 📚 Next Steps

1. **Read:** `SANDBOX_INTEGRATION.md` for detailed instructions
2. **Setup:** Install at least 3 more sandboxes (Cuckoo, CAPEv2, Strelka)
3. **Test:** Verify each sandbox responds to API calls
4. **Configure:** Update `.env` with sandbox URLs
5. **Enhance:** Optionally update orchestrator to use all sandboxes in parallel

## 💡 Pro Tips

- **Start with Native Engine** - it's already working, no setup needed
- **Use Docker** - much faster than manual installation
- **Test individually** - verify each sandbox before enabling all
- **Check logs** - each sandbox has its own log output
- **Resource limits** - sandboxes are resource-intensive, monitor system

## 🚨 Common Issues

1. **Port conflicts:** Change ports in docker-compose or .env
2. **Connection refused:** Ensure containers are running (`docker ps`)
3. **Timeout errors:** Sandbox analysis takes time, increase timeout values
4. **VM requirements:** Cuckoo/CAPE may need VM setup (Docker handles this)

## 📞 Need Help?

- Check sandbox-specific documentation
- Review adapter code in `backend/sandbox_integration/`
- Test API endpoints directly with `curl`
- Check Docker container logs: `docker logs <container-name>`

