from datetime import datetime, timezone
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import (
    list_management_filter,
    list_visibility_filter,
)

async def apply_list_change(
    database: AsyncSession,
    task_list: TaskList,
    current_user: User,
    values: dict[str, object],
) -> None:
    statement = (
        update(TaskList).where(
            TaskList.id == task_list.id,
            TaskList.version == task_list.version,
            list_visibility_filter(current_user),
            list_management_filter(current_user),
        ).values(
            **values,
            version=TaskList.version + 1,
            updated_at=int(datetime.now(timezone.utc).timestamp()),
        )
    )

    result = await database.execute(
        statement,
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise ListConflictError()

    await database.refresh(task_list)