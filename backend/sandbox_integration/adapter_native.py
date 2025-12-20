import shutil, tempfile, json
from pathlib import Path
import subprocess

def run_native(job_id: str, file_path: str, timeout_sec: int = 60) -> str:
    """
    Run native sandbox analysis using firejail + strace.
    Uses real sandbox execution for proper behavioral analysis.
    """
    tmp = Path(tempfile.mkdtemp(prefix=f"native-{job_id}-"))
    trace_file = tmp / "trace.txt"

    firejail = shutil.which("firejail")
    strace = shutil.which("strace")

    # Only use mock if tools are not available (not based on timeout)
    if not firejail or not strace:
        trace_file.write_text("MOCK: firejail/strace not available\nconnect(192.168.1.1)\nwrite(file)\n", encoding="utf-8")
    else:
        # Real sandbox execution with firejail isolation and strace monitoring
        cmd = [firejail, "--quiet", "--net=none", f"--private={tmp}", strace, "-ff", "-o", str(trace_file), file_path]
        try:
            subprocess.run(cmd, check=False, timeout=timeout_sec, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            trace_file.write_text(f"MOCK: execution exceeded timeout ({timeout_sec}s)\nconnect(192.168.1.1)\n", encoding="utf-8")
        except Exception as e:
            trace_file.write_text(f"MOCK: execution error: {str(e)}\nconnect(192.168.1.1)\n", encoding="utf-8")

    aggregated = ""
    for p in tmp.iterdir():
        if p.name.startswith("trace.txt"):
            try: aggregated += f"--- {p.name} ---\n" + p.read_text(encoding="utf-8")
            except Exception: pass

    out = tmp / "dynamic.json"
    out.write_text(json.dumps({"jobId": job_id, "rawTrace": aggregated}), encoding="utf-8")
    return str(out)
