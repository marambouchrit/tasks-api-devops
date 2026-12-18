"""HTTP security headers, added to every response (findings of the ZAP DAST scan)."""

from fastapi import FastAPI, Request

SECURITY_HEADERS = {
    # ZAP 10021: browsers must not guess ("sniff") another content type
    "X-Content-Type-Options": "nosniff",
    # ZAP 90004: other sites may not embed our responses (Spectre-style leaks)
    "Cross-Origin-Resource-Policy": "same-origin",
}


def setup_security(app: FastAPI) -> None:
    """Register a middleware that sets SECURITY_HEADERS on every response."""

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response
