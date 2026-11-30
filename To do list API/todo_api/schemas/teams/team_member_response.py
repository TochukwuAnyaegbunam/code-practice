from pydantic import BaseModel, ConfigDict


class TeamMemberResponse(BaseModel):
    id: int
    username: str
    display_name: str | None

    model_config = ConfigDict(from_attributes=True)
