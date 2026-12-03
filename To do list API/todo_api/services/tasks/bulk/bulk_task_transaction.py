from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.services.transactions import commit_changes

@asynccontextmanager
async def bulk_task_transaction(
    database: AsyncSession,
) -> AsyncGenerator[None, None]:
    try:
        yield
        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise