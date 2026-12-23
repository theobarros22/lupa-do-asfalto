import os

from alembic import context
from sqlalchemy import create_engine

# A tabela de versão fica em app: lupa_migrator não cria nada em public.
OPTIONS = {"version_table_schema": "app", "transaction_per_migration": True}


def run(connection) -> None:
    context.configure(connection=connection, **OPTIONS)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", literal_binds=True, **OPTIONS)
    with context.begin_transaction():
        context.run_migrations()
elif existing := context.config.attributes.get("connection"):
    run(existing)
else:
    with create_engine(os.environ["LUPA_MIGRATOR_DATABASE_URL"], hide_parameters=True).connect() as conn:
        run(conn)
