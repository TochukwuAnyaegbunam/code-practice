from fastapi import APIRouter

from todo_api.schemas.lists import (
    ListMemberResponse,
    ListMemberRoleUpdate,
)
from todo_api.services.lists.members.set_member_role import (
    set_member_role as set_member_role_service,
)

from .dependencies import CurrentUser, DatabaseSession

router = APIRouter()

@router.put(
    "/{list_id}/members/{user_id}",
    response_model=ListMemberResponse,
)
async def set_list_member_role(
    list_id: int,
    user_id: int,
    member_data: ListMemberRoleUpdate,
    database: DatabaseSession,
    current_user: CurrentUser,
):
    return await set_member_role_service(
        database=database,
        list_id=list_id,
        current_user=current_user,
        user_id=user_id,
        member_data=member_data,
    )