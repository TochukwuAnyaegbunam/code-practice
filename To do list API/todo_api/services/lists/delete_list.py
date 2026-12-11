from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.invitation import Invitation
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.user import User
from todo_api.services.invitations.cancel_invitation_deliveries import (
    cancel_invitation_deliveries,
)
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import (
    get_managed_list,
    list_management_filter,
    list_visibility_filter,
)
from todo_api.services.soft_delete.get_soft_delete_values import get_soft_delete_values
from todo_api.services.soft_delete.record_soft_deletion import record_soft_deletion
from todo_api.services.soft_delete.soft_delete_tasks import soft_delete_tasks
from todo_api.services.transactions import commit_changes


async def delete_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> None:
    try:
        task_list = await get_managed_list(database, list_id, current_user)
        values = get_soft_delete_values(current_user.id)

        actor = select(User.id).where(
            User.id == current_user.id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
            User.token_version == current_user.token_version,
        )

        if current_user.is_admin:
            actor = actor.where(User.is_admin.is_(True))

        changed_id = await database.scalar(
            update(TaskList)
            .where(
                TaskList.id == list_id,
                TaskList.version == task_list.version,
                list_visibility_filter(current_user),
                list_management_filter(current_user),
                actor.exists(),
            )
            .values(
                **values,
                version=TaskList.version + 1,
                updated_at=values["deleted_at"],
            )
            .returning(TaskList.id),
            execution_options={"synchronize_session": False},
        )

        if changed_id is None:
            raise ListConflictError()

        await soft_delete_tasks(
            database,
            task_ids=select(Tasks.id).where(Tasks.list_id == list_id),
            values=values,
            actor_id=current_user.id,
            reason="list_deleted",
        )

        await cancel_invitation_deliveries(
            database,
            select(Invitation.id).where(Invitation.list_id == list_id),
        )

        await record_soft_deletion(
            database,
            target_type="list",
            target_id=list_id,
            actor_id=current_user.id,
            values=values,
            reason="list_deleted",
            list_id=list_id,
            team_id=task_list.team_id,
            data={"owner_id": task_list.owner_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
