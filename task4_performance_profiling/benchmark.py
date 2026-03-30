import subprocess
import time
import socket
import json
import os
import sys
import tracemalloc
import gc
from pathlib import Path
from datetime import datetime

RESULTS_FILE = Path(__file__).parent / "benchmark_results.json"

SIZES = [100, 500, 1000, 5000, 10000, 50000]
ALGORITHMS = ["quicksort", "mergesort", "heapsort", "bubblesort"]

REQUESTS_PER_SIZE = {
    100: 10000,
    500: 10000,
    1000: 10000,
    5000: 5000,
    10000: 2000,
    50000: 500,
}

CONCURRENCY = 10
GIN_PORT = 8080
FASTAPI_PORT = 8000

GOPATH = Path(__file__).parent / "gin_server"
PYPATH = Path(__file__).parent / "fastapi_server"


def is_port_open(port, host="localhost"):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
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


def get_process_memory(pid):
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["wmic", "process", "where", f"ProcessId={pid}", "get", "WorkingSetSize"],
                capture_output=True,
                text=True,
                timeout=5
            )
            lines = result.stdout.strip().split("\n")
            if len(lines) >= 2:
                return int(lines[1].strip()) // 1024
    except Exception:
        pass
    return None


def run_gin_benchmark(size, algorithm, num_requests):
    import requests

    url = f"http://localhost:{GIN_PORT}/sort?size={size}&algorithm={algorithm}"
    
    gc.collect()
    time.sleep(0.5)
    
    start_time = time.perf_counter()
    total_time = 0
    
    for _ in range(num_requests):
        req_start = time.perf_counter()
        resp = requests.get(url, timeout=30)
        req_end = time.perf_counter()
        total_time += (req_end - req_start)
        
        if resp.status_code != 200:
            print(f"Error: {resp.status_code}")
            return None
    
    end_time = time.perf_counter()
    
    avg_time_ms = (total_time / num_requests) * 1000
    total_duration = end_time - start_time
    
    return {
        "avg_time_ms": round(avg_time_ms, 2),
        "total_time_s": round(total_duration, 2),
        "requests": num_requests,
        "rps": round(num_requests / total_duration, 2)
    }


def run_fastapi_benchmark(size, algorithm, num_requests):
    import requests

    url = f"http://localhost:{FASTAPI_PORT}/sort?size={size}&algorithm={algorithm}"
    
    gc.collect()
    tracemalloc.start()
    
    start_time = time.perf_counter()
    total_time = 0
    
    for _ in range(num_requests):
        req_start = time.perf_counter()
        resp = requests.get(url, timeout=30)
        req_end = time.perf_counter()
        total_time += (req_end - req_start)
        
        if resp.status_code != 200:
            print(f"Error: {resp.status_code}")
            tracemalloc.stop()
            return None
    
    end_time = time.perf_counter()
    
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    avg_time_ms = (total_time / num_requests) * 1000
    total_duration = end_time - start_time
    
    return {
        "avg_time_ms": round(avg_time_ms, 2),
        "total_time_s": round(total_duration, 2),
        "requests": num_requests,
        "rps": round(num_requests / total_duration, 2),
        "memory_kb": round(peak / 1024, 2)
    }


def run_benchmark(name, port, url_path, work_dir, size, algorithm, num_requests, is_python=False):
    env = os.environ.copy()
    if is_python:
        cmd = ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(port)]
        env["PYTHONPATH"] = str(work_dir)
    else:
        cmd = ["go", "run", "."]
    
    proc = subprocess.Popen(
        cmd, 
        cwd=work_dir, 
        stdout=subprocess.DEVNULL, 
        stderr=subprocess.DEVNULL,
        env=env
    )
    
    try:
        if not wait_ready(port):
            print(f"Server {name} failed to start")
            return None
        
        if is_python:
            result = run_fastapi_benchmark(size, algorithm, num_requests)
        else:
            result = run_gin_benchmark(size, algorithm, num_requests)
        
        return result
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def main():
    print("=" * 60)
    print("Performance Profiling: Gin vs FastAPI")
    print("=" * 60)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "config": {
            "sizes": SIZES,
            "algorithms": ALGORITHMS,
            "requests_per_size": REQUESTS_PER_SIZE,
            "concurrency": CONCURRENCY
        },
        "gin": {},
        "fastapi": {},
        "summary": {}
    }
    
    for algorithm in ALGORITHMS:
        results["gin"][algorithm] = {}
        results["fastapi"][algorithm] = {}
        
        for size in SIZES:
            num_requests = REQUESTS_PER_SIZE[size]
            
            print(f"\n[{algorithm}] Size: {size}, Requests: {num_requests}")
            
            print(f"  Testing Gin...", end=" ", flush=True)
            gin_result = run_benchmark(
                "Gin", GIN_PORT, f"/sort?size={size}&algorithm={algorithm}",
                GOPATH, size, algorithm, num_requests, is_python=False
            )
            if gin_result:
                results["gin"][algorithm][str(size)] = gin_result
                print(f"OK {gin_result['avg_time_ms']}ms avg, {gin_result['rps']} rps")
            else:
                print("FAILED")
            
            time.sleep(2)
            
            print(f"  Testing FastAPI...", end=" ")
            fastapi_result = run_benchmark(
                "FastAPI", FASTAPI_PORT, f"/sort?size={size}&algorithm={algorithm}",
                PYPATH, size, algorithm, num_requests, is_python=True
            )
            if fastapi_result:
                results["fastapi"][algorithm][str(size)] = fastapi_result
                print(f"✓ {fastapi_result['avg_time_ms']}ms avg, {fastapi_result['rps']} rps, {fastapi_result['memory_kb']}KB peak")
            else:
                print("✗ FAILED")
            
            time.sleep(2)
    
    print("\n" + "=" * 60)
    print("Generating summary...")
    
    total_gin_time = 0
    total_fastapi_time = 0
    total_gin_rps = 0
    total_fastapi_rps = 0
    
    for algorithm in ALGORITHMS:
        for size in SIZES:
            s = str(size)
            if s in results["gin"][algorithm]:
                total_gin_time += results["gin"][algorithm][s]["avg_time_ms"]
                total_gin_rps += results["gin"][algorithm][s]["rps"]
            if s in results["fastapi"][algorithm]:
                total_fastapi_time += results["fastapi"][algorithm][s]["avg_time_ms"]
                total_fastapi_rps += results["fastapi"][algorithm][s]["rps"]
    
    avg_gin_time = total_gin_time / (len(SIZES) * len(ALGORITHMS))
    avg_fastapi_time = total_fastapi_time / (len(SIZES) * len(ALGORITHMS))
    avg_gin_rps = total_gin_rps / (len(SIZES) * len(ALGORITHMS))
    avg_fastapi_rps = total_fastapi_rps / (len(SIZES) * len(ALGORITHMS))
    
    results["summary"] = {
        "avg_time_ms": {
            "gin": round(avg_gin_time, 2),
            "fastapi": round(avg_fastapi_time, 2)
        },
        "avg_rps": {
            "gin": round(avg_gin_rps, 2),
            "fastapi": round(avg_fastapi_rps, 2)
        },
        "winner": "gin" if avg_gin_time < avg_fastapi_time else "fastapi",
        "speedup": f"{round(abs(avg_fastapi_time - avg_gin_time) / max(avg_gin_time, avg_fastapi_time) * 100, 1)}%"
    }
    
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to {RESULTS_FILE}")
    print(f"\nSummary:")
    print(f"  Gin avg time: {avg_gin_time:.2f}ms, avg RPS: {avg_gin_rps:.2f}")
    print(f"  FastAPI avg time: {avg_fastapi_time:.2f}ms, avg RPS: {avg_fastapi_rps:.2f}")
    print(f"  Winner: {results['summary']['winner']} ({results['summary']['speedup']} faster)")
    print("=" * 60)


if __name__ == "__main__":
    main()
