from pydantic import BaseModel
from tdl.enums.list_role import ListRole

class ListMemberResponse(BaseModel):
    user_id: int
    username: str
    role: ListRole