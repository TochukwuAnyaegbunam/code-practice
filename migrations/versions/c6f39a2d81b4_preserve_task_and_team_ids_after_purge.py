"""Prevent SQLite resource ID reuse after permanent purging."""

from alembic import op
import sqlalchemy as sa


revision = "c6f39a2d81b4"
down_revision = "b7e4f2a19c60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        return
    if connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError(
            "This SQLite table rebuild requires foreign_keys=OFF "
            "on the Alembic migration connection."
        )

    for table_name, target_type in (("teams", "team"), ("tasks", "task")):
        with op.batch_alter_table(
            table_name,
            recreate="always",
            table_kwargs={"sqlite_autoincrement": True},
        ):
            pass

        known_maximum = (
            f"MAX(COALESCE((SELECT MAX(id) FROM {table_name}), 0), "
            "COALESCE((SELECT MAX(CAST(target_id AS INTEGER)) FROM audit_logs "
            "WHERE target_type = :target_type), 0))"
        )
        op.execute(sa.text(
            "INSERT INTO sqlite_sequence (name, seq) "
            f"SELECT :table_name, {known_maximum} "
            "WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = :table_name)"
        ).bindparams(table_name=table_name, target_type=target_type))
        op.execute(sa.text(
            f"UPDATE sqlite_sequence SET seq = MAX(COALESCE(seq, 0), {known_maximum}) "
            "WHERE name = :table_name"
        ).bindparams(table_name=table_name, target_type=target_type))


def downgrade() -> None:
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        return
    if connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError(
            "This SQLite table rebuild requires foreign_keys=OFF "
            "on the Alembic migration connection."
        )

    for table_name in ("tasks", "teams"):
        with op.batch_alter_table(
            table_name,
            recreate="always",
            table_kwargs={"sqlite_autoincrement": False},
        ):
            pass
