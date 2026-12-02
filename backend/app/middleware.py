import json
import logging
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .errors import ApiError, error_response
from .session import require_session

REQUEST_LOG = logging.getLogger("finmirror.requests")
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class RequestMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        request_id = uuid4().hex
        request.state.request_id = request_id
        path: str = scope["path"]
        start = perf_counter()
        status: int | None = None

        async def send_with_headers(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers.update(SECURITY_HEADERS)
                headers["X-Request-ID"] = request_id
                if path == "/api" or path.startswith("/api/") or path == "/healthz":
                    headers["Cache-Control"] = "private, no-store"
            await send(message)

        try:
            if request.method in {"POST", "PUT", "DELETE"}:
                origins = request.headers.getlist("origin")
                allowed: frozenset[str] = request.state.allowed_origins
                if len(origins) != 1 or origins[0] not in allowed:
                    raise ApiError(403, "origin_rejected", "error.origin_rejected")
                request.state.session_id = await require_session(request)
            await self.app(scope, receive, send_with_headers)
        except ApiError as error:
            await error_response(request, error)(scope, receive, send_with_headers)
        except Exception:  # noqa: BLE001 - sanitize failures at the HTTP boundary
            request.state.error_code = "internal_error"
            if status is not None:
                raise RuntimeError("Response interrupted") from None
            internal_error = ApiError(500, "internal_error", "error.internal_error")
            await error_response(request, internal_error)(
                scope, receive, send_with_headers
            )
        finally:
            route = scope.get("route")
            REQUEST_LOG.info(
                json.dumps(
                    {
                        "request_id": request_id,
                        "endpoint": route.path if isinstance(route, Route) else None,
                        "status": status,
                        "timings_ms": {
                            "request": round((perf_counter() - start) * 1000, 2)
                        },
                        "error_code": getattr(request.state, "error_code", None),
                    }
                )
            )
