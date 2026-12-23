from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Connection, Engine, create_engine, text

from .settings import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
        hide_parameters=True,
    )


@contextmanager
def transaction(tenant_id: UUID | None = None) -> Iterator[Connection]:
    with get_engine().begin() as conn:
        if tenant_id:
            set_tenant(conn, tenant_id)
        yield conn


def set_tenant(conn: Connection, tenant_id: UUID) -> None:
    """Contexto do município, só até o fim da transação (ADR-0002 D-16)."""
    conn.execute(text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(tenant_id)})
