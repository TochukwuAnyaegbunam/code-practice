from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def require_retention_schema(database: AsyncSession) -> None:
    if database.get_bind().dialect.name != "sqlite":
        return

    result = await database.execute(text(
        "SELECT name, sql FROM sqlite_master "
        "WHERE type = 'table' AND name IN ('tasks', 'teams')"
    ))
    definitions = dict(result.all())
    if set(definitions) != {"tasks", "teams"} or any(
        "AUTOINCREMENT" not in (definition or "").upper()
        for definition in definitions.values()
    ):
        raise RuntimeError(
            "Apply 'alembic upgrade head' before enabling retention purging; "
            "task and team IDs must not be reused."
        )
