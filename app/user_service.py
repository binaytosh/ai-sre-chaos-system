from fastapi import HTTPException

from app.common import create_service_app


SERVICE_NAME = "user_service"
app = create_service_app("User Service", SERVICE_NAME)

USERS = {
    1: {"id": 1, "name": "Asha Sharma", "status": "active"},
    2: {"id": 2, "name": "Rahul Mehta", "status": "active"},
    3: {"id": 3, "name": "Mira Kapoor", "status": "blocked"},
}


@app.get("/")
def root():
    return {"status": "ok", "service": SERVICE_NAME}


@app.get("/users/{user_id}")
def get_user(user_id: int):
    user = USERS.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    return user
