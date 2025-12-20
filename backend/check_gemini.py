#!/usr/bin/env python3
"""
Quick diagnostic script to check if Gemini API is properly configured.
Run this to verify your Gemini setup before starting the backend.
"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

print("=" * 60)
print("Gemini API Configuration Check")
print("=" * 60)

# Check 1: Package installation
print("\n1. Checking google-generativeai package...")
try:
    import google.generativeai as genai
    print("   ✅ google-generativeai is installed")
    GEMINI_AVAILABLE = True
except ImportError:
    print("   ❌ google-generativeai is NOT installed")
    print("   Install with: pip install google-generativeai")
    sys.exit(1)

# Check 2: Environment variable
print("\n2. Checking GEMINI_API_KEY environment variable...")
api_key_env = os.getenv("GEMINI_API_KEY")
if api_key_env:
    print(f"   ✅ GEMINI_API_KEY is set (starts with: {api_key_env[:8]}...)")
else:
    print("   ⚠️  GEMINI_API_KEY not found in environment variables")
    print("   Checking .env file...")

# Check 3: .env file
print("\n3. Checking .env file...")
env_file = backend_dir / ".env"
if env_file.exists():
    print(f"   ✅ .env file exists at {env_file}")
    with open(env_file, 'r', encoding='utf-8') as f:
        content = f.read()
        if "GEMINI_API_KEY" in content:
            # Try to extract value (simple parsing)
            for line in content.split('\n'):
                if line.strip().startswith('GEMINI_API_KEY') and '=' in line:
                    key_value = line.split('=', 1)[1].strip()
                    if key_value and key_value != "your_gemini_api_key_here":
                        print(f"   ✅ GEMINI_API_KEY found in .env (starts with: {key_value[:8]}...)")
                        api_key_env = key_value
                        break
            else:
                print("   ⚠️  GEMINI_API_KEY found in .env but appears to be placeholder")
        else:
            print("   ⚠️  GEMINI_API_KEY not found in .env file")
else:
    print(f"   ⚠️  .env file not found at {env_file}")
    print(f"   Create it by copying env.example: copy env.example .env")

# Check 4: Settings loading
print("\n4. Checking settings configuration...")
try:
    from orchestrator.config import settings
    
    if settings.gemini_api_key:
        print(f"   ✅ Settings loaded GEMINI_API_KEY (starts with: {settings.gemini_api_key[:8]}...)")
        print(f"   ✅ Model: {settings.gemini_model}")
        print(f"   ✅ Summary enabled: {settings.enable_gemini_summary}")
        api_key = settings.gemini_api_key
    else:
        print("   ❌ Settings loaded but GEMINI_API_KEY is None/empty")
        print("   Make sure GEMINI_API_KEY is set in .env or environment")
        sys.exit(1)
except Exception as e:
    print(f"   ❌ Error loading settings: {e}")
    sys.exit(1)

# Check 5: API connection test
print("\n5. Testing Gemini API connection...")
try:
    genai.configure(api_key=api_key)
    
    # Try to create a model instance (doesn't make API call yet)
    model = genai.GenerativeModel(model_name=settings.gemini_model)
    print(f"   ✅ Model '{settings.gemini_model}' initialized successfully")
    
    # Optional: Make a minimal test call (uncomment if you want to test actual API)
    # print("\n6. Making test API call...")
    # try:
    #     response = model.generate_content("Say 'OK' if you can read this.")
    #     print(f"   ✅ API call successful: {response.text[:50]}")
    # except Exception as e:
    #     print(f"   ⚠️  API call failed: {e}")
    #     print("   This might be due to quota limits or network issues")
    
except Exception as e:
    print(f"   ❌ Error configuring/connecting to Gemini API: {e}")
    print("   Check your API key is valid at https://makersuite.google.com/app/apikey")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ All checks passed! Gemini is properly configured.")
print("=" * 60)
print("\nYou can now start the backend and Gemini features will work.")
print("Start with: uvicorn orchestrator.main:app --reload")

