from typing import Annotated

from fastapi import APIRouter, Query

from todo_api.schemas.tasks.task_search_query import TaskSearchQuery
from todo_api.schemas.tasks.task_search_response import TaskSearchResponse
from todo_api.services.tasks.search.search_tasks import (
    search_tasks as search_tasks_service,
)

from .dependencies import CurrentUser, DatabaseSession


router = APIRouter()


@router.get(
    "/search",
    response_model=TaskSearchResponse,
)
async def search_tasks(
    filters: Annotated[TaskSearchQuery, Query()],
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await search_tasks_service(
        database=database,
        current_user=current_user,
        filters=filters,
    )