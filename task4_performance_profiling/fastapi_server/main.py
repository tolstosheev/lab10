from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
import time
import sort
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=4)


def sort_array(arr, algorithm):
    if algorithm == "quicksort":
        return sort.quicksort(arr)
    elif algorithm == "mergesort":
        return sort.mergesort(arr)
    elif algorithm == "heapsort":
        return sort.heapsort(arr)
    elif algorithm == "bubblesort":
        return sort.bubblesort(arr)
    elif algorithm == "builtinsort":
        return sort.builtinsort(arr)
    else:
        raise ValueError("Invalid algorithm")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/sort")
async def sort_endpoint(
    size: int = Query(..., gt=0),
    algorithm: str = Query("quicksort")
):
    valid_algorithms = ["quicksort", "mergesort", "heapsort", "bubblesort", "builtinsort"]
    if algorithm not in valid_algorithms:
        return JSONResponse(
            status_code=400,
            content={"error": "invalid algorithm"}
        )

    arr = sort.generate_random_array(size)

    start = time.perf_counter()
    sorted_arr = await asyncio.get_event_loop().run_in_executor(executor, sort_array, arr, algorithm)
    elapsed = time.perf_counter() - start

    return {
        "sorted": sorted_arr,
        "time_ms": elapsed * 1000,
        "algorithm": algorithm,
        "size": size
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")
