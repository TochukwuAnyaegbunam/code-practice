from datetime import datetime, timezone

from sqlalchemy import update, and_, or_, select, delete, func
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import password_verification
from todo_api.services.audit import record_audit
from todo_api.services.audit.record_account_deletions import record_account_deletions
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.user import User
from todo_api.models.task import Tasks
from todo_api.models.team_members import TeamMembers
from todo_api.models.avatar_cleanup import AvatarCleanup
from todo_api.models.notifications import Notification
from todo_api.models.teams import Team
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.notifications.purge_comment_notifications import purge_comment_notifications
from todo_api.schemas.users.account_deletion import AccountDeletion
from todo_api.services.transactions import commit_changes
from todo_api.services.users.exceptions import (
    CredentialConflictError, 
    InvalidCurrentPasswordError, 
    AccountDeletionBlockedError
)
from todo_api.services.invitations.cleanup_account_invitations import (
    cleanup_account_invitations,
)


async def delete_account(
    database: AsyncSession,
    current_user: User,
    account_data: AccountDeletion,
) -> None:
    user_id = current_user.id
    email = current_user.email
    password_hash = current_user.password
    token_version = current_user.token_version

    if not await password_verification(
        account_data.current_password,
        password_hash,
    ):
        raise InvalidCurrentPasswordError()

    now = int(datetime.now(timezone.utc).timestamp())

    personal_task = and_(
        Tasks.team_id.is_(None),
        Tasks.owner_id == user_id,
        Tasks.user_id == user_id,
    )

    try:
        result = await database.execute(update(User).where(
                User.id == user_id,
                User.is_active.is_(True),
                User.password == password_hash,
                User.token_version == token_version,
            ).values(
                is_active=False,
                token_version=User.token_version + 1,
            ).returning(User.avatar_key),
            execution_options={"synchronize_session": False},
        )

        account_row = result.one_or_none()

        if account_row is None:
            raise CredentialConflictError(
                "Your account changed during this request. "
                "Log in again and retry."
            )

        avatar_key = account_row[0]
        
        owned_team_id = await database.scalar(select(Team.id)
        .where(Team.creator_id == user_id).limit(1)
        )
        lists_with_members = select(TaskListMember.list_id)

        owned_shared_list_id = await database.scalar(
            select(TaskList.id).where(
                TaskList.owner_id == user_id,
                or_(
                    TaskList.team_id.is_not(None),
                    TaskList.id.in_(lists_with_members),
                ),
            ).limit(1)
        )

        if owned_shared_list_id is not None:
            raise AccountDeletionBlockedError(
                "Transfer ownership of your shared lists before "
                "deleting your account."
            )

        if owned_team_id is not None:
            raise AccountDeletionBlockedError(
                "Transfer ownership of your teams before "
                "deleting your account."
            )

        shared_task_id = await database.scalar(select(Tasks.id).where(
                or_(
                    Tasks.owner_id == user_id,
                    Tasks.user_id == user_id,
                ),
                ~personal_task,
            ).limit(1)
        )

        if shared_task_id is not None:
            raise AccountDeletionBlockedError(
                "Transfer task ownership and reassign shared "
                "tasks before deleting your account."
            )

        await record_account_deletions(
            database,
            user_id=user_id,
            email=email,
            task_ids=select(Tasks.id).where(personal_task),
            has_avatar=avatar_key is not None,
        )

        await cleanup_account_invitations(
            database,
            user_id=user_id,
            email=email,
        )

        await purge_comment_notifications(
            database,
            select(TaskComment.id).where(
                TaskComment.author_id == user_id,
            ),
        )

        personal_task_ids = select(Tasks.id).where(personal_task)

        await queue_attachment_cleanup(
            database,
            select(TaskAttachment.storage_key).where(
                or_(
                    TaskAttachment.uploader_id == user_id,
                    TaskAttachment.task_id.in_(personal_task_ids),
                ),
            ),
        )

        for model in (NotificationDelivery, Notification):
            await database.execute(delete(model).where(
                    or_(
                        model.user_id == user_id,
                        model.data["task_id"].as_integer().in_(personal_task_ids),
                    )
                ),
                execution_options={"synchronize_session": False},
            )

            for field in ("actor_id", "assignee_id", "creator_id", "owner_id"):
                await database.execute(update(model).where(
                        model.data[field].as_integer() == user_id,
                    ).values(
                        data=func.json_remove(
                            model.data,
                            f"$.{field}",
                        )
                    ),
                    execution_options={"synchronize_session": False},
                )

        await database.execute(
            delete(Tasks).where(personal_task),
            execution_options={"synchronize_session": False},
        )

        await database.execute(
            delete(TaskList).where(
                TaskList.owner_id == user_id,
                TaskList.team_id.is_(None),
            ),
            execution_options={"synchronize_session": False},
        )

        await database.execute(
            delete(TeamMembers).where(
                TeamMembers.user_id == user_id,
            ),
            execution_options={"synchronize_session": False},
        )

        await database.execute(
            update(Tasks)
            .where(Tasks.creator_id == user_id)
            .values(creator_id=None),
            execution_options={"synchronize_session": False},
        )

        if avatar_key is not None:
            await database.execute(sqlite_insert(AvatarCleanup).values(
                    avatar_key=avatar_key,
                    available_at=now,
                    attempts=0,
                ).on_conflict_do_nothing(
                    index_elements=["avatar_key"],
                )
            )

        result = await database.execute(
            delete(User).where(
                User.id == user_id,
                User.is_active.is_(False),
                User.token_version == token_version + 1,
            ),

            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise CredentialConflictError(
                "Your account changed during deletion. Please retry."
            )

        await record_audit(
            database,
            action="user.deleted",
            target_type="user",
            target_id=user_id,
            actor_id=user_id,
        )

        await commit_changes(database)

    except IntegrityError as error:
        await database.rollback()

        if (
            getattr(error.orig, "sqlite_errorname", "")
            == "SQLITE_CONSTRAINT_FOREIGNKEY"
        ):
            raise AccountDeletionBlockedError(
                "Related records still reference your account."
            ) from error

        raise

    except BaseException:
        await database.rollback()
        raise
