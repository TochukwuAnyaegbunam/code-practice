from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task import Tasks
from todo_api.services.tasks.eligible_assignee_query import eligible_assignee_query

from .exceptions import TrashConflictError


async def validate_restored_assignees(
    database: AsyncSession,
    tasks: list[Tasks],
    fallback_assignee_id: int | None,
) -> None:
    for task in tasks:
        eligible = await database.scalar(eligible_assignee_query(
            task.user_id,
            team_id=task.team_id,
            list_id=task.list_id,
            personal_owner_id=task.owner_id,
        ))
        if eligible is not None:
            continue

        if fallback_assignee_id is None:
            raise TrashConflictError(
                f"Task {task.id} needs an eligible assignee. "
                "Supply fallback_assignee_id or restore its assignee's eligibility."
            )
        fallback = await database.scalar(eligible_assignee_query(
            fallback_assignee_id,
            team_id=task.team_id,
            list_id=task.list_id,
            personal_owner_id=task.owner_id,
        ))
        if fallback is None:
            raise TrashConflictError(
                f"The fallback assignee cannot access task {task.id}."
            )
        task.user_id = fallback_assignee_id
