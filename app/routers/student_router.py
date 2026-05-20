from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.student_schema import (
    CreateStudentProfile,
    StudentProfileCreateResponse,
    StudentProfileUpdateResponse,
    UpdateStudentProfile,
)
from app.services.auth_guard import get_current_user
from app.services.student_service import create_student_profile, update_student_profile
from app.database.db import get_db

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/profile", response_model=StudentProfileCreateResponse, status_code=status.HTTP_201_CREATED)
def create_profile(
    request: CreateStudentProfile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    student = create_student_profile(
        db,
        current_user.id,
        request.matric_no,
        request.department_id,
        request.level
    )

    return {
        "message": "Student profile created",
        "student_id": student.id
    }


@router.put("/profile", response_model=StudentProfileUpdateResponse)
def update_profile(
    request: UpdateStudentProfile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = update_student_profile(
        db,
        current_user.id,
        request.matric_no,
        request.department_id,
        request.level,
    )

    return {
        "message": "Student profile updated",
        "student_id": student.id,
    }