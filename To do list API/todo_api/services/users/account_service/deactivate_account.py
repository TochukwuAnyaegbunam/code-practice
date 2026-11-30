from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import password_verification
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.user import User
from todo_api.schemas.users.account_deactivation import AccountDeactivation
from todo_api.services.transactions import commit_changes
from todo_api.services.users.exceptions import CredentialConflictError, InvalidCurrentPasswordError
from todo_api.enums.task_status import TaskStatus

async def deactivate_account(
    database: AsyncSession,
    current_user: User,
    account_data: AccountDeactivation,
) -> None:
    user_id = current_user.id
    password_hash = current_user.password
    token_version = current_user.token_version
    password_matches = await password_verification(
        account_data.current_password,
        password_hash,
    )

    if not password_matches:
        raise InvalidCurrentPasswordError()

    now = int(datetime.now(timezone.utc).timestamp())

    statement = (
        update(User).where(
            User.id == user_id,
            User.is_active.is_(True),
            User.password == password_hash,
            User.token_version == token_version,
        ).values(
            is_active=False,
            deactivated_at=now,
            token_version=User.token_version + 1,
        )
    )

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise CredentialConflictError(
                "Your account changed during this request. "
                "Log in again and retry."
            )

        await database.execute(
            update(NotificationDelivery).where(
                NotificationDelivery.user_id == user_id,
                NotificationDelivery.status.in_(
                    ("pending", "processing")
                ),
            ).values(
                status="cancelled",
                lock_token=None,
                locked_until=None,
                last_error="Recipient account was deactivated",
            ),

            execution_options={"synchronize_session": False},
        )

        await commit_changes(database)
    except (SQLAlchemyError, CredentialConflictError):
        await database.rollback()
        raise