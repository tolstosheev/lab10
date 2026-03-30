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

SIZES = [100, 500, 1000, 2000, 5000]
ALGORITHMS = ["quicksort", "mergesort", "heapsort", "bubblesort"]

REQUESTS_PER_SIZE = {
    100: 10,
    500: 5,
    1000: 3,
    2000: 2,
    5000: 2,
}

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


def wait_ready(port, timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        if is_port_open(port):
            return True
        time.sleep(0.2)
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
    except:
        pass


def start_gin_server():
    kill_port(GIN_PORT)
    proc = subprocess.Popen(
        ["go", "run", "."],
        cwd=GOPATH,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    )
    if not wait_ready(GIN_PORT):
        proc.terminate()
        return None
    return proc


def start_fastapi_server():
    kill_port(FASTAPI_PORT)
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PYPATH)
    proc = subprocess.Popen(
        ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", str(FASTAPI_PORT)],
        cwd=PYPATH,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    )
    if not wait_ready(FASTAPI_PORT):
        proc.terminate()
        return None
    return proc


def stop_server(proc):
    if proc:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


def run_gin_benchmark(size, algorithm, num_requests):
    import requests

    url = f"http://localhost:{GIN_PORT}/sort?size={size}&algorithm={algorithm}"
    
    gc.collect()
    start_time = time.perf_counter()
    total_time = 0
    
    for _ in range(num_requests):
        req_start = time.perf_counter()
        resp = requests.get(url, timeout=10)
        req_end = time.perf_counter()
        total_time += (req_end - req_start)
        
        if resp.status_code != 200:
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
        resp = requests.get(url, timeout=10)
        req_end = time.perf_counter()
        total_time += (req_end - req_start)
        
        if resp.status_code != 200:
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


def main():
    print("=" * 60)
    print("Performance Profiling: Gin vs FastAPI")
    print("=" * 60)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "config": {
            "sizes": SIZES,
            "algorithms": ALGORITHMS,
            "requests_per_size": REQUESTS_PER_SIZE
        },
        "gin": {},
        "fastapi": {},
        "summary": {}
    }
    
    print("\nStarting Gin server...")
    gin_proc = start_gin_server()
    if not gin_proc:
        print("Failed to start Gin server")
        return
    
    print("Starting FastAPI server...")
    fastapi_proc = start_fastapi_server()
    if not fastapi_proc:
        print("Failed to start FastAPI server")
        stop_server(gin_proc)
        return
    
    try:
        for algorithm in ALGORITHMS:
            results["gin"][algorithm] = {}
            results["fastapi"][algorithm] = {}
            
            for size in SIZES:
                num_requests = REQUESTS_PER_SIZE[size]
                
                print(f"\n[{algorithm}] Size: {size}, Requests: {num_requests}")
                
                print(f"  Gin...", end=" ", flush=True)
                gin_result = run_gin_benchmark(size, algorithm, num_requests)
                if gin_result:
                    results["gin"][algorithm][str(size)] = gin_result
                    print(f"OK {gin_result['avg_time_ms']}ms, {gin_result['rps']} rps")
                else:
                    print("FAIL")
                
                print(f"  FastAPI...", end=" ", flush=True)
                fastapi_result = run_fastapi_benchmark(size, algorithm, num_requests)
                if fastapi_result:
                    results["fastapi"][algorithm][str(size)] = fastapi_result
                    print(f"OK {fastapi_result['avg_time_ms']}ms, {fastapi_result['rps']} rps, {fastapi_result['memory_kb']}KB")
                else:
                    print("FAIL")
    finally:
        print("\nStopping servers...")
        stop_server(gin_proc)
        stop_server(fastapi_proc)
    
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
    
    count = len(SIZES) * len(ALGORITHMS)
    avg_gin_time = total_gin_time / count
    avg_fastapi_time = total_fastapi_time / count
    avg_gin_rps = total_gin_rps / count
    avg_fastapi_rps = total_fastapi_rps / count
    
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
    print(f"  Gin: {avg_gin_time:.2f}ms avg, {avg_gin_rps:.2f} rps")
    print(f"  FastAPI: {avg_fastapi_time:.2f}ms avg, {avg_fastapi_rps:.2f} rps")
    print(f"  Winner: {results['summary']['winner']} ({results['summary']['speedup']} faster)")


if __name__ == "__main__":
    main()
