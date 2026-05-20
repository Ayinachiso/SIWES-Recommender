from pydantic import BaseModel, EmailStr, Field

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RegisterResponse(BaseModel):
    message: str
    user_id: int


class LoginResponse(BaseModel):
    message: str
    user_id: int
    role: str
    access_token: str
    token_type: str


class CurrentUserResponse(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool