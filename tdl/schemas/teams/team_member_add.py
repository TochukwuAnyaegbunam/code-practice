from pydantic import BaseModel, ConfigDict, EmailStr


class TeamMemberAdd(BaseModel):
    email: EmailStr

    model_config = ConfigDict(extra="forbid")
