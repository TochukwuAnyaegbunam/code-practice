from pydantic import BaseModel, ConfigDict, Field

class AccountReactivation(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, repr=False)

    model_config = ConfigDict(extra="forbid")