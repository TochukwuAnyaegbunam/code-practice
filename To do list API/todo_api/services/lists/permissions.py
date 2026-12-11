from sqlalchemy import or_, select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task_list import TaskList
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.services.lists.exceptions import (
    ListArchivedError,
    ListNotFoundError,
    ListPermissionError,
)
from todo_api.services.teams.permissions import get_accessible_team
from todo_api.enums.list_role import ListRole
from todo_api.models.task_list_member import TaskListMember
from todo_api.services.soft_delete.list_is_live import list_is_live


def list_visibility_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return list_is_live()

    member_teams = select(TeamMembers.team_id).where(
        TeamMembers.user_id == current_user.id,
    )

    granted_lists = select(TaskListMember.list_id).where(
        TaskListMember.user_id == current_user.id,
    )

    permitted = or_(
        and_(
            TaskList.team_id.is_(None),
            or_(
                TaskList.owner_id == current_user.id,
                TaskList.id.in_(granted_lists),
            ),
        ),
        TaskList.team_id.in_(member_teams),
    )

    return and_(
        list_is_live(),
        permitted,
    )


def list_management_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return list_is_live()

    return and_(
        TaskList.owner_id == current_user.id,
        list_visibility_filter(current_user),
    )

def list_editing_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return list_is_live()

    edited_lists = select(TaskListMember.list_id).where(
        TaskListMember.user_id == current_user.id,
        TaskListMember.role == ListRole.EDITOR.value,
    )

    return and_(
        list_visibility_filter(current_user),
        or_(
            TaskList.owner_id == current_user.id,
            TaskList.id.in_(edited_lists),
        ),
    )

async def get_visible_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> TaskList:
    task_list = await database.scalar(
        select(TaskList).where(
            TaskList.id == list_id,
            list_visibility_filter(current_user),
        )
    )

    if task_list is None:
        raise ListNotFoundError()

    return task_list

async def get_managed_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> TaskList:
    task_list = await get_visible_list(
        database,
        list_id,
        current_user,
    )

    permitted_id = await database.scalar(
        select(TaskList.id).where(
            TaskList.id == list_id,
            list_visibility_filter(current_user),
            list_management_filter(current_user),
        )
    )

    if permitted_id is None:
        raise ListPermissionError()

    return task_list

async def get_active_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    *,
    require_management: bool = False,
    require_editing: bool = False,
) -> TaskList:
    if require_management:
        task_list = await get_managed_list(
            database,
            list_id,
            current_user,
        )
    else:
        task_list = await get_visible_list(
            database,
            list_id,
            current_user,
        )

    if require_editing:
        permitted_id = await database.scalar(
            select(TaskList.id).where(
                TaskList.id == list_id,
                list_editing_filter(current_user),
            )
        )

        if permitted_id is None:
            raise ListPermissionError()

    if task_list.archived_at is not None:
        raise ListArchivedError()

    return task_list

async def require_list_creation_permission(
    database: AsyncSession,
    current_user: User,
    team_id: int | None,
) -> None:
    if team_id is None:
        return

    await get_accessible_team(
        database,
        team_id,
        current_user,
        require_owner=True,
    )