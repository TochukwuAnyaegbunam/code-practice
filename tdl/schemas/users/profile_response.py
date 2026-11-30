from pydantic import BaseModel, ConfigDict, EmailStr


class ProfileResponse(BaseModel):
    id:int
    username:str
    email:EmailStr
    display_name:str|None
    avatar_url:str|None=None
    timezone:str
    email_notifications:bool
    in_app_notifications:bool
    task_reminders:bool

    model_config=ConfigDict(from_attributes=True)
