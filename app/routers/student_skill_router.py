from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.student_skill_schema import (
    AddStudentSkills,
    RemoveStudentSkills,
    ReplaceStudentSkills,
    SkillRemoveResponse,
    SkillReplaceResponse,
)
from app.services.auth_guard import get_current_user
from app.services.student_skill_service import (
    add_student_skills,
    remove_student_skills,
    replace_student_skills,
)
from app.database.db import get_db

router = APIRouter(prefix="/student-skills", tags=["Student Skills"])

@router.post("/")
def add_skills(
    request: AddStudentSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_student_skills(db, current_user.id, request.skill_ids)

    return {
        "message": "Student skills processed successfully",
        **result
    }


@router.put("/", response_model=SkillReplaceResponse)
def replace_skills(
    request: ReplaceStudentSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = replace_student_skills(db, current_user.id, request.skill_ids)
    return {
        "message": "Student skills replaced successfully",
        **result,
    }


@router.delete("/", response_model=SkillRemoveResponse)
def remove_skills(
    request: RemoveStudentSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_student_skills(db, current_user.id, request.skill_ids)
    return {
        "message": "Student skills removed successfully",
        **result,
    }