from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.authentication import get_current_user
from todo_api.database import get_async_database
from todo_api.models.user import User
from todo_api.schemas.lists.list_date_range_query import ListDateRangeQuery
from todo_api.schemas.lists.list_date_range_summary_response import (
    ListDateRangeSummaryResponse,
)
from todo_api.services.lists.get_list_date_range_summary import (
    get_list_date_range_summary as get_list_date_range_summary_service,
)


router = APIRouter()


@router.get(
    "/{list_id}/summary/range",
    response_model=ListDateRangeSummaryResponse,
)
async def get_list_date_range_summary(
    list_id: Annotated[int, Path(gt=0)],
    date_range: Annotated[ListDateRangeQuery, Query()],
    database: Annotated[
        AsyncSession,
        Depends(get_async_database),
    ],
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
):
    return await get_list_date_range_summary_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        date_range=date_range,
    )