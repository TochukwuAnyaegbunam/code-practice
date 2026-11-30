from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import (
    get_active_list,
    list_visibility_filter,
    list_editing_filter
)
from todo_api.services.tasks.exceptions import TaskListScopeError
from todo_api.services.teams.permissions import eligible_team_member_query

def task_list_filter(
    current_user: User,
    *,
    active_only: bool = False,
    require_editing: bool = False,
) -> ColumnElement[bool]:
    access_filter = (
        list_editing_filter(current_user)
        if require_editing
        else list_visibility_filter(current_user)
    )

    visible_list = select(TaskList.id).where(
        TaskList.id == Tasks.list_id,
        access_filter,
    )

    if active_only:
        visible_list = visible_list.where(
            TaskList.archived_at.is_(None),
        )

    return or_(
        Tasks.list_id.is_(None),
        visible_list.correlate(Tasks).exists(),
    )

def validate_task_list_scope(
    task: Tasks,
    task_list: TaskList,
) -> None:
    if task.team_id is None:
        if (
            task_list.team_id is not None
            or task_list.owner_id != task.owner_id
        ):
            raise TaskListScopeError()

    elif task_list.team_id != task.team_id:
        raise TaskListScopeError()

async def require_task_list_editable(
    database: AsyncSession,
    task: Tasks,
    current_user: User,
) -> None:
    if task.list_id is None:
        return

    task_list = await get_active_list(
        database,
        task.list_id,
        current_user,
        require_editing=True,
    )

    validate_task_list_scope(task, task_list)

async def guard_active_list(
    database: AsyncSession,
    task_list: TaskList,
    current_user: User,
    *,
    require_membership: bool = False,
) -> None:
    statement = update(TaskList).where(
        TaskList.id == task_list.id,
        TaskList.version == task_list.version,
        TaskList.archived_at.is_(None),
        list_editing_filter(current_user),
    )

    if require_membership and task_list.team_id is not None:
        eligible_member = eligible_team_member_query(
            task_list.team_id,
            current_user.id,
        )

        if await database.scalar(eligible_member) is None:
            raise TaskListScopeError(
                "You must be an active, verified team member "
                "to create a task in this team list"
            )

        statement = statement.where(eligible_member.exists())

    result = await database.execute(
        statement.values(updated_at=TaskList.updated_at),
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise ListConflictError()