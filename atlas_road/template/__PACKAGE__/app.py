"""The API of __NAME__.

GET /healthz      is it up                               (anyone)
GET /v1/whoami    who the front door says is calling     (anyone it lets in)

Add your own routes next to `whoami`. Every route that is not /healthz takes `caller: Caller = Depends(caller_of)`,
so nobody gets an answer without passing the same front door as every other Aegis service.
"""

from __future__ import annotations

import logging

from aegis_contracts import Caller
from aegis_contracts.identity import Door, NotAllowed
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

log = logging.getLogger("__NAME__")


class Refused(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def create_app(door: Door | None = None) -> FastAPI:
    door = door or Door.from_environment()
    # No /docs and no /openapi.json: they would describe the API to anyone who can reach the port.
    app = FastAPI(title="__NAME__", docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(Refused)
    async def refused(_: Request, why: Refused) -> JSONResponse:
        return JSONResponse({"error": {"code": why.code, "message": why.message}}, status_code=why.status)

    def caller_of(request: Request) -> Caller:
        try:
            return door.caller(request.headers.get("authorization"), request.client.host if request.client else None)
        except NotAllowed as why:
            log.warning("refused a caller: %s", why)
            raise Refused(401, "not_signed_in", "a valid sign-in token is required") from why

    def tenant_of(request: Request, caller: Caller) -> str:
        try:
            return door.tenant(caller, request.headers.get("x-aegis-tenant"))
        except NotAllowed as why:
            raise Refused(400, "bad_tenant", str(why)) from why

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok"}

    @app.get("/v1/whoami")
    async def whoami(request: Request, caller: Caller = Depends(caller_of)) -> dict:  # noqa: B008 - FastAPI's way
        return {"subject": caller.subject, "role": caller.role, "tenant": tenant_of(request, caller)}

    return app
