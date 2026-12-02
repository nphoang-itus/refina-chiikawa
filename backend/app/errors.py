from collections.abc import Callable, Mapping

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException


class ErrorDetail(BaseModel):
    code: str
    message_key: str
    reason: str | None = None
    request_id: str | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, message_key: str, *, reason: str | None = None
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message_key = message_key
        self.reason = reason


FIELD_ERRORS = "__field_errors__"


def field_errors[F: Callable[..., object]](
    codes: Mapping[str, str],
) -> Callable[[F], F]:
    """Map a body field to the endpoint's own 422 code (first failing field wins)."""

    def mark(endpoint: F) -> F:
        setattr(endpoint, FIELD_ERRORS, dict(codes))
        return endpoint

    return mark


def _validation_error(request: Request, error: RequestValidationError) -> ApiError:
    route = request.scope.get("route")
    codes: dict[str, str] = getattr(getattr(route, "endpoint", None), FIELD_ERRORS, {})
    for item in error.errors():
        location = item.get("loc", ())
        if len(location) > 1 and location[0] == "body":
            fields = [str(field) for field in location[1:]]
            for size in range(len(fields), 0, -1):
                code = codes.get(".".join(fields[:size]))
                if code is not None:
                    return ApiError(422, code, f"error.{code}")
    return ApiError(422, "invalid_request", "error.invalid_request")


def error_response(request: Request, error: ApiError) -> JSONResponse:
    request.state.error_code = error.code
    detail = ErrorDetail(
        code=error.code,
        message_key=error.message_key,
        reason=error.reason,
        request_id=request.state.request_id if error.status == 500 else None,
    )
    return JSONResponse(
        status_code=error.status,
        content=ErrorEnvelope(error=detail).model_dump(exclude_none=True),
    )


async def handle_error(request: Request, error: Exception) -> JSONResponse:
    if isinstance(error, ApiError):
        return error_response(request, error)
    if isinstance(error, RequestValidationError):
        return error_response(request, _validation_error(request, error))
    if not isinstance(error, HTTPException):
        return error_response(
            request, ApiError(500, "internal_error", "error.internal_error")
        )

    code = {
        400: "bad_request",
        404: "not_found",
        405: "method_not_allowed",
        416: "range_not_satisfiable",
        500: "internal_error",
    }.get(error.status_code, "request_failed")
    response = error_response(
        request, ApiError(error.status_code, code, f"error.{code}")
    )
    if error.headers is not None:
        response.headers.update(error.headers)
    return response
