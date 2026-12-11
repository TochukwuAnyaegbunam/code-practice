from datetime import datetime, timezone
from sqlalchemy import insert, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list import TaskList
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.lists import CreateList
from todo_api.services.activity import record_activity
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import require_list_creation_permission
from todo_api.services.transactions import commit_changes

async def create_list(
    database: AsyncSession,
    current_user: User,
    list_data: CreateList,
) -> TaskList:
    await require_list_creation_permission(
        database,
        current_user,
        list_data.team_id,
    )

    now = int(datetime.now(timezone.utc).timestamp())
        
    owner_value = (
        literal(current_user.id)
        if list_data.team_id is None
        else (
            select(Team.creator_id)
            .where(Team.id == list_data.team_id)
            .scalar_subquery()
        )
    )

    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.token_version == current_user.token_version,
    )

    values = select(
        literal(list_data.name),
        owner_value,
        literal(list_data.team_id),
        literal(0),
        literal(now),
        literal(now),
    )

    if list_data.team_id is not None:
        allowed_team = select(Team.id).where(
            Team.id == list_data.team_id,
            team_is_live(),
        )

        if current_user.is_admin:
            active_actor = active_actor.where(User.is_admin.is_(True))
        else:
            allowed_team = allowed_team.join(
                TeamMembers,
                TeamMembers.team_id == Team.id,
            ).where(
                Team.creator_id == current_user.id,
                TeamMembers.user_id == current_user.id,
            )

        values = values.where(allowed_team.exists())

    values = values.where(active_actor.exists())

    statement = (
        insert(TaskList).from_select(
            [
                "name",
                "owner_id",
                "team_id",
                "version",
                "created_at",
                "updated_at",
            ],
            values,
        ).returning(TaskList)
    )

    try:
        task_list = await database.scalar(
            statement,
            execution_options={"synchronize_session": False},
        )

        if task_list is None:
            raise ListConflictError()

        await record_activity(
            database,
            action="list.created",
            actor_id=current_user.id,
            list_id=task_list.id,
            data={
                "name": task_list.name,
                "owner_id": task_list.owner_id,
                "team_id": task_list.team_id,
            },
        )

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise

    return task_list
