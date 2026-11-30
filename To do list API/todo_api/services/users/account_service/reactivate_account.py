from sqlalchemy import update, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import password_verification
from todo_api.models.user import User
from todo_api.models.task import Tasks
from todo_api.enums.task_status import TaskStatus
from todo_api.schemas.users.account_reactivation import AccountReactivation
from todo_api.services.transactions import commit_changes
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.users.exceptions import CredentialConflictError, EmailNotVerifiedError, InvalidCredentialsError
from todo_api.services.tasks.permissions import task_visibility_filter

async def reactivate_account(
    database: AsyncSession,
    account_data: AccountReactivation,
) -> None:
    user = await database.scalar(
        select(User).where(
            User.username == account_data.username,
        )
    )

    if user is None or not await password_verification(
        account_data.password,
        user.password,
    ):
        raise InvalidCredentialsError()

    if not user.email_verified:
        raise EmailNotVerifiedError(
            "Verify your email before reactivating your account"
        )

    if user.is_active:
        return

    user_id = user.id
    password_hash = user.password
    token_version = user.token_version

    statement = (update(User).where(
            User.id == user_id,
            User.is_active.is_(False),
            User.email_verified.is_(True),
            User.password == password_hash,
            User.token_version == token_version,
        ).values(
            is_active=True,
            deactivated_at=None,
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
                "Please retry reactivation."
            )

        task_statement = (update(Tasks).where(
                Tasks.user_id == user_id,
                Tasks.Status != TaskStatus.RESOLVED.value,
                or_(
                    Tasks.due_at.is_not(None),
                    Tasks.reminder_at.is_not(None),
                ),
                task_visibility_filter(user),
            ).values(
                schedule_version=Tasks.schedule_version + 1,
                updated_at=Tasks.updated_at,
            ).returning(Tasks)
        )

        tasks = await database.scalars(
            task_statement,
            execution_options={"synchronize_session": False},
        )

        for task in tasks.all():
            await sync_task_reminders(database, task)

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise