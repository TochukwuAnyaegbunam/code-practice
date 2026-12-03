from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.user import User
from todo_api.schemas.labels import LabelUpdate
from todo_api.services.labels.exceptions import LabelConflictError
from todo_api.services.labels.label_actor_filter import label_actor_filter
from todo_api.services.labels.permissions import (
    get_managed_label,
    label_management_filter,
)
from todo_api.services.transactions import commit_changes

async def update_label(
    database: AsyncSession,
    label_id: int,
    current_user: User,
    label_data: LabelUpdate,
) -> Label:
    try:
        label = await get_managed_label(
            database,
            label_id,
            current_user,
        )

        changes = label_data.model_dump(
            exclude_unset=True,
            exclude={"version"},
        )

        if "name" in changes:
            changes["name_key"] = label_data.name.casefold()

        changes["version"] = Label.version + 1

        result = await database.execute(
            update(Label).where(
                Label.id == label_id,
                Label.version == label_data.version,
                label_management_filter(current_user),
                label_actor_filter(current_user),
            ).values(**changes),
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise LabelConflictError()

        await database.refresh(label)
        await commit_changes(database)

        return label

    except IntegrityError as error:
        await database.rollback()

        if (
            getattr(error.orig, "sqlite_errorcode", None)
            == SQLITE_CONSTRAINT_UNIQUE
        ):
            raise LabelConflictError(
                "A label with this name already exists in this catalogue."
            ) from error

        raise

    except BaseException:
        await database.rollback()
        raise