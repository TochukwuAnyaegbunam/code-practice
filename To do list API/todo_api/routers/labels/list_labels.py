from typing import Annotated
from fastapi import APIRouter, Query

from todo_api.schemas.labels import LabelListResponse
from todo_api.services.labels.list_labels import (
    list_labels as list_labels_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.get(
    "/",
    response_model=LabelListResponse,
)
async def list_labels(
    database: DatabaseSession,
    current_user: CurrentUser,
    team_id: Annotated[int | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await list_labels_service(
        database=database,
        current_user=current_user,
        team_id=team_id,
        limit=limit,
        offset=offset,
    )