from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.label import Label
from todo_api.models.user import User
from todo_api.schemas.labels import LabelListResponse
from todo_api.services.labels.permissions import label_visibility_filter
from todo_api.services.teams.permissions import get_accessible_team

async def list_labels(
    database: AsyncSession,
    current_user: User,
    *,
    team_id: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> LabelListResponse:
    conditions = [
        label_visibility_filter(current_user),
    ]

    if team_id is None:
        conditions.extend(
            [
                Label.team_id.is_(None),
                Label.owner_id == current_user.id,
            ]
        )

    else:
        await get_accessible_team(
            database,
            team_id,
            current_user,
        )

        conditions.append(Label.team_id == team_id)

    total = await database.scalar(
        select(func.count(Label.id)).where(*conditions)
    )

    result = await database.scalars(
        select(Label).where(*conditions)
        .order_by(Label.name_key, Label.id).limit(limit).offset(offset)
    )

    return LabelListResponse(
        items=list(result.all()),
        total=total or 0,
        limit=limit,
        offset=offset,
    )