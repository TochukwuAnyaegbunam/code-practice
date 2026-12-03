from typing import Annotated
from fastapi import APIRouter, Path, Query, Response, status

from todo_api.services.labels.delete_label import (
    delete_label as delete_label_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.delete(
    "/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_label(
    label_id: Annotated[int, Path(gt=0)],
    database: DatabaseSession,
    current_user: CurrentUser,
    version: Annotated[
        int,
        Query(ge=0, description="The label's current version"),
    ],
) -> Response:
    await delete_label_service(
        database=database,
        label_id=label_id,
        current_user=current_user,
        version=version,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)