from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.invitation import Invitation
from todo_api.models.notifications import Notification
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.user import User
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.audit import record_audit
from todo_api.services.audit.record_task_deletions import record_task_deletions
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.lists.exceptions import ListConflictError
from todo_api.services.lists.permissions import (
    get_managed_list,
    list_management_filter,
    list_visibility_filter,
)
from todo_api.services.transactions import commit_changes

async def delete_list(
    database: AsyncSession,
    list_id: int,
    current_user: User,
) -> None:
    task_list = await get_managed_list(database, list_id, current_user)
    task_ids = select(Tasks.id).where(Tasks.list_id == list_id)
    
    try:
        for model in (NotificationDelivery, Notification):
            await database.execute(
                delete(model).where(
                    model.data["task_id"].as_integer().in_(task_ids),
                ),
                execution_options={"synchronize_session": False},
            )

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                TaskAttachment.task_id.in_(task_ids),
            ),
        )

        await record_task_deletions(
            database,
            task_ids=task_ids,
            actor_id=current_user.id,
            reason="list_deleted",
        )

        memberships = await database.execute(
            select(TaskListMember.user_id, TaskListMember.role).where(
                TaskListMember.list_id == list_id,
            )
        )

        for user_id, previous_role in memberships.all():
            await record_audit(
                database,
                action="list.member_removed",
                target_type="user",
                target_id=user_id,
                actor_id=current_user.id,
                list_id=list_id,
                team_id=task_list.team_id,
                data={
                    "reason": "list_deleted",
                    "previous_explicit_role": previous_role,
                    "explicit_role": None,
                },
            )

        invitations = await database.execute(
            select(Invitation.id, Invitation.status).where(
                Invitation.list_id == list_id,
            )
        )

        for invitation_id, previous_status in invitations.all():
            await record_audit(
                database,
                action="invitation.deleted",
                target_type="invitation",
                target_id=invitation_id,
                actor_id=current_user.id,
                list_id=list_id,
                team_id=task_list.team_id,
                data={"reason": "list_deleted", "previous_status": previous_status},
            )

        result = await database.execute(
            delete(TaskList).where(
                TaskList.id == list_id,
                TaskList.version == task_list.version,
                list_visibility_filter(current_user),
                list_management_filter(current_user),
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise ListConflictError()

        await record_audit(
            database,
            action="list.deleted",
            target_type="list",
            target_id=list_id,
            actor_id=current_user.id,
            list_id=list_id,
            team_id=task_list.team_id,
            data={"owner_id": task_list.owner_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
