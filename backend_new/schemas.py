from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100, strip_whitespace=True)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student", "instructor"] = "student"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role: Literal["student", "instructor", "admin"]

    model_config = ConfigDict(from_attributes=True)
