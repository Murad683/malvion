# Environment Setup Guide

## Quick Start

1. **Copy the example file:**
   ```bash
   cd backend
   # On Linux/Mac:
   cp env.example .env
   # On Windows (PowerShell):
   Copy-Item env.example .env
   # Or manually rename env.example to .env
   ```

2. **Edit `.env` and add your configuration:**
   - **REQUIRED:** Add your `GEMINI_API_KEY`
   - **REQUIRED:** Set a secure `ADMIN_TOKEN`
   - Optional: Configure other settings as needed

3. **Restart the backend** for changes to take effect

## Getting Your API Keys

### Gemini AI API Key (REQUIRED)

1. Visit: https://makersuite.google.com/app/apikey
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the API key
5. Add it to your `.env` file as `GEMINI_API_KEY=your_key_here`

**Note:** Gemini API has a free tier with generous limits for development.

### VirusTotal API Key (Optional)

1. Visit: https://www.virustotal.com/gui/join-us
2. Sign up for a free account
3. Go to: https://www.virustotal.com/gui/user/your_username/apikey
4. Copy your API key
5. Add it to your `.env` file as `VIRUSTOTAL_API_KEY=your_key_here`

**Note:** VirusTotal free tier has rate limits. This is optional - the system works without it.

### Admin Token (REQUIRED)

Generate a secure random token for admin access:

**Windows (PowerShell):**
```powershell
[Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes([System.Guid]::NewGuid().ToString()))
```

**Linux/Mac:**
```bash
openssl rand -hex 32
```

Or use any secure random string generator.

Add it to your `.env` file as `ADMIN_TOKEN=your_token_here`

## Configuration Examples

### Minimal Configuration (Development)

```env
GEMINI_API_KEY=AIzaSy...
ADMIN_TOKEN=my_secret_token_123
STORAGE_ROOT=./storage
```

### Production Configuration

```env
GEMINI_API_KEY=AIzaSy...
GEMINI_MODEL=gemini-1.5-pro
ADMIN_TOKEN=<generated_secure_token>
STORAGE_ROOT=/var/zorbox_storage
MAX_UPLOAD_MB=10
ENABLE_GEMINI_SUMMARY=true
ENABLE_PDF_EXPORT=true
ENABLE_STIX_EXPORT=true
VIRUSTOTAL_API_KEY=<optional_vt_key>
ALLOW_ALL_DOMAINS=false
```

### With Cuckoo/CAPE Integration

```env
GEMINI_API_KEY=AIzaSy...
ADMIN_TOKEN=<token>
ENABLE_CUCKOO=true
CUCKOO_BASE_URL=http://cuckoo-sandbox:8090
# or
ENABLE_CAPE=true
CAPE_BASE_URL=http://cape-sandbox:5000
```

## Verification

After setting up your `.env` file, verify the configuration:

1. Start the backend:
   ```bash
   uvicorn orchestrator.main:app --reload
   ```

2. Check logs for:
   - ✅ "Gemini API key configured" (or warning if missing)
   - ✅ "Admin token configured" (or warning if missing)
   - ✅ Storage directories created

3. Test the API:
   ```bash
   curl http://localhost:8000/api/health
   ```

4. Check API docs:
   - Visit: http://localhost:8000/docs

## Troubleshooting

### Gemini API Not Working

- ✅ Check `GEMINI_API_KEY` is set correctly
- ✅ Verify the API key is valid at https://makersuite.google.com/app/apikey
- ✅ Check API quota hasn't been exceeded
- ✅ Look for error messages in backend logs

### Admin Endpoints Not Working

- ✅ Check `ADMIN_TOKEN` is set in `.env`
- ✅ Use the token in Authorization header: `Authorization: Bearer <your_token>`
- ✅ Check backend logs for authentication errors

### Storage Issues

- ✅ Ensure `STORAGE_ROOT` path exists or is writable
- ✅ Check file permissions on the storage directory
- ✅ On Windows, use forward slashes or double backslashes: `C:\\zorbox_storage`

### URL Downloads Failing

- ✅ Check `FETCHER_TIMEOUT_SECONDS` and `FETCHER_RETRIES` settings
- ✅ Verify domain is not in blocklist
- ✅ Set `ALLOW_ALL_DOMAINS=true` only for testing
- ✅ Check network connectivity

## Security Best Practices

1. **Never commit `.env` to version control**
   - Add `.env` to `.gitignore`
   - Only commit `.env.example`

2. **Use strong admin tokens**
   - Generate random tokens, don't use simple passwords
   - Rotate tokens periodically

3. **Limit domain access**
   - Don't set `ALLOW_ALL_DOMAINS=true` in production
   - Use allowlist/blocklist files for controlled access

4. **Protect API keys**
   - Don't share API keys in logs or error messages
   - Use environment variables, not hardcoded values
   - Rotate keys if exposed

5. **File storage security**
   - Store files in isolated, non-executable directories
   - Set proper file permissions
   - Implement cleanup policies for old files

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | None | Google Gemini API key for AI analysis |
| `ADMIN_TOKEN` | ✅ Yes | None | Token for admin API access |
| `STORAGE_ROOT` | No | `C:\Users\User\Documents\zorbox_storage` | Root directory for file storage |
| `MAX_UPLOAD_MB` | No | 10 | Maximum upload size in MB |
| `GEMINI_MODEL` | No | `gemini-1.5-flash` | Gemini model to use |
| `VIRUSTOTAL_API_KEY` | No | None | VirusTotal API key (optional) |
| `ENABLE_NATIVE_ENGINE` | No | `true` | Enable native sandbox |
| `ENABLE_CUCKOO` | No | `false` | Enable Cuckoo sandbox |
| `ENABLE_CAPE` | No | `false` | Enable CAPEv2 sandbox |
| `ENABLE_GEMINI_SUMMARY` | No | `true` | Enable AI summaries |
| `ALLOW_ALL_DOMAINS` | No | `false` | Allow downloads from any domain (dev only) |

For full list, see `.env.example` file.

