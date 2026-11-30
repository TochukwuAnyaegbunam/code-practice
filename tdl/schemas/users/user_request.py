from pydantic import BaseModel, EmailStr, Field


class UserRequest(BaseModel):
    username:str=Field(min_length=8,max_length=20)
    email:EmailStr
    password:str=Field(min_length=8)
