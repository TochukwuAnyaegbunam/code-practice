from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from tdl.models.task_list_member import TaskListMember
from tdl.models.user import User
from tdl.services.lists.exceptions import ListOwnerRoleError
from tdl.services.lists.mutations import apply_list_change
from tdl.services.lists.permissions import get_managed_list
from tdl.services.transactions import commit_changes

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

        await database.execute(
            delete(TaskListMember).where(
                TaskListMember.list_id == list_id,
                TaskListMember.user_id == user_id,
            ),
            execution_options={"synchronize_session": False},
        )

        await commit_changes(database)

    except Exception:
        await database.rollback()
        raise