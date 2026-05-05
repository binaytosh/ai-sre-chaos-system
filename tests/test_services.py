"""
Service integration tests using FastAPI TestClient.
Tests cover: health probes, user lookup, order blocking, payment validation.

Run with:
    pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Gateway tests
# ---------------------------------------------------------------------------
def test_gateway_health():
    from app.gateway import app
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_gateway_root():
    from app.gateway import app
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "/checkout" in data["routes"]
    assert "/health" in data["routes"]
    assert "/metrics" in data["routes"]


def test_gateway_checkout_forwards_to_order_service():
    """Gateway should POST to order service and return the response."""
    from app.gateway import app
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": "test-order-id",
        "status": "paid",
        "amount": 19.99,
    }

    with patch("app.gateway.requests.post", return_value=mock_response):
        client = TestClient(app)
        resp = client.post(
            "/checkout",
            json={"user_id": 1, "item": "book", "amount": 19.99},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "paid"


def test_gateway_checkout_validation_rejects_bad_payload():
    from app.gateway import app
    client = TestClient(app)
    # user_id must be > 0
    resp = client.post("/checkout", json={"user_id": 0, "item": "x", "amount": 1.0})
    assert resp.status_code == 422


def test_gateway_checkout_propagates_503():
    """If order service returns 503, gateway should propagate it."""
    from app.gateway import app
    mock_response = MagicMock()
    mock_response.status_code = 503
    mock_response.json.return_value = {"detail": "order service unavailable"}

    with patch("app.gateway.requests.post", return_value=mock_response):
        client = TestClient(app)
        resp = client.post(
            "/checkout",
            json={"user_id": 1, "item": "book", "amount": 10.0},
        )
    assert resp.status_code == 503


# ---------------------------------------------------------------------------
# User Service tests
# ---------------------------------------------------------------------------
def test_user_service_health():
    from app.user_service import app
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_user_service_returns_active_user():
    from app.user_service import app
    client = TestClient(app)
    resp = client.get("/users/1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == 1
    assert data["status"] == "active"


def test_user_service_returns_blocked_user():
    from app.user_service import app
    client = TestClient(app)
    resp = client.get("/users/3")
    assert resp.status_code == 200
    assert resp.json()["status"] == "blocked"


def test_user_service_returns_404_for_unknown():
    from app.user_service import app
    client = TestClient(app)
    resp = client.get("/users/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "user not found"


# ---------------------------------------------------------------------------
# Order Service tests
# ---------------------------------------------------------------------------
def test_order_service_health():
    from app.order_service import app
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200


def test_order_service_blocks_inactive_user():
    """User 3 (Mira Kapoor) is blocked — order must be rejected with 403."""
    from app.order_service import app

    mock_user_resp = MagicMock()
    mock_user_resp.status_code = 200
    mock_user_resp.json.return_value = {"id": 3, "name": "Mira Kapoor", "status": "blocked"}

    with patch("app.order_service.requests.get", return_value=mock_user_resp):
        client = TestClient(app)
        resp = client.post(
            "/orders",
            json={"user_id": 3, "item": "laptop", "amount": 999.0},
        )
    assert resp.status_code == 403
    assert "not active" in resp.json()["detail"]


def test_order_service_creates_order_for_active_user():
    from app.order_service import app

    mock_user_resp = MagicMock()
    mock_user_resp.status_code = 200
    mock_user_resp.json.return_value = {"id": 1, "name": "Asha Sharma", "status": "active"}

    mock_payment_resp = MagicMock()
    mock_payment_resp.status_code = 200
    mock_payment_resp.json.return_value = {
        "payment_id": "pay-abc",
        "order_id": "some-order",
        "amount": 50.0,
        "status": "approved",
        "created_at": "2026-05-05T00:00:00+00:00",
    }

    with patch("app.order_service.requests.get", return_value=mock_user_resp), \
         patch("app.order_service.requests.post", return_value=mock_payment_resp):
        client = TestClient(app)
        resp = client.post(
            "/orders",
            json={"user_id": 1, "item": "book", "amount": 50.0},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "paid"
    assert data["amount"] == 50.0


def test_order_not_found_returns_404():
    from app.order_service import app
    client = TestClient(app)
    resp = client.get("/orders/nonexistent-id")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Payment Service tests (no DB required — validation only)
# ---------------------------------------------------------------------------
def test_payment_service_health():
    """Payment service health endpoint — DB init is mocked."""
    from unittest.mock import patch
    with patch("app.payment_service.init_db_with_retry"):
        from app.payment_service import app
        client = TestClient(app)
        resp = client.get("/health")
        assert resp.status_code == 200


def test_payment_request_validation_rejects_zero_amount():
    """Amount must be > 0."""
    with patch("app.payment_service.init_db_with_retry"):
        from app.payment_service import app
        client = TestClient(app)
        resp = client.post("/payments", json={"order_id": "ord-1", "amount": 0})
        assert resp.status_code == 422


def test_payment_request_validation_rejects_empty_order_id():
    with patch("app.payment_service.init_db_with_retry"):
        from app.payment_service import app
        client = TestClient(app)
        resp = client.post("/payments", json={"order_id": "", "amount": 10.0})
        assert resp.status_code == 422
