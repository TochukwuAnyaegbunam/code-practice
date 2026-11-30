from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.schemas.tasks.comments import CommentResponse

from .read_comment_responses import read_comment_responses

async def get_comment(
    database: AsyncSession,
    task_id: int,
    comment_id: int,
    current_user: User,
) -> CommentResponse:
    responses = await read_comment_responses(
        database,
        task_id,
        current_user,
        comment_id=comment_id,
        limit=1,
    )

    return responses[0]