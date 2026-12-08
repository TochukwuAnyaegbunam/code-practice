from datetime import datetime, timezone
from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.list_role import ListRole
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.schemas.lists.list_ownership_transfer import ListOwnershipTransfer
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.lists.exceptions import (
    ListConflictError,
    ListOwnerNotEligibleError,
)
from todo_api.services.lists.mutations import apply_list_change
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.lists.transfer_personal_list_tasks import (
    transfer_personal_list_tasks,
)
from todo_api.services.transactions import commit_changes

async def transfer_list_ownership(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    transfer_data: ListOwnershipTransfer,
) -> TaskList:
    task_list = await get_managed_list(
        database,
        list_id,
        current_user,
    )

    old_owner_id = task_list.owner_id
    new_owner_id = transfer_data.new_owner_id
    actor_id = current_user.id

    if old_owner_id == new_owner_id:
        return task_list

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {},
        )

        eligible_owner = select(User.id).where(
            User.id == new_owner_id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )

        if task_list.team_id is None:
            has_access = select(TaskListMember.user_id).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id == new_owner_id,
            ).exists()
        else:
            has_access = select(TeamMembers.user_id).where(
                TeamMembers.team_id == task_list.team_id,
                TeamMembers.user_id == new_owner_id,
            ).exists()

        eligible_owner = eligible_owner.where(has_access)

        if await database.scalar(eligible_owner) is None:
            raise ListOwnerNotEligibleError()

        new_owner_previous_role = await database.scalar(
            select(TaskListMember.role).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id == new_owner_id,
            )
        )

        statement = (
            update(TaskList).where(
                TaskList.id == list_id,
                TaskList.owner_id == old_owner_id,
                TaskList.version == task_list.version,
                eligible_owner.exists(),
            ).values(
                owner_id=new_owner_id,
                updated_at=TaskList.updated_at,
            )
        )

        changed = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if changed.rowcount != 1:
            raise ListConflictError()

        await database.execute(
            delete(TaskListMember).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id.in_(
                    (old_owner_id, new_owner_id)
                ),
            ),
            execution_options={"synchronize_session": False},
        )

        keep_old_owner = task_list.team_id is None

        if not keep_old_owner:
            keep_old_owner = await database.scalar(
                select(TeamMembers.user_id).where(
                    TeamMembers.team_id == task_list.team_id,
                    TeamMembers.user_id == old_owner_id,
                )
            ) is not None

        if keep_old_owner:
            await database.execute(
                insert(TaskListMember).values(
                    list_id=list_id,
                    user_id=old_owner_id,
                    role=ListRole.EDITOR.value,
                    created_at=int(datetime.now(timezone.utc).timestamp()),
                )
            )

        if task_list.team_id is None:
            await transfer_personal_list_tasks(
                database,
                list_id,
                old_owner_id,
                new_owner_id,
                actor_id,
            )

        await database.refresh(task_list)
        await record_activity(
            database,
            action="list.ownership_transferred",
            actor_id=actor_id,
            list_id=list_id,
            data={
                "before": {"owner_id": old_owner_id},
                "after": {"owner_id": new_owner_id},
                "previous_owner_explicit_role": (
                    ListRole.EDITOR.value if keep_old_owner else None
                ),
            },
        )
        await record_audit(
            database,
            action="list.ownership_transferred",
            target_type="list",
            target_id=list_id,
            actor_id=actor_id,
            list_id=list_id,
            team_id=task_list.team_id,
            data={
                "before": {
                    "owner_id": old_owner_id,
                    "new_owner_explicit_role": new_owner_previous_role,
                },
                "after": {
                    "owner_id": new_owner_id,
                    "previous_owner_explicit_role": (
                        ListRole.EDITOR.value if keep_old_owner else None
                    ),
                    "new_owner_explicit_role": None,
                },
            },
        )
        await commit_changes(database)

        return task_list

    except BaseException:
        await database.rollback()
        raise
