from typing import Annotated, Literal
from fastapi import APIRouter, Query

from todo_api.schemas.lists import PageResponseList
from todo_api.services.lists.record_list import record_lists
from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.get("/", response_model=PageResponseList)
async def record_task_lists(
    database: DatabaseSession,
    current_user: CurrentUser,
    state: Literal["active", "archived", "all"] = "active",
    team_id: Annotated[int | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await record_lists(
        database,
        current_user,
        state,
        team_id,
        limit,
        offset,
    )