from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.label import Label
from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.soft_delete.label_container_is_live import label_container_is_live
from todo_api.services.labels.exceptions import (
    LabelNotFoundError,
    LabelPermissionError,
)
from todo_api.services.tasks.list_helpers import require_task_list_editable
from todo_api.services.tasks.permissions import (
    get_visible_task,
    require_task_manager,
)
from todo_api.services.teams.permissions import get_accessible_team

def label_visibility_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return label_container_is_live()

    member_teams = select(TeamMembers.team_id).where(
        TeamMembers.user_id == current_user.id,
    )

    return and_(
        label_container_is_live(),
        or_(
            Label.owner_id == current_user.id,
            Label.team_id.in_(member_teams),
        ),
    )


def label_management_filter(
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return label_container_is_live()

    owned_teams = select(Team.id).where(
        Team.creator_id == current_user.id,
    )

    return and_(
        label_visibility_filter(current_user),
        or_(
            Label.owner_id == current_user.id,
            Label.team_id.in_(owned_teams),
        ),
    )


async def require_label_creation_permission(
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


async def get_visible_label(
    database: AsyncSession,
    label_id: int,
    current_user: User,
) -> Label:
    label = await database.scalar(
        select(Label).where(
            Label.id == label_id,
            label_visibility_filter(current_user),
        ).execution_options(populate_existing=True)
    )

    if label is None:
        raise LabelNotFoundError()

    return label


async def get_managed_label(
    database: AsyncSession,
    label_id: int,
    current_user: User,
) -> Label:
    label = await get_visible_label(
        database,
        label_id,
        current_user,
    )

    permitted_id = await database.scalar(
        select(Label.id).where(
            Label.id == label_id,
            label_management_filter(current_user),
        )
    )

    if permitted_id is None:
        raise LabelPermissionError()

    return label

def task_label_scope_filter(
    task: Tasks,
) -> ColumnElement[bool]:
    if task.team_id is not None:
        return and_(
            Label.team_id == task.team_id,
            label_container_is_live(),
        )

    return and_(
        Label.team_id.is_(None),
        Label.owner_id == task.owner_id,
    )


async def get_label_for_task(
    database: AsyncSession,
    task_id: int,
    label_id: int,
    current_user: User,
    *,
    require_editing: bool = False,
) -> Label:
    task = await get_visible_task(
        database,
        task_id,
        current_user,
    )

    if require_editing:
        await require_task_manager(
            database,
            task_id,
            current_user,
        )

        await require_task_list_editable(
            database,
            task,
            current_user,
        )

    label = await database.scalar(
        select(Label).where(
            Label.id == label_id,
            task_label_scope_filter(task),
        ).execution_options(populate_existing=True)
    )

    if label is None:
        raise LabelNotFoundError()

    return label
