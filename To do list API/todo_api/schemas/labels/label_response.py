from pydantic import BaseModel, ConfigDict

class LabelResponse(BaseModel):
    id: int
    name: str
    color: str
    owner_id: int | None
    team_id: int | None
    version: int
    created_at: int
    updated_at: int

    model_config = ConfigDict(from_attributes=True)