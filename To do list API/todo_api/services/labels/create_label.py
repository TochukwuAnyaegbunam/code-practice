from datetime import datetime, timezone
from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import insert, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.schemas.labels import LabelCreate
from todo_api.services.labels.exceptions import LabelConflictError
from todo_api.services.labels.label_actor_filter import label_actor_filter
from todo_api.services.labels.permissions import (
    require_label_creation_permission,
)
from todo_api.services.transactions import commit_changes

async def create_label(
    database: AsyncSession,
    current_user: User,
    label_data: LabelCreate,
) -> Label:
    try:
        await require_label_creation_permission(
            database,
            current_user,
            label_data.team_id,
        )

        now = int(datetime.now(timezone.utc).timestamp())

        owner_id = (
            current_user.id
            if label_data.team_id is None
            else None
        )

        values = select(
            literal(label_data.name),
            literal(label_data.name.casefold()),
            literal(label_data.color),
            literal(owner_id),
            literal(label_data.team_id),
            literal(0),
            literal(now),
            literal(now),
        ).where(
            label_actor_filter(current_user),
        )

        if label_data.team_id is not None:
            allowed_team = select(Team.id).where(
                Team.id == label_data.team_id,
                team_is_live(),
            )

            if not current_user.is_admin:
                allowed_team = allowed_team.join(
                    TeamMembers,
                    TeamMembers.team_id == Team.id,
                ).where(
                    Team.creator_id == current_user.id,
                    TeamMembers.user_id == current_user.id,
                )

            values = values.where(allowed_team.exists())

        statement = insert(Label).from_select(
            [
                "name",
                "name_key",
                "color",
                "owner_id",
                "team_id",
                "version",
                "created_at",
                "updated_at",
            ],
            values,
        ).returning(Label)

        label = await database.scalar(statement)

        if label is None:
            raise LabelConflictError()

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
