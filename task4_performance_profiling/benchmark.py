import subprocess
import time
import socket
import json
import os
import sys
import gc
import psutil
import platform
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

RESULTS_FILE = Path(__file__).parent / "benchmark_results.json"

SIZES = [100, 500, 1000, 2000, 5000]
ALGORITHMS = ["quicksort", "mergesort", "heapsort", "bubblesort"]

REQUESTS_PER_SIZE = {
    100: 20,
    500: 10,
    1000: 5,
    2000: 3,
    5000: 2,
}

GIN_PORT = 8080
FASTAPI_PORT = 8000

GOPATH = Path(__file__).parent / "gin_server"
PYPATH = Path(__file__).parent / "fastapi_server"

GO_BIN_EXT = ".exe" if platform.system() == "Windows" else ""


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
    except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError, ValueError):
        pass


def start_gin_server():
    kill_port(GIN_PORT)
    bin_path = GOPATH / f"server{GO_BIN_EXT}"
    subprocess.run(
        ["go", "build", "-o", str(bin_path), "."],
        cwd=GOPATH,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    proc = subprocess.Popen(
        [str(bin_path)],
        cwd=GOPATH,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    )
    if not wait_ready(GIN_PORT):
        proc.terminate()
        return None
    return proc, proc.pid


def get_memory_by_port(port):
    try:
        for conn in psutil.net_connections(kind='inet'):
            laddr = conn.laddr
            if hasattr(laddr, 'port'):
                if laddr.port == port and conn.status == 'LISTEN':
                    try:
                        proc = psutil.Process(conn.pid)
                        return proc.memory_info().rss // 1024
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, OSError):
                        pass
    except (psutil.AccessDenied, OSError):
        pass
    return None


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


def run_gin_benchmark(size, algorithm, num_requests, gin_pid=None):
    import requests

    url = f"http://localhost:{GIN_PORT}/sort?size={size}&algorithm={algorithm}"
    
    gc.collect()
    
    memory_kb = get_memory_by_port(GIN_PORT)
    
    def make_request():
        resp = requests.get(url, timeout=30)
        return resp.status_code == 200
    
    start_time = time.perf_counter()
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(make_request) for _ in range(num_requests)]
        results = [f.result() for f in as_completed(futures)]
    
    end_time = time.perf_counter()
    
    memory_kb = get_memory_by_port(GIN_PORT)
    
    if not all(results):
        return None
    
    total_duration = end_time - start_time
    
    result = {
        "avg_time_ms": round((total_duration / num_requests) * 1000, 2),
        "total_time_s": round(total_duration, 2),
        "requests": num_requests,
        "rps": round(num_requests / total_duration, 2)
    }
    if memory_kb:
        result["memory_kb"] = memory_kb
    
    return result


def run_fastapi_benchmark(size, algorithm, num_requests):
    import requests

    url = f"http://localhost:{FASTAPI_PORT}/sort?size={size}&algorithm={algorithm}"
    
    gc.collect()
    
    def make_request():
        resp = requests.get(url, timeout=30)
        return resp.status_code == 200
    
    start_time = time.perf_counter()
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(make_request) for _ in range(num_requests)]
        results = [f.result() for f in as_completed(futures)]
    
    end_time = time.perf_counter()
    
    memory_kb = get_memory_by_port(FASTAPI_PORT)
    
    if not all(results):
        return None
    
    total_duration = end_time - start_time
    
    result = {
        "avg_time_ms": round((total_duration / num_requests) * 1000, 2),
        "total_time_s": round(total_duration, 2),
        "requests": num_requests,
        "rps": round(num_requests / total_duration, 2)
    }
    if memory_kb:
        result["memory_kb"] = memory_kb
    return result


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
    gin_result = start_gin_server()
    if not gin_result:
        print("Failed to start Gin server")
        return
    gin_proc = gin_result[0]
    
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
                    mem_kb = gin_result.get('memory_kb')
                    if mem_kb:
                        print(f"OK {gin_result['avg_time_ms']}ms, {gin_result['rps']} rps, {mem_kb}KB")
                    else:
                        print(f"OK {gin_result['avg_time_ms']}ms, {gin_result['rps']} rps")
                else:
                    print("FAIL")
                
                print(f"  FastAPI...", end=" ", flush=True)
                fastapi_result = run_fastapi_benchmark(size, algorithm, num_requests)
                if fastapi_result:
                    results["fastapi"][algorithm][str(size)] = fastapi_result
                    mem_kb = fastapi_result.get('memory_kb')
                    if mem_kb:
                        print(f"OK {fastapi_result['avg_time_ms']}ms, {fastapi_result['rps']} rps, {mem_kb}KB")
                    else:
                        print(f"OK {fastapi_result['avg_time_ms']}ms, {fastapi_result['rps']} rps")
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
    total_gin_memory = 0
    total_fastapi_memory = 0
    gin_mem_count = 0
    fastapi_mem_count = 0
    
    for algorithm in ALGORITHMS:
        for size in SIZES:
            s = str(size)
            if s in results["gin"][algorithm]:
                total_gin_time += results["gin"][algorithm][s]["avg_time_ms"]
                total_gin_rps += results["gin"][algorithm][s]["rps"]
                if "memory_kb" in results["gin"][algorithm][s]:
                    total_gin_memory += results["gin"][algorithm][s]["memory_kb"]
                    gin_mem_count += 1
            if s in results["fastapi"][algorithm]:
                total_fastapi_time += results["fastapi"][algorithm][s]["avg_time_ms"]
                total_fastapi_rps += results["fastapi"][algorithm][s]["rps"]
                if "memory_kb" in results["fastapi"][algorithm][s]:
                    total_fastapi_memory += results["fastapi"][algorithm][s]["memory_kb"]
                    fastapi_mem_count += 1
    
    count = len(SIZES) * len(ALGORITHMS)
    avg_gin_time = total_gin_time / count
    avg_fastapi_time = total_fastapi_time / count
    avg_gin_rps = total_gin_rps / count
    avg_fastapi_rps = total_fastapi_rps / count
    avg_gin_memory = total_gin_memory / gin_mem_count if gin_mem_count > 0 else 0
    avg_fastapi_memory = total_fastapi_memory / fastapi_mem_count if fastapi_mem_count > 0 else 0
    
    results["summary"] = {
        "avg_time_ms": {
            "gin": round(avg_gin_time, 2),
            "fastapi": round(avg_fastapi_time, 2)
        },
        "avg_rps": {
            "gin": round(avg_gin_rps, 2),
            "fastapi": round(avg_fastapi_rps, 2)
        },
        "avg_memory_kb": {
            "gin": round(avg_gin_memory, 2),
            "fastapi": round(avg_fastapi_memory, 2)
        },
        "winner": "gin" if avg_gin_time < avg_fastapi_time else "fastapi",
        "speedup": f"{round(abs(avg_fastapi_time - avg_gin_time) / max(avg_gin_time, avg_fastapi_time) * 100, 1)}%"
    }
    
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to {RESULTS_FILE}")
    print(f"\nSummary:")
    print(f"  Gin: {avg_gin_time:.2f}ms avg, {avg_gin_rps:.2f} rps, {avg_gin_memory:.0f}KB memory")
    print(f"  FastAPI: {avg_fastapi_time:.2f}ms avg, {avg_fastapi_rps:.2f} rps, {avg_fastapi_memory:.0f}KB memory")
    print(f"  Winner: {results['summary']['winner']} ({results['summary']['speedup']} faster)")


if __name__ == "__main__":
    main()
