from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.user import User
from todo_api.schemas.tasks.attachments import AttachmentListResponse, AttachmentResponse
from todo_api.services.tasks.permissions import get_visible_task

from .visible_attachment_query import visible_attachment_query


async def list_attachments(
    database: AsyncSession,
    task_id: int,
    current_user: User,
) -> AttachmentListResponse:
    await get_visible_task(database, task_id, current_user)

    result = await database.scalars(
        visible_attachment_query(task_id, current_user).order_by(
            TaskAttachment.created_at,
            TaskAttachment.id,
        )
    )
    items = [AttachmentResponse.model_validate(item) for item in result.all()]

    return AttachmentListResponse(items=items, total=len(items))
