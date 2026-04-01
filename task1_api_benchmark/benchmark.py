import subprocess
import time
import socket
import re
import sys
import os
import shutil
import json
import platform
from pathlib import Path

BENCHMARK_LIMIT = 100000
REQUESTS = 1000
CONCURRENCY = 10
RESULTS_FILE = Path(__file__).parent / "benchmark_results.json"

GOPATH = Path(__file__).parent / "gin_server"
PYPATH = Path(__file__).parent / "fastapi_server"

GO_BIN_EXT = ".exe" if platform.system() == "Windows" else ""


def is_port_open(port, host="localhost"):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((host, port))
        sock.close()
        return True
    except (socket.error, OSError):
        return False


def wait_ready(port, timeout=30):
    start = time.time()
    while time.time() - start < timeout:
        if is_port_open(port):
            return True
        time.sleep(0.1)
    return False


def kill_port(port):
    try:
        result = subprocess.run(
            f"netstat -ano | findstr :{port} | findstr LISTENING",
            shell=True, capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.strip().split("\n"):
            parts = line.split()
            if len(parts) >= 5:
                pid = parts[-1]
                subprocess.run(f"taskkill //f //pid {pid}", shell=True, capture_output=True)
    except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError, ValueError):
        pass


def find_ab():
    ab_path = shutil.which("ab")
    if ab_path:
        return ab_path
    candidates = [
        "C:\\Apache24\\bin\\ab.exe",
        "C:\\Apache24\\bin\\httpd.exe",
        "C:\\xampp\\apache\\bin\\ab.exe",
        "C:\\xampp\\apache\\bin\\httpd.exe",
        "C:\\Program Files\\Apache\\bin\\ab.exe",
        "C:\\Program Files (x86)\\Apache\\bin\\ab.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def run_ab(url, n, c):
    ab = find_ab()
    if not ab:
        sys.exit("ab not found. Install Apache Bench or add it to PATH")

    cmd = [ab, "-n", str(n), "-c", str(c), url]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"ab failed with code {result.returncode}: {result.stderr}")

    return result.stdout


def parse_ab_output(output):
    stats = {}
    rps_match = re.search(r"Requests per second:\s+(\d+\.?\d*)", output)
    if rps_match:
        stats["rps"] = float(rps_match.group(1))
    time_match = re.search(r"Time per request:\s+(\d+\.?\d*)", output)
    if time_match:
        stats["time_per_req"] = float(time_match.group(1))
    complete = re.search(r"Complete requests:\s+(\d+)", output)
    if complete:
        stats["complete"] = int(complete.group(1))
    failed = re.search(r"Failed requests:\s+(\d+)", output)
    if failed:
        stats["failed"] = int(failed.group(1))
    return stats


def run_benchmark(name, port, url_path, work_dir):
    kill_port(port)
    
    env = os.environ.copy()
    if "go" in name.lower():
        cmd = ["go", "run", "."]
    else:
        cmd = ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(port)]
        env["PYTHONPATH"] = str(work_dir)

    proc = subprocess.Popen(cmd, cwd=work_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        if not wait_ready(port):
            return None

        url = f"http://localhost:{port}{url_path}"
        output = run_ab(url, REQUESTS, CONCURRENCY)

        return parse_ab_output(output)
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def main():
    gin_stats = run_benchmark("Gin (Go)", 8080, f"/primes?limit={BENCHMARK_LIMIT}", GOPATH)
    time.sleep(2)
    fastapi_stats = run_benchmark("FastAPI (Python)", 8000, f"/primes?limit={BENCHMARK_LIMIT}", PYPATH)

    if fastapi_stats and gin_stats:
        rps_gin = gin_stats.get("rps", 0)
        rps_fastapi = fastapi_stats.get("rps", 0)

        faster = "gin" if rps_gin > rps_fastapi else "fastapi"
        diff = abs(rps_gin - rps_fastapi) / max(rps_gin, rps_fastapi) * 100
        speedup = f"{diff:.1f}%"

        results = {
            "fastapi": fastapi_stats,
            "gin": gin_stats,
            "winner": faster,
            "speedup": speedup,
            "benchmark_config": {
                "requests": REQUESTS,
                "concurrency": CONCURRENCY,
                "limit": BENCHMARK_LIMIT
            }
        }

        with open(RESULTS_FILE, "w") as f:
            json.dump(results, f, indent=2)
    else:
        sys.exit("Failed to run benchmarks")


if __name__ == "__main__":
    main()
