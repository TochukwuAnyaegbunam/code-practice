from pydantic import BaseModel, ConfigDict


class TeamResponse(BaseModel):
    id: int
    name: str
    creator_id: int

    model_config = ConfigDict(from_attributes=True)
