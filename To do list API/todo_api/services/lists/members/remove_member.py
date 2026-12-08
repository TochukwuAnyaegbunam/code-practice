from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.task_list_member import TaskListMember
from todo_api.models.user import User
from todo_api.services.activity import record_activity
from todo_api.services.audit import record_audit
from todo_api.services.lists.exceptions import ListOwnerRoleError
from todo_api.services.lists.mutations import apply_list_change
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.transactions import commit_changes

async def remove_member(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    user_id: int,
) -> None:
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

        previous_role = await database.scalar(
            delete(TaskListMember).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id == user_id,
            ).returning(TaskListMember.role),
            execution_options={"synchronize_session": False},
        )

        if previous_role is not None:
            await record_activity(
                database,
                action="list.member_removed",
                actor_id=current_user.id,
                list_id=list_id,
                data={
                    "user_id": user_id,
                    "previous_explicit_role": previous_role,
                    "explicit_role": None,
                },
            )

            await record_audit(
                database,
                action="list.member_removed",
                target_type="user",
                target_id=user_id,
                actor_id=current_user.id,
                list_id=list_id,
                team_id=task_list.team_id,
                data={
                    "previous_explicit_role": previous_role,
                    "explicit_role": None,
                },
            )

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise
