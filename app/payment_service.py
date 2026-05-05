import os
import random
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.common import create_service_app, send_log_to_loki


SERVICE_NAME = "payment_service"
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://sre:sre_password@postgres:5432/sre",
)
FAILURE_RATE = float(os.getenv("PAYMENT_FAILURE_RATE", "0.20"))
LATENCY_MS = int(os.getenv("PAYMENT_LATENCY_MS", "0"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run DB initialization on startup using the modern lifespan pattern."""
    init_db_with_retry()
    yield


app = create_service_app("Payment Service", SERVICE_NAME, lifespan=lifespan)


class PaymentRequest(BaseModel):
    order_id: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)


@app.get("/")
def root():
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "failure_rate": FAILURE_RATE,
        "latency_ms": LATENCY_MS,
    }


@app.post("/payments")
def create_payment(payload: PaymentRequest):
    maybe_inject_latency()
    maybe_inject_failure()

    payment_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    try:
        init_db()
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO payments (payment_id, order_id, amount, status, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (payment_id, payload.order_id, payload.amount, "approved", created_at),
                )
    except Exception as exc:
        send_log_to_loki(SERVICE_NAME, f"database write failed: {exc}", "error")
        raise HTTPException(status_code=503, detail="payment database unavailable") from exc

    return {
        "payment_id": payment_id,
        "order_id": payload.order_id,
        "amount": payload.amount,
        "status": "approved",
        "created_at": created_at,
    }


@app.get("/payments/{payment_id}")
def get_payment(payment_id: str):
    try:
        with psycopg.connect(DATABASE_URL) as conn:
            with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
                cur.execute("SELECT * FROM payments WHERE payment_id = %s", (payment_id,))
                row = cur.fetchone()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="payment database unavailable") from exc

    if not row:
        raise HTTPException(status_code=404, detail="payment not found")
    return row


def init_db():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS payments (
                    payment_id TEXT PRIMARY KEY,
                    order_id TEXT NOT NULL,
                    amount NUMERIC NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL
                )
                """
            )


def init_db_with_retry(attempts: int = 10, delay_seconds: float = 2.0):
    for attempt in range(1, attempts + 1):
        try:
            init_db()
            return
        except Exception as exc:
            send_log_to_loki(
                SERVICE_NAME,
                f"database init failed on attempt {attempt}: {exc}",
                "error",
            )
            if attempt == attempts:
                raise
            time.sleep(delay_seconds)


def maybe_inject_latency():
    if LATENCY_MS > 0:
        time.sleep(LATENCY_MS / 1000)


def maybe_inject_failure():
    if FAILURE_RATE > 0 and random.random() < FAILURE_RATE:
        send_log_to_loki(SERVICE_NAME, "simulated payment provider HTTP 503", "error")
        raise HTTPException(status_code=503, detail="simulated payment provider failure")
