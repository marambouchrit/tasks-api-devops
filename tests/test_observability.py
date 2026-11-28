import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import app, store
from app.observability import JsonFormatter, _make_tracer_provider, logger

client = TestClient(app)


@app.get("/test-boom", include_in_schema=False)
def boom():
    raise RuntimeError("boom for the test")


@pytest.fixture(autouse=True)
def reset_store():
    store.clear()
    yield
    store.clear()


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record):
        self.lines.append(JsonFormatter().format(record))


@pytest.fixture
def logs():
    handler = ListHandler()
    logger.addHandler(handler)
    yield handler.lines
    logger.removeHandler(handler)


def test_metrics_endpoint_exposes_prometheus_metrics():
    client.get("/health")
    client.get("/tasks/999")  # 404 -> counted as an error
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert 'http_requests_total{method="GET",path="/health",status="200"}' in body
    assert "http_request_duration_seconds_bucket" in body
    error_404 = 'http_errors_total{method="GET",path="/tasks/{task_id}",status="404"}'
    assert error_404 in body


def test_request_log_is_json_with_trace_id(logs):
    client.post("/tasks", json={"title": "log me"})
    entry = json.loads(logs[-1])
    assert entry["message"] == "request"
    assert entry["level"] == "INFO"
    assert entry["method"] == "POST"
    assert entry["path"] == "/tasks"
    assert entry["status"] == 201
    assert isinstance(entry["duration_ms"], float)
    assert len(entry["trace_id"]) == 32
    assert entry["trace_id"] != "0" * 32


def test_unhandled_error_returns_500_and_logs_stack_trace(logs):
    response = client.get("/test-boom")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal Server Error"}
    entry = json.loads(logs[-1])
    assert entry["level"] == "ERROR"
    assert entry["status"] == 500
    assert "RuntimeError: boom for the test" in entry["exception"]
    assert len(entry["trace_id"]) == 32


def test_spans_not_exported_without_otlp_endpoint(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    provider = _make_tracer_provider()
    assert provider._active_span_processor._span_processors == ()


def test_spans_exported_when_otlp_endpoint_is_set(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4318")
    provider = _make_tracer_provider()
    processors = provider._active_span_processor._span_processors
    assert len(processors) == 1
    exporter = processors[0].span_exporter
    assert type(exporter).__name__ == "OTLPSpanExporter"
    assert exporter._endpoint == "http://jaeger:4318/v1/traces"
    provider.shutdown()
