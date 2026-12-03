from typing import Annotated
from fastapi import APIRouter, Path

from todo_api.schemas.labels import LabelResponse, LabelUpdate
from todo_api.services.labels.update_label import (
    update_label as update_label_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.patch(
    "/{label_id}",
    response_model=LabelResponse,
)
async def update_label(
    label_id: Annotated[int, Path(gt=0)],
    label_data: LabelUpdate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await update_label_service(
        database=database,
        label_id=label_id,
        current_user=current_user,
        label_data=label_data,
    )