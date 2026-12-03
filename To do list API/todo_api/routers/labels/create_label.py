from fastapi import APIRouter, status

from todo_api.schemas.labels import LabelCreate, LabelResponse
from todo_api.services.labels.create_label import (
    create_label as create_label_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.post(
    "/",
    response_model=LabelResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_label(
    label_data: LabelCreate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await create_label_service(
        database=database,
        current_user=current_user,
        label_data=label_data,
    )