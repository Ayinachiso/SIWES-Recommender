from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth_schema import (
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
)
from app.services.auth_service import register_user, login_user
from app.services.auth_guard import get_current_user
from app.database.db import get_db
from app.utils.jwt import create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db, request.full_name, request.email, request.password)

    return {
        "message": "User registered successfully",
        "user_id": user.id
    }


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = login_user(db, request.email, request.password)
    access_token = create_access_token(subject=str(user.id), role=user.role)

    return {
        "message": "Login successful",
        "user_id": user.id,
        "role": user.role,
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=CurrentUserResponse)
def me(current_user: User = Depends(get_current_user)):
    return {
        "user_id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "role": current_user.role,
        "is_active": current_user.is_active,
    }