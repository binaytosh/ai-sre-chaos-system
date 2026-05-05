import logging
import os
import time
from typing import Callable

import requests
from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest


LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100/loki/api/v1/push")


def configure_logging(service_name: str) -> logging.Logger:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return logging.getLogger(service_name)


def send_log_to_loki(service_name: str, message: str, level: str = "info") -> None:
    try:
        payload = {
            "streams": [
                {
                    "stream": {"job": service_name, "level": level},
                    "values": [[str(int(time.time() * 1_000_000_000)), message]],
                }
            ]
        }
        requests.post(LOKI_URL, json=payload, timeout=2)
    except Exception:
        # Loki must never break application traffic.
        return


def create_service_app(
    title: str,
    service_name: str,
    version: str = "1.0.0",
    lifespan=None,
) -> FastAPI:
    kwargs = dict(
        title=title,
        description=f"{title} for the AI SRE Chaos System.",
        version=version,
    )
    if lifespan is not None:
        kwargs["lifespan"] = lifespan
    app = FastAPI(**kwargs)
    logger = configure_logging(service_name)

    request_count = Counter(
        f"{service_name}_request_count",
        "Total HTTP requests by service",
        ["method", "endpoint", "http_status"],
    )
    request_latency = Histogram(
        f"{service_name}_request_latency_seconds",
        "HTTP request latency by service",
        ["endpoint"],
    )

    @app.middleware("http")
    async def telemetry_middleware(request: Request, call_next: Callable):
        start_time = time.time()
        response = await call_next(request)
        latency = time.time() - start_time
        endpoint = request.url.path
        request_latency.labels(endpoint=endpoint).observe(latency)
        request_count.labels(
            method=request.method,
            endpoint=endpoint,
            http_status=response.status_code,
        ).inc()
        logger.info("%s %s returned %s", request.method, endpoint, response.status_code)
        return response

    @app.get("/health")
    def health_check():
        return {"status": "healthy", "service": service_name}

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app
