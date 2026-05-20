from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.student_profile_extension_schema import (
    AddStudentFreeTextSkills,
    AddStudentPreferredCities,
    AddStudentPreferredIndustries,
    AddStudentTools,
    FreeTextSkillUpdateResponse,
    FreeTextSkillRemoveResponse,
    FreeTextSkillReplaceResponse,
    ListUpdateResponse,
    ListRemoveResponse,
    ListReplaceResponse,
    RemoveStudentFreeTextSkills,
    RemoveStudentPreferredCities,
    RemoveStudentPreferredIndustries,
    RemoveStudentTools,
    ReplaceStudentFreeTextSkills,
    ReplaceStudentPreferredCities,
    ReplaceStudentPreferredIndustries,
    ReplaceStudentTools,
    StudentProfileDetailsResponse,
)
from app.services.auth_guard import get_current_user
from app.services.student_profile_extension_service import (
    add_student_free_text_skills,
    add_student_preferred_cities,
    add_student_preferred_industries,
    add_student_tools,
    get_student_profile_details,
    remove_student_free_text_skills,
    remove_student_preferred_cities,
    remove_student_preferred_industries,
    remove_student_tools,
    replace_student_free_text_skills,
    replace_student_preferred_cities,
    replace_student_preferred_industries,
    replace_student_tools,
)

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/profile", response_model=StudentProfileDetailsResponse)
def get_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_student_profile_details(db, current_user.id)


@router.post("/tools", response_model=ListUpdateResponse)
def add_tools(
    request: AddStudentTools,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_student_tools(db, current_user.id, request.tool_ids)
    return {
        "message": "Student tools processed successfully",
        **result,
    }


@router.put("/tools", response_model=ListReplaceResponse)
def replace_tools(
    request: ReplaceStudentTools,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = replace_student_tools(db, current_user.id, request.tool_ids)
    return {
        "message": "Student tools replaced successfully",
        **result,
    }


@router.delete("/tools", response_model=ListRemoveResponse)
def remove_tools(
    request: RemoveStudentTools,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_student_tools(db, current_user.id, request.tool_ids)
    return {
        "message": "Student tools removed successfully",
        **result,
    }


@router.post("/preferred-industries", response_model=ListUpdateResponse)
def add_preferred_industries(
    request: AddStudentPreferredIndustries,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_student_preferred_industries(db, current_user.id, request.industry_ids)
    return {
        "message": "Preferred industries processed successfully",
        **result,
    }


@router.put("/preferred-industries", response_model=ListReplaceResponse)
def replace_preferred_industries(
    request: ReplaceStudentPreferredIndustries,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = replace_student_preferred_industries(db, current_user.id, request.industry_ids)
    return {
        "message": "Preferred industries replaced successfully",
        **result,
    }


@router.delete("/preferred-industries", response_model=ListRemoveResponse)
def remove_preferred_industries(
    request: RemoveStudentPreferredIndustries,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_student_preferred_industries(db, current_user.id, request.industry_ids)
    return {
        "message": "Preferred industries removed successfully",
        **result,
    }


@router.post("/preferred-cities", response_model=ListUpdateResponse)
def add_preferred_cities(
    request: AddStudentPreferredCities,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_student_preferred_cities(db, current_user.id, request.city_ids)
    return {
        "message": "Preferred cities processed successfully",
        **result,
    }


@router.put("/preferred-cities", response_model=ListReplaceResponse)
def replace_preferred_cities(
    request: ReplaceStudentPreferredCities,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = replace_student_preferred_cities(db, current_user.id, request.city_ids)
    return {
        "message": "Preferred cities replaced successfully",
        **result,
    }


@router.delete("/preferred-cities", response_model=ListRemoveResponse)
def remove_preferred_cities(
    request: RemoveStudentPreferredCities,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_student_preferred_cities(db, current_user.id, request.city_ids)
    return {
        "message": "Preferred cities removed successfully",
        **result,
    }


@router.post("/free-text-skills", response_model=FreeTextSkillUpdateResponse)
def add_free_text_skills(
    request: AddStudentFreeTextSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_student_free_text_skills(db, current_user.id, request.skills)
    return {
        "message": "Free-text skills processed successfully",
        **result,
    }


@router.put("/free-text-skills", response_model=FreeTextSkillReplaceResponse)
def replace_free_text_skills(
    request: ReplaceStudentFreeTextSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = replace_student_free_text_skills(db, current_user.id, request.skills)
    return {
        "message": "Free-text skills replaced successfully",
        **result,
    }


@router.delete("/free-text-skills", response_model=FreeTextSkillRemoveResponse)
def remove_free_text_skills(
    request: RemoveStudentFreeTextSkills,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_student_free_text_skills(db, current_user.id, request.skills)
    return {
        "message": "Free-text skills removed successfully",
        **result,
    }
