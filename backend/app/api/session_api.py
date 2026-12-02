from fastapi import APIRouter, Request, Response

from ..errors import ErrorEnvelope
from ..runs import RunRegistry
from ..session import reset_session

router = APIRouter(prefix="/api")


@router.delete(
    "/session",
    status_code=204,
    responses={401: {"model": ErrorEnvelope}, 403: {"model": ErrorEnvelope}},
)
async def delete_session(request: Request) -> Response:
    session_id: str = request.state.session_id
    response = await reset_session(request)
    registry: RunRegistry = request.state.reviews
    registry.cancel_session(session_id)
    return response
