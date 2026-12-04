from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.user import User
from todo_api.services.invitations.exceptions import InvitationConflictError


async def lock_invitation_actor(
    database: AsyncSession,
    current_user: User,
) -> None:
    statement = update(User).where(
        User.id == current_user.id,
        User.email == current_user.email,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        statement = statement.where(
            User.is_admin.is_(True),
        )

    result = await database.execute(
        statement.values(
            token_version=User.token_version,
        ),
        execution_options={"synchronize_session": False},
    )

    if result.rowcount != 1:
        raise InvitationConflictError()