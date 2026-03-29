from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Hello API",
    version="1.0.0",
    description="Simple API with greeting endpoints",
    lifespan=lifespan,
)


@app.get("/hello")
def hello(name: str = Query(default="World")):
    return JSONResponse({"message": f"Hello, {name}"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")
