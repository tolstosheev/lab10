from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from contextlib import asynccontextmanager

users_db = {}
next_id = 1


class User(BaseModel):
    id: Optional[int] = None
    name: str
    email: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    global next_id
    users_db.clear()
    next_id = 1
    users_db[1] = {"id": 1, "name": "Alice", "email": "alice@example.com"}
    users_db[2] = {"id": 2, "name": "Bob", "email": "bob@example.com"}
    users_db[3] = {"id": 3, "name": "Charlie", "email": "charlie@example.com"}
    next_id = 4
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/users")
def list_users():
    return list(users_db.values())


@app.get("/users/{user_id}")
def get_user(user_id: int):
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    return users_db[user_id]


@app.post("/users")
def create_user(user: User):
    global next_id
    user.id = next_id
    users_db[next_id] = user.model_dump()
    next_id += 1
    return users_db[next_id - 1]


@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    del users_db[user_id]
    return {"message": "User deleted"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="warning")
