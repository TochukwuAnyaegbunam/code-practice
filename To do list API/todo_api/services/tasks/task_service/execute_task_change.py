from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.dml import Delete, Update

from todo_api.services.tasks.exceptions import TaskAssignmentConflictError, TaskPermissionError


async def execute_task_change(
    database: AsyncSession,
    statement: Update | Delete,
    *,
    conflict_on_failure: bool = False,
) -> None:
    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            if conflict_on_failure:
                raise TaskAssignmentConflictError(
                    "The task or your permissions changed. Refresh and retry."
                )

            raise TaskPermissionError()

    except (SQLAlchemyError, TaskPermissionError, TaskAssignmentConflictError):
        await database.rollback()
        raise
