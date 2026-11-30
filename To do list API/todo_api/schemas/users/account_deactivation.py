from pydantic import BaseModel, ConfigDict, Field

class AccountDeactivation(BaseModel):
    current_password: str = Field(min_length=1, repr=False)

    model_config = ConfigDict(extra="forbid")