from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.tasks.exceptions import TaskNotFoundError,TaskPermissionError
from todo_api.services.tasks.list_helpers import task_list_filter
from todo_api.services.soft_delete.task_is_live import task_is_live

def task_visibility_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return task_is_live()

    member_teams = select(TeamMembers.team_id).where(
        TeamMembers.user_id == current_user.id,
    )

    unlisted_scope = or_(
        and_(
            Tasks.team_id.is_(None),
            Tasks.owner_id == current_user.id,
        ),
        Tasks.team_id.in_(member_teams),
    )

    permitted = or_(
        and_(
            Tasks.list_id.is_(None),
            unlisted_scope,
        ),
        and_(
            Tasks.list_id.is_not(None),
            task_list_filter(current_user),
        ),
    )

    return and_(
        task_is_live(),
        permitted,
    )


def task_management_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return task_is_live()

    managed_teams = select(Team.id).where(
        Team.creator_id == current_user.id,
    )

    permitted = or_(
        and_(
            Tasks.list_id.is_(None),
            or_(
                Tasks.owner_id == current_user.id,
                Tasks.team_id.in_(managed_teams),
            ),
        ),
        and_(
            Tasks.list_id.is_not(None),
            task_list_filter(
                current_user,
                require_editing=True,
            ),
        ),
    )

    return and_(
        task_is_live(),
        permitted,
    )

async def get_visible_task(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> Tasks:
    task = await database.scalar(select(Tasks).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
        )
    )

    if task is None:
        raise TaskNotFoundError()

    return task


async def require_task_manager(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> None:
    permitted_task_id = await database.scalar(
        select(Tasks.id).where(
            Tasks.id == task_id,
            task_visibility_filter(current_user),
            task_management_filter(current_user),
        )
    )

    if permitted_task_id is None:
        raise TaskPermissionError()