import os
import uuid
from datetime import datetime, timezone

import requests
from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.common import create_service_app, send_log_to_loki


SERVICE_NAME = "order_service"
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8000")
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:8000")

app = create_service_app("Order Service", SERVICE_NAME)
ORDERS = {}


class OrderRequest(BaseModel):
    user_id: int = Field(..., gt=0)
    item: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)


@app.get("/")
def root():
    return {"status": "ok", "service": SERVICE_NAME}


@app.post("/orders")
def create_order(payload: OrderRequest):
    user = _get_user(payload.user_id)
    if user["status"] != "active":
        raise HTTPException(status_code=403, detail="user is not active")

    order_id = str(uuid.uuid4())
    payment = _take_payment(order_id, payload.amount)
    order = {
        "id": order_id,
        "user_id": payload.user_id,
        "item": payload.item,
        "amount": payload.amount,
        "payment_id": payment["payment_id"],
        "status": "paid",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    ORDERS[order_id] = order
    return order


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    order = ORDERS.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return order


def _get_user(user_id: int):
    try:
        response = requests.get(f"{USER_SERVICE_URL}/users/{user_id}", timeout=3)
    except requests.RequestException as exc:
        send_log_to_loki(SERVICE_NAME, f"user lookup failed: {exc}", "error")
        raise HTTPException(status_code=503, detail="user service unavailable") from exc

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="user not found")
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json()


def _take_payment(order_id: str, amount: float):
    try:
        response = requests.post(
            f"{PAYMENT_SERVICE_URL}/payments",
            json={"order_id": order_id, "amount": amount},
            timeout=5,
        )
    except requests.RequestException as exc:
        send_log_to_loki(SERVICE_NAME, f"payment call failed: {exc}", "error")
        raise HTTPException(status_code=503, detail="payment service unavailable") from exc

    if response.status_code >= 400:
        send_log_to_loki(SERVICE_NAME, f"payment rejected: {response.text}", "error")
        raise HTTPException(status_code=response.status_code, detail=response.json())
    return response.json()
