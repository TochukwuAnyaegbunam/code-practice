from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_comment import TaskComment
from todo_api.models.user import User
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.soft_delete.cancel_deleted_resource_notifications import (
    cancel_deleted_resource_notifications,
)
from todo_api.services.soft_delete.comment_is_live import comment_is_live
from todo_api.services.soft_delete.get_soft_delete_values import get_soft_delete_values
from todo_api.services.soft_delete.record_soft_deletion import record_soft_deletion
from todo_api.services.transactions import commit_changes

from .exceptions import CommentConflictError, CommentNotFoundError
from .lock_comment_task import lock_comment_task


async def delete_comment(
    database: AsyncSession,
    task_id: int,
    comment_id: int,
    current_user: User,
) -> None:
    try:
        task = await lock_comment_task(database, task_id, current_user)

        comment = await database.scalar(
            select(TaskComment)
            .where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
                comment_is_live(),
            )
            .execution_options(populate_existing=True)
        )

        if comment is None:
            raise CommentNotFoundError()

        if (
            comment.author_id != current_user.id
            and not current_user.is_admin
            and task.list_id is not None
        ):
            await get_managed_list(database, task.list_id, current_user)

        values = get_soft_delete_values(current_user.id)

        result = await database.execute(
            update(TaskComment)
            .where(
                TaskComment.id == comment_id,
                TaskComment.task_id == task_id,
                TaskComment.version == comment.version,
                comment_is_live(),
            )
            .values(
                **values,
                version=TaskComment.version + 1,
                updated_at=values["deleted_at"],
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise CommentConflictError()

        await cancel_deleted_resource_notifications(
            database,
            comment_ids=select(TaskComment.id).where(TaskComment.id == comment_id),
            cancelled_at=values["deleted_at"],
            reason="Comment was soft-deleted",
        )

        await record_soft_deletion(
            database,
            target_type="comment",
            target_id=comment_id,
            actor_id=current_user.id,
            values=values,
            reason="comment_deleted",
            list_id=task.list_id,
            team_id=task.team_id,
            task_id=task_id,
            data={"comment_id": comment_id},
        )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
