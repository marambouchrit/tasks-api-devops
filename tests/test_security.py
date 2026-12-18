"""Security headers required by the ZAP DAST scan are on every response."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import SECURITY_HEADERS

client = TestClient(app)


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "/health"), ("GET", "/tasks"), ("GET", "/tasks/999999"),
     ("GET", "/openapi.json"), ("GET", "/metrics")],
)
def test_security_headers_present(method, path):
    response = client.request(method, path)
    for name, value in SECURITY_HEADERS.items():
        assert response.headers[name] == value


def test_expected_header_values():
    assert SECURITY_HEADERS["X-Content-Type-Options"] == "nosniff"
    assert SECURITY_HEADERS["Cross-Origin-Resource-Policy"] == "same-origin"
