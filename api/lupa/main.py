import logging
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException

from . import devices
from .audit import request_id
from .auth import User, refuse_tenant_param, require_user
from .db import transaction
from .errors import ApiError
from .schemas import Department, DepartmentList, Health, Me, Municipality

log = logging.getLogger("lupa")
# O contrato publicado é docs/protocols/openapi.yaml, não o gerado pelo framework.
app = FastAPI(title="Lupa do Asfalto API", openapi_url=None)
AnyUser = Annotated[User, require_user("municipal_admin", "reviewer", "field_operator", "auditor")]


class RequestId:
    """ASGI puro: o contextvar precisa chegar às rotas e aos tratadores de erro."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        rid = str(uuid4())
        request_id.set(rid)

        async def tagged(message):
            if message["type"] == "http.response.start":
                message["headers"] = [*message.get("headers", []), (b"x-request-id", rid.encode())]
            await send(message)

        await self.inner(scope, receive, tagged)


app.add_middleware(RequestId)


def failure(status: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    body = {"code": code, "message": message, "request_id": request_id.get()}
    return JSONResponse(body, status_code=status, headers=headers)


@app.exception_handler(ApiError)
async def api_error(_: Request, exc: ApiError):
    return failure(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    # Só nome de campo do contrato: valor recebido, ou nome inventado pelo cliente, pode ser segredo.
    known = [e["loc"][:-1] if e["type"] == "extra_forbidden" else e["loc"] for e in exc.errors()]
    fields = sorted({".".join(str(part) for part in loc) for loc in known})[:5]
    return failure(422, "invalid_request", "Requisição inválida: " + ", ".join(fields))


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    if exc.status_code in (404, 405):
        return failure(exc.status_code, "not_found", "Não encontrado.")
    return failure(exc.status_code, "invalid_request", "Requisição inválida.")


def unavailable() -> JSONResponse:
    return failure(503, "unavailable", "Serviço temporariamente indisponível.", {"Retry-After": "5"})


@app.exception_handler(PoolTimeout)
@app.exception_handler(DBAPIError)
async def database_error(_: Request, exc: Exception):
    orig = getattr(exc, "orig", None)
    log.error("banco request_id=%s sqlstate=%s", request_id.get(), getattr(orig, "sqlstate", None))
    if isinstance(exc, OperationalError | InterfaceError | PoolTimeout):
        return unavailable()
    return JSONResponse({"code": "unavailable", "message": "Erro interno.", "request_id": request_id.get()}, 500)


@app.get("/healthz", dependencies=[Depends(refuse_tenant_param)])
def healthz() -> Health:
    return Health()


@app.get("/readyz", dependencies=[Depends(refuse_tenant_param)])
def readyz() -> Health:
    with transaction() as conn:
        conn.execute(text("SELECT 1 FROM app.municipalities LIMIT 0"))
    return Health()


@app.get("/v1/me")
def me(user: AnyUser) -> Me:
    row = user.conn.execute(text("SELECT id, name, timezone FROM app.municipalities")).one()
    return Me(
        user_id=user.user_id,
        role=user.role,
        department_id=user.department_id,
        municipality=Municipality.model_validate(row._mapping),
    )


@app.get("/v1/departments")
def departments(user: AnyUser) -> DepartmentList:
    rows = user.conn.execute(text("SELECT id, name, type FROM app.departments ORDER BY name, id LIMIT 200"))
    return DepartmentList(items=[Department.model_validate(r._mapping) for r in rows])


app.include_router(devices.router)
