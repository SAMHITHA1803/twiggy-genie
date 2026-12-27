
from contextvars import ContextVar
from uuid import UUID

from starlette.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from fastapi import HTTPException

from backend.auth import validate_token


current_user_id: ContextVar[UUID | None] = ContextVar(
    "current_user_id",
    default=None
)


class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():

            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

            await response(scope, receive, send)
            return

        try:
            user_id = await run_in_threadpool(
                validate_token,
                token
            )

        except HTTPException as e:

            response = JSONResponse(
                {"detail": e.detail},
                status_code=e.status_code,
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

            await response(scope, receive, send)
            return

        context_token = current_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)

        finally:
            current_user_id.reset(context_token)
