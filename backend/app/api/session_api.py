from fastapi import APIRouter, Request, Response

from ..errors import ErrorEnvelope
from ..session import reset_session

router = APIRouter(prefix="/api")


@router.delete(
    "/session",
    status_code=204,
    responses={401: {"model": ErrorEnvelope}, 403: {"model": ErrorEnvelope}},
)
async def delete_session(request: Request) -> Response:
    return await reset_session(request)
