import subprocess
import time
import socket
import re
import sys
import os
import shutil
from pathlib import Path

BENCHMARK_LIMIT = 100000
REQUESTS = 1000
CONCURRENCY = 10

GOPATH = Path(__file__).parent / "gin_server"
PYPATH = Path(__file__).parent / "fastapi_server"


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


def find_ab():
    ab_path = shutil.which("ab")
    if ab_path:
        return ab_path
    for candidate in ["C:\\Apache24\\bin\\ab.exe", "C:\\xampp\\apache\\bin\\ab.exe"]:
        if Path(candidate).exists():
            return candidate
    return None


def run_ab(url, n, c):
    ab = find_ab()
    if not ab:
        print("ab not found. Install Apache Bench or add it to PATH")
        sys.exit(1)

    cmd = [ab, "-n", str(n), "-c", str(c), url]
    result = subprocess.run(cmd, capture_output=True, text=True)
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
    print(f"\n{'='*50}")
    print(f"Benchmarking {name} on port {port}...")
    print(f"{'='*50}")

    env = os.environ.copy()
    if "go" in name.lower():
        cmd = ["go", "run", "."]
    else:
        cmd = ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(port)]
        env["PYTHONPATH"] = str(work_dir)

    proc = subprocess.Popen(cmd, cwd=work_dir, env=env)

    try:
        if not wait_ready(port):
            print(f"Server {name} failed to start")
            return None
        print(f"{name} ready")

        url = f"http://localhost:{port}{url_path}"
        print(f"Running: ab -n {REQUESTS} -c {CONCURRENCY} {url}")
        output = run_ab(url, REQUESTS, CONCURRENCY)
        print(output)

        return parse_ab_output(output)
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def main():
    print(f"Benchmark: {REQUESTS} requests, {CONCURRENCY} concurrent")
    print(f"Computation: count primes up to {BENCHMARK_LIMIT}")

    gin_stats = run_benchmark("Gin (Go)", 8080, f"/primes?limit={BENCHMARK_LIMIT}", GOPATH)
    time.sleep(2)
    fastapi_stats = run_benchmark("FastAPI (Python)", 8000, f"/primes?limit={BENCHMARK_LIMIT}", PYPATH)

    print(f"\n{'='*60}")
    print(f"{'BENCHMARK RESULTS':^60}")
    print(f"{'='*60}")
    print(f"{'Metric':<25} {'FastAPI':>15} {'Gin':>15}")
    print(f"{'-'*60}")

    if fastapi_stats and gin_stats:
        rps_gin = gin_stats.get("rps", 0)
        rps_fastapi = fastapi_stats.get("rps", 0)
        tpr_gin = gin_stats.get("time_per_req", 0)
        tpr_fastapi = fastapi_stats.get("time_per_req", 0)

        print(f"{'Requests/sec':<25} {rps_fastapi:>15.2f} {rps_gin:>15.2f}")
        print(f"{'Time/request (ms)':<25} {tpr_fastapi:>15.2f} {tpr_gin:>15.2f}")
        print(f"{'Complete':<25} {fastapi_stats.get('complete', 0):>15} {gin_stats.get('complete', 0):>15}")
        print(f"{'Failed':<25} {fastapi_stats.get('failed', 0):>15} {gin_stats.get('failed', 0):>15}")

        faster = "Gin" if rps_gin > rps_fastapi else "FastAPI"
        diff = abs(rps_gin - rps_fastapi) / max(rps_gin, rps_fastapi) * 100
        print(f"\n{faster} is {diff:.1f}% faster")
    else:
        print("Failed to run benchmarks")


if __name__ == "__main__":
    main()
