from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment

from .record_audit import record_audit


async def record_task_deletions(
    database: AsyncSession,
    *,
    task_ids: Select,
    actor_id: int,
    reason: str,
    deleted_user_id: int | None = None,
) -> None:
    tasks = await database.execute(
        select(
            Tasks.id,
            Tasks.list_id,
            Tasks.team_id,
            Tasks.parent_task_id,
        ).where(Tasks.id.in_(task_ids)).order_by(Tasks.id)
    )

    for task_id, list_id, team_id, parent_task_id in tasks.all():
        await record_audit(
            database,
            action="task.deleted",
            target_type="task",
            target_id=task_id,
            actor_id=actor_id,
            list_id=list_id,
            team_id=team_id,
            data={"reason": reason, "parent_task_id": parent_task_id},
        )

    comment_scope = TaskComment.task_id.in_(task_ids)
    attachment_scope = TaskAttachment.task_id.in_(task_ids)

    if deleted_user_id is not None:
        comment_scope = or_(comment_scope, TaskComment.author_id == deleted_user_id)
        attachment_scope = or_(
            attachment_scope,
            TaskAttachment.uploader_id == deleted_user_id,
        )

    comments = await database.execute(
        select(TaskComment.id, Tasks.id, Tasks.list_id, Tasks.team_id)
        .join(Tasks, Tasks.id == TaskComment.task_id)
        .where(comment_scope)
        .order_by(TaskComment.id)
    )

    for comment_id, task_id, list_id, team_id in comments.all():
        await record_audit(
            database,
            action="task.comment_deleted",
            target_type="comment",
            target_id=comment_id,
            actor_id=actor_id,
            list_id=list_id,
            team_id=team_id,
            data={"reason": reason, "task_id": task_id},
        )

    attachments = await database.execute(
        select(TaskAttachment.id, Tasks.id, Tasks.list_id, Tasks.team_id)
        .join(Tasks, Tasks.id == TaskAttachment.task_id)
        .where(attachment_scope)
        .order_by(TaskAttachment.id)
    )

    for attachment_id, task_id, list_id, team_id in attachments.all():
        await record_audit(
            database,
            action="task.attachment_deleted",
            target_type="attachment",
            target_id=attachment_id,
            actor_id=actor_id,
            list_id=list_id,
            team_id=team_id,
            data={"reason": reason, "task_id": task_id},
        )
