"""Apaga originais tratados ou vencidos e objetos órfãos da quarentena (ADR-0002 E-04, ADR-0003 J-08).

Execução única, para um agendador. Roda sem a API e sem os workers.

    LUPA_JANITOR_DATABASE_URL=... LUPA_STORAGE_ACCESS_KEY=lupa-janitor ... python -m lupa.janitor
"""

import logging
import os
from datetime import timedelta

from sqlalchemy import Engine, create_engine, text

from .settings import StorageSettings
from .storage import Storage, StorageError

log = logging.getLogger("lupa.janitor")
ORPHAN_AGE = timedelta(hours=1)
DUE = "raw_deleted_at IS NULL AND (privacy_state = 'approved' OR raw_expires_at <= now())"


def expire(engine: Engine, storage: Storage) -> tuple[int, int]:
    """(apagados, falhas). O vencimento usa o relógio do banco."""
    with engine.begin() as conn:
        # Antes de apagar: depois disto nenhum worker aprova a foto (política failed_is_final).
        conn.execute(
            text("""UPDATE app.photos SET processing_state = 'failed', privacy_state = 'failed',
                      error_code = 'raw_expired'
                    WHERE raw_deleted_at IS NULL AND privacy_state <> 'approved' AND raw_expires_at <= now()""")
        )
        due = conn.execute(text(f"SELECT tenant_id, id, raw_key FROM app.photos WHERE {DUE}")).all()  # noqa: S608
    deleted = failed = 0
    for photo in due:
        try:
            storage.delete_raw(photo.raw_key)
        except StorageError:
            failed += 1  # fica para a próxima execução, sem marcar como apagado
            continue
        with engine.begin() as conn:
            conn.execute(
                text(f"UPDATE app.photos SET raw_deleted_at = now() WHERE tenant_id = :t AND id = :p AND {DUE}"),  # noqa: S608
                {"t": photo.tenant_id, "p": photo.id},
            )
        deleted += 1
    return deleted, failed


def sweep_orphans(engine: Engine, storage: Storage) -> tuple[int, int]:
    """(apagados, falhas). Lista primeiro e consulta depois: foto confirmada nesse meio-tempo é vista."""
    deleted = failed = 0
    for now, objects in storage.list_raw():
        old = [key for key, saved_at in objects if saved_at <= now - ORPHAN_AGE]
        with engine.begin() as conn:
            used = set(
                conn.scalars(
                    text("SELECT raw_key FROM app.photos WHERE raw_key = ANY(:keys) AND raw_deleted_at IS NULL"),
                    {"keys": old},
                )
            )
        for key in set(old) - used:
            try:
                storage.delete_raw(key)
                deleted += 1
            except StorageError:
                failed += 1
    return deleted, failed


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    engine = create_engine(os.environ["LUPA_JANITOR_DATABASE_URL"], hide_parameters=True)
    storage = Storage(StorageSettings())
    expired, failed = expire(engine, storage)
    orphans, failed_orphans = sweep_orphans(engine, storage)
    log.info("originais=%d orfaos=%d falhas=%d", expired, orphans, failed + failed_orphans)
    if failed + failed_orphans:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
