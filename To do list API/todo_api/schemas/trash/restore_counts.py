from pydantic import BaseModel, Field


class RestoreCounts(BaseModel):
    teams: int = Field(default=0, ge=0)
    lists: int = Field(default=0, ge=0)
    tasks: int = Field(default=0, ge=0)
    comments: int = Field(default=0, ge=0)
    attachments: int = Field(default=0, ge=0)
