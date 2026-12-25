
from pydantic import BaseModel, EmailStr, Field
from typing import Literal


# Student and Instructor Registration
class UserRegister(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student", "instructor"]


# User Login
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# User Response
class UserResponse(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role: str
