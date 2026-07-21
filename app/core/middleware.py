"""
app/core/middleware.py — Custom Starlette middlewares.

Middlewares applied (in registration order, outermost first):
  1. RequestLoggingMiddleware  — structured JSON request/response log (no PII)
  2. SecurityHeadersMiddleware — HSTS, CSP, X-Frame-Options, etc.
  3. HTTPSRedirectMiddleware   — redirect HTTP → HTTPS

Note: CORS and SlowAPI middleware are registered in main.py.
"""

from __future__ import annotations

import json
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

logger = logging.getLogger(__name__)


class HTTPSRedirectMiddleware(BaseHTTPMiddleware):
    """
    Permanently redirect every plain-HTTP request to HTTPS.

    This is the first line of defence ensuring that only encrypted traffic
    reaches the application.  In production, Nginx handles this at the edge;
    this middleware acts as a safety net.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.scheme == "http":
            secure_url = str(request.url).replace("http://", "https://", 1)
            return RedirectResponse(url=secure_url, status_code=301)
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Attach security-hardening HTTP response headers to every response.

    Headers set:
      - Strict-Transport-Security : HSTS (1 year, includeSubDomains, preload)
      - X-Content-Type-Options    : prevent MIME sniffing
      - X-Frame-Options           : block clickjacking
      - X-XSS-Protection          : legacy XSS filter (belt-and-suspenders)
      - Referrer-Policy           : no referrer leakage
      - Content-Security-Policy   : restrict resource origins
      - Permissions-Policy        : disable sensitive browser APIs

    Headers removed:
      - Server          : avoid advertising server/version info
      - X-Powered-By    : same rationale
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        response: Response = await call_next(request)

        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'"
        )
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=(), payment=()"
        )

        # Remove fingerprinting headers
        response.headers.pop("Server", None)
        response.headers.pop("X-Powered-By", None)

        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Emit one structured JSON log line per request.

    Logged fields (deliberately NO request body, headers, or query params
    to avoid accidental PII / credential leakage):
      - method, path, status_code, duration_ms
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        logger.info(
            json.dumps(
                {
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        return response
