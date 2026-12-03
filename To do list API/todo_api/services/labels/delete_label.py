from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.user import User
from todo_api.services.labels.exceptions import LabelConflictError
from todo_api.services.labels.label_actor_filter import label_actor_filter
from todo_api.services.labels.permissions import (
    get_managed_label,
    label_management_filter,
)
from todo_api.services.transactions import commit_changes

async def delete_label(
    database: AsyncSession,
    label_id: int,
    current_user: User,
    *,
    version: int,
) -> None:
    try:
        await get_managed_label(
            database,
            label_id,
            current_user,
        )

        result = await database.execute(
            delete(Label).where(
                Label.id == label_id,
                Label.version == version,
                label_management_filter(current_user),
                label_actor_filter(current_user),
            ),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise LabelConflictError()

        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise