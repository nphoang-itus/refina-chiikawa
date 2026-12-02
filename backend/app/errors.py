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
        return error_response(
            request, ApiError(422, "invalid_request", "error.invalid_request")
        )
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
