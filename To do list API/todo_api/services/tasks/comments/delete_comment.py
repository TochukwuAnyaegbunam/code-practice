from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.transactions import commit_changes
from todo_api.services.notifications.purge_comment_notifications import purge_comment_notifications


from .exceptions import CommentConflictError, CommentNotFoundError
from .lock_comment_task import lock_comment_task

async def delete_comment(
    database: AsyncSession,
    task_id: int,
    comment_id: int,
    current_user: User,
) -> None:
    try:
        task = await lock_comment_task(
            database,
            task_id,
            current_user,
        )

        comment = await database.scalar(
            select(TaskComment).where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
            ).execution_options(populate_existing=True)
        )

        if comment is None:
            raise CommentNotFoundError()

        if (
            comment.author_id != current_user.id
            and not current_user.is_admin
            and task.list_id is not None
        ):
            await get_managed_list(
                database,
                task.list_id,
                current_user,
            )

        result = await database.execute(
            delete(TaskComment).where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
                TaskComment.version == comment.version,
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise CommentConflictError()

        await purge_comment_notifications(
            database,
            [comment_id],
        )

        await record_activity(
            database,
            action="task.comment_deleted",
            actor_id=current_user.id,
            list_id=task.list_id,
            task_id=task_id,
            data={"comment_id": comment_id},
        )

        await record_audit(
            database,
            action="task.comment_deleted",
            target_type="comment",
            target_id=comment_id,
            actor_id=current_user.id,
            list_id=task.list_id,
            team_id=task.team_id,
            data={"task_id": task_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
