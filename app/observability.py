"""Observability for the Tasks API: Prometheus metrics, JSON logs, OpenTelemetry.

Kept out of main.py so the API code stays small. Call setup_observability(app)
once, right after the FastAPI app is created.
"""

import json
import logging
import os
import sys
import time
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "tasks-api")

# ---------------------------------------------------------------- metrics --
# "path" is the route template (/tasks/{task_id}), not the raw URL, so the
# number of label values stays small.
REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests.",
    ["method", "path", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "path"],
)
ERRORS = Counter(
    "http_errors_total",
    "HTTP responses with status >= 400 (4xx client and 5xx server errors).",
    ["method", "path", "status"],
)

# ------------------------------------------------------------------- logs --
logger = logging.getLogger(SERVICE_NAME)


class JsonFormatter(logging.Formatter):
    """One JSON object per line; extra fields come from logging's `extra=`."""

    FIELDS = ("method", "path", "status", "duration_ms", "trace_id", "span_id")

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in self.FIELDS:
            if hasattr(record, field):
                entry[field] = getattr(record, field)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def _setup_logging() -> None:
    if logger.handlers:  # already configured (e.g. module re-imported)
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    logger.propagate = False


# ---------------------------------------------------------------- tracing --
def _make_tracer_provider() -> TracerProvider:
    """Spans are always created (so logs get a trace_id); they are only
    exported when OTEL_EXPORTER_OTLP_ENDPOINT is set (e.g. to Jaeger)."""
    provider = TracerProvider(resource=Resource.create({"service.name": SERVICE_NAME}))
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )

        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    return provider


def _setup_tracing(app: FastAPI) -> None:
    provider = _make_tracer_provider()
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(
        app, tracer_provider=provider, excluded_urls="metrics"
    )


def _trace_ids() -> dict[str, str]:
    ctx = trace.get_current_span().get_span_context()
    if not ctx.is_valid:
        return {"trace_id": "", "span_id": ""}
    return {
        "trace_id": format(ctx.trace_id, "032x"),
        "span_id": format(ctx.span_id, "016x"),
    }


def _route_path(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")


# ------------------------------------------------------------------ setup --
def setup_observability(app: FastAPI) -> None:
    _setup_logging()

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start = time.perf_counter()
        error = None
        try:
            response = await call_next(request)
        except Exception as exc:  # unhandled error in a route -> JSON 500
            error = exc
            response = JSONResponse(
                {"detail": "Internal Server Error"}, status_code=500
            )
        duration = time.perf_counter() - start

        path, method, code = _route_path(request), request.method, response.status_code
        REQUESTS.labels(method, path, str(code)).inc()
        LATENCY.labels(method, path).observe(duration)
        if code >= 400:
            ERRORS.labels(method, path, str(code)).inc()

        fields = {
            "method": method,
            "path": path,
            "status": code,
            "duration_ms": round(duration * 1000, 2),
            **_trace_ids(),
        }
        if error is not None:
            logger.error("unhandled error", exc_info=error, extra=fields)
        else:
            logger.info("request", extra=fields)
        return response

    @app.get("/metrics", tags=["ops"], include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    # Added last so its middleware wraps ours: the span is active in observe().
    _setup_tracing(app)
