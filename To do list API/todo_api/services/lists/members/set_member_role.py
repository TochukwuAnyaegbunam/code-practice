from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.schemas.lists.list_member_role_update import ListMemberRoleUpdate
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.lists.exceptions import (
    ListMemberNotEligibleError,
    ListOwnerRoleError,
)
from todo_api.services.lists.mutations import apply_list_change
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.transactions import commit_changes

async def set_member_role(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    user_id: int,
    member_data: ListMemberRoleUpdate,
) -> dict[str, object]:
    task_list = await get_managed_list(
        database,
        list_id,
        current_user,
    )

    try:
        await apply_list_change(
            database,
            task_list,
            current_user,
            {},
        )

        if user_id == task_list.owner_id:
            raise ListOwnerRoleError()

        eligible_user = select(User).where(
            User.id == user_id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )

        if task_list.team_id is not None:
            team_member = select(TeamMembers.user_id).where(
                TeamMembers.team_id == task_list.team_id,
                TeamMembers.user_id == user_id,
            ).exists()

            eligible_user = eligible_user.where(team_member)

        member = await database.scalar(eligible_user)

        if member is None:
            raise ListMemberNotEligibleError()

        previous_role = await database.scalar(
            select(TaskListMember.role).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id == user_id,
            )
        )

        statement = (
            insert(TaskListMember).values(
                list_id=list_id,
                user_id=user_id,
                role=member_data.role,
                created_at=int(datetime.now(timezone.utc).timestamp()),
            ).on_conflict_do_update(
                index_elements=["list_id", "user_id"],
                set_={"role": member_data.role},
            )
        )

        await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if previous_role != member_data.role:
            await record_activity(
                database,
                action=(
                    "list.member_added"
                    if previous_role is None
                    else "list.member_role_changed"
                ),
                actor_id=current_user.id,
                list_id=list_id,
                data={
                    "user_id": user_id,
                    "previous_explicit_role": previous_role,
                    "explicit_role": member_data.role,
                },
            )

            await record_audit(
                database,
                action=(
                    "list.member_added"
                    if previous_role is None
                    else "list.member_role_changed"
                ),
                target_type="user",
                target_id=user_id,
                actor_id=current_user.id,
                list_id=list_id,
                team_id=task_list.team_id,
                data={
                    "previous_explicit_role": previous_role,
                    "explicit_role": member_data.role,
                },
            )

        response = {
            "user_id": member.id,
            "username": member.username,
            "role": member_data.role,
        }

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise
