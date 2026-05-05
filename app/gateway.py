import os

import requests
from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.common import create_service_app, send_log_to_loki


SERVICE_NAME = "api_gateway"
ORDER_SERVICE_URL = os.getenv("ORDER_SERVICE_URL", "http://order-service:8000")

app = create_service_app("API Gateway", SERVICE_NAME)


class CheckoutRequest(BaseModel):
    user_id: int = Field(..., gt=0)
    item: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)


@app.get("/")
def root():
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "message": "AI SRE microservices gateway is running.",
        "routes": ["/health", "/checkout", "/orders/{order_id}", "/metrics"],
    }


@app.post("/checkout")
def checkout(payload: CheckoutRequest):
    try:
        response = requests.post(
            f"{ORDER_SERVICE_URL}/orders",
            json=payload.model_dump(),
            timeout=5,
        )
    except requests.RequestException as exc:
        send_log_to_loki(SERVICE_NAME, f"order service unavailable: {exc}", "error")
        raise HTTPException(status_code=503, detail="order service unavailable") from exc

    if response.status_code >= 400:
        send_log_to_loki(SERVICE_NAME, f"checkout failed: {response.text}", "error")
        raise HTTPException(status_code=response.status_code, detail=response.json())

    return response.json()


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    try:
        response = requests.get(f"{ORDER_SERVICE_URL}/orders/{order_id}", timeout=5)
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="order service unavailable") from exc

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="order not found")
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json()
