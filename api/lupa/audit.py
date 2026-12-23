from contextvars import ContextVar
from uuid import UUID

from sqlalchemy import Connection, text

request_id: ContextVar[str] = ContextVar("request_id", default="-")


def audit(
    conn: Connection,
    tenant_id: UUID,
    actor_type: str,
    actor_id: UUID | str,
    action: str,
    object_type: str,
    object_id: UUID,
    reason: str | None = None,
) -> None:
    """Na mesma transação da ação: ou as duas ficam, ou nenhuma."""
    conn.execute(
        text("""INSERT INTO app.audit_events
                  (tenant_id, actor_type, actor_id, action, object_type, object_id, reason, request_id, outcome)
                VALUES (:t, :at, :ai, :action, :ot, :oi, :reason, :rid, 'allowed')"""),
        {
            "t": tenant_id,
            "at": actor_type,
            "ai": str(actor_id),
            "action": action,
            "ot": object_type,
            "oi": str(object_id),
            "reason": reason,
            "rid": request_id.get(),
        },
    )
