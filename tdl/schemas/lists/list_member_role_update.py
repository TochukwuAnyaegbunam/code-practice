from typing import Literal
from pydantic import BaseModel, ConfigDict

class ListMemberRoleUpdate(BaseModel):
    role: Literal["editor", "viewer"]
    model_config = ConfigDict(extra="forbid")