from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.city import City
from app.models.department import Department
from app.models.industry import Industry
from app.models.skill import Skill
from app.models.student import Student
from app.models.student_free_text_skill import StudentFreeTextSkill
from app.models.student_preferred_city import StudentPreferredCity
from app.models.student_preferred_industry import StudentPreferredIndustry
from app.models.student_skill import StudentSkill
from app.models.student_tool import StudentTool
from app.models.tool import Tool
from app.models.user import User


def _get_student_by_user_id(db: Session, user_id: int) -> Student:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )

    return student


def _validate_model_ids(db: Session, model, ids: list[int], label: str) -> None:
    existing_rows = db.query(model.id).filter(model.id.in_(ids)).all()
    existing_ids = {item_id for (item_id,) in existing_rows}
    missing_ids = sorted(set(ids) - existing_ids)

    if missing_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} IDs not found: {missing_ids}",
        )


def add_student_tools(db: Session, user_id: int, tool_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, Tool, tool_ids, "Tool")

    existing_rows = db.query(StudentTool.tool_id).filter(
        StudentTool.student_id == student.id,
        StudentTool.tool_id.in_(tool_ids),
    ).all()
    already_added_ids = sorted(tool_id for (tool_id,) in existing_rows)
    already_added_set = set(already_added_ids)

    added_ids: list[int] = []
    for tool_id in tool_ids:
        if tool_id in already_added_set:
            continue

        db.add(StudentTool(student_id=student.id, tool_id=tool_id))
        added_ids.append(tool_id)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add tools due to invalid references or duplicate entries",
        )

    return {
        "added_ids": added_ids,
        "already_added_ids": already_added_ids,
    }


def replace_student_tools(db: Session, user_id: int, tool_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    if tool_ids:
        _validate_model_ids(db, Tool, tool_ids, "Tool")

    existing_rows = db.query(StudentTool.tool_id).filter(
        StudentTool.student_id == student.id,
    ).all()
    existing_ids = {tool_id for (tool_id,) in existing_rows}
    desired_ids = set(tool_ids)

    to_add = sorted(desired_ids - existing_ids)
    to_remove = sorted(existing_ids - desired_ids)
    kept = sorted(existing_ids.intersection(desired_ids))

    if to_remove:
        db.query(StudentTool).filter(
            StudentTool.student_id == student.id,
            StudentTool.tool_id.in_(to_remove),
        ).delete(synchronize_session=False)

    for tool_id in to_add:
        db.add(StudentTool(student_id=student.id, tool_id=tool_id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to replace tools due to invalid references or duplicate entries",
        )

    return {
        "added_ids": to_add,
        "removed_ids": to_remove,
        "kept_ids": kept,
    }


def remove_student_tools(db: Session, user_id: int, tool_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, Tool, tool_ids, "Tool")

    existing_rows = db.query(StudentTool.tool_id).filter(
        StudentTool.student_id == student.id,
        StudentTool.tool_id.in_(tool_ids),
    ).all()
    linked_ids = {tool_id for (tool_id,) in existing_rows}

    to_remove = sorted(linked_ids)
    not_linked = sorted(set(tool_ids) - linked_ids)

    if to_remove:
        db.query(StudentTool).filter(
            StudentTool.student_id == student.id,
            StudentTool.tool_id.in_(to_remove),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove tools due to invalid references",
        )

    return {
        "removed_ids": to_remove,
        "not_linked_ids": not_linked,
    }


def add_student_preferred_industries(db: Session, user_id: int, industry_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, Industry, industry_ids, "Industry")

    existing_rows = db.query(StudentPreferredIndustry.industry_id).filter(
        StudentPreferredIndustry.student_id == student.id,
        StudentPreferredIndustry.industry_id.in_(industry_ids),
    ).all()
    already_added_ids = sorted(industry_id for (industry_id,) in existing_rows)
    already_added_set = set(already_added_ids)

    added_ids: list[int] = []
    for industry_id in industry_ids:
        if industry_id in already_added_set:
            continue

        db.add(StudentPreferredIndustry(student_id=student.id, industry_id=industry_id))
        added_ids.append(industry_id)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add preferred industries due to invalid references or duplicate entries",
        )

    return {
        "added_ids": added_ids,
        "already_added_ids": already_added_ids,
    }


def replace_student_preferred_industries(
    db: Session,
    user_id: int,
    industry_ids: list[int],
) -> dict:
    student = _get_student_by_user_id(db, user_id)
    if industry_ids:
        _validate_model_ids(db, Industry, industry_ids, "Industry")

    existing_rows = db.query(StudentPreferredIndustry.industry_id).filter(
        StudentPreferredIndustry.student_id == student.id,
    ).all()
    existing_ids = {industry_id for (industry_id,) in existing_rows}
    desired_ids = set(industry_ids)

    to_add = sorted(desired_ids - existing_ids)
    to_remove = sorted(existing_ids - desired_ids)
    kept = sorted(existing_ids.intersection(desired_ids))

    if to_remove:
        db.query(StudentPreferredIndustry).filter(
            StudentPreferredIndustry.student_id == student.id,
            StudentPreferredIndustry.industry_id.in_(to_remove),
        ).delete(synchronize_session=False)

    for industry_id in to_add:
        db.add(StudentPreferredIndustry(student_id=student.id, industry_id=industry_id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to replace preferred industries due to invalid references or duplicate entries",
        )

    return {
        "added_ids": to_add,
        "removed_ids": to_remove,
        "kept_ids": kept,
    }


def remove_student_preferred_industries(
    db: Session,
    user_id: int,
    industry_ids: list[int],
) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, Industry, industry_ids, "Industry")

    existing_rows = db.query(StudentPreferredIndustry.industry_id).filter(
        StudentPreferredIndustry.student_id == student.id,
        StudentPreferredIndustry.industry_id.in_(industry_ids),
    ).all()
    linked_ids = {industry_id for (industry_id,) in existing_rows}

    to_remove = sorted(linked_ids)
    not_linked = sorted(set(industry_ids) - linked_ids)

    if to_remove:
        db.query(StudentPreferredIndustry).filter(
            StudentPreferredIndustry.student_id == student.id,
            StudentPreferredIndustry.industry_id.in_(to_remove),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove preferred industries due to invalid references",
        )

    return {
        "removed_ids": to_remove,
        "not_linked_ids": not_linked,
    }


def add_student_preferred_cities(db: Session, user_id: int, city_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, City, city_ids, "City")

    existing_rows = db.query(StudentPreferredCity.city_id).filter(
        StudentPreferredCity.student_id == student.id,
        StudentPreferredCity.city_id.in_(city_ids),
    ).all()
    already_added_ids = sorted(city_id for (city_id,) in existing_rows)
    already_added_set = set(already_added_ids)

    added_ids: list[int] = []
    for city_id in city_ids:
        if city_id in already_added_set:
            continue

        db.add(StudentPreferredCity(student_id=student.id, city_id=city_id))
        added_ids.append(city_id)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add preferred cities due to invalid references or duplicate entries",
        )

    return {
        "added_ids": added_ids,
        "already_added_ids": already_added_ids,
    }


def replace_student_preferred_cities(db: Session, user_id: int, city_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    if city_ids:
        _validate_model_ids(db, City, city_ids, "City")

    existing_rows = db.query(StudentPreferredCity.city_id).filter(
        StudentPreferredCity.student_id == student.id,
    ).all()
    existing_ids = {city_id for (city_id,) in existing_rows}
    desired_ids = set(city_ids)

    to_add = sorted(desired_ids - existing_ids)
    to_remove = sorted(existing_ids - desired_ids)
    kept = sorted(existing_ids.intersection(desired_ids))

    if to_remove:
        db.query(StudentPreferredCity).filter(
            StudentPreferredCity.student_id == student.id,
            StudentPreferredCity.city_id.in_(to_remove),
        ).delete(synchronize_session=False)

    for city_id in to_add:
        db.add(StudentPreferredCity(student_id=student.id, city_id=city_id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to replace preferred cities due to invalid references or duplicate entries",
        )

    return {
        "added_ids": to_add,
        "removed_ids": to_remove,
        "kept_ids": kept,
    }


def remove_student_preferred_cities(db: Session, user_id: int, city_ids: list[int]) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _validate_model_ids(db, City, city_ids, "City")

    existing_rows = db.query(StudentPreferredCity.city_id).filter(
        StudentPreferredCity.student_id == student.id,
        StudentPreferredCity.city_id.in_(city_ids),
    ).all()
    linked_ids = {city_id for (city_id,) in existing_rows}

    to_remove = sorted(linked_ids)
    not_linked = sorted(set(city_ids) - linked_ids)

    if to_remove:
        db.query(StudentPreferredCity).filter(
            StudentPreferredCity.student_id == student.id,
            StudentPreferredCity.city_id.in_(to_remove),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove preferred cities due to invalid references",
        )

    return {
        "removed_ids": to_remove,
        "not_linked_ids": not_linked,
    }


def add_student_free_text_skills(db: Session, user_id: int, skills: list[str]) -> dict:
    student = _get_student_by_user_id(db, user_id)

    existing_rows = db.query(StudentFreeTextSkill.skill_text).filter(
        StudentFreeTextSkill.student_id == student.id
    ).all()
    existing_lookup = {(skill_text.casefold()): skill_text for (skill_text,) in existing_rows}

    added_skills: list[str] = []
    already_existing_skills: list[str] = []

    for skill_text in skills:
        normalized = skill_text.casefold()
        if normalized in existing_lookup:
            already_existing_skills.append(existing_lookup[normalized])
            continue

        db.add(StudentFreeTextSkill(student_id=student.id, skill_text=skill_text))
        existing_lookup[normalized] = skill_text
        added_skills.append(skill_text)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add free-text skills due to invalid input",
        )

    return {
        "added_skills": added_skills,
        "already_existing_skills": already_existing_skills,
    }


def replace_student_free_text_skills(db: Session, user_id: int, skills: list[str]) -> dict:
    student = _get_student_by_user_id(db, user_id)

    existing_rows = db.query(StudentFreeTextSkill).filter(
        StudentFreeTextSkill.student_id == student.id
    ).all()
    existing_lookup = {row.skill_text.casefold(): row for row in existing_rows}
    desired_lookup = {skill.casefold(): skill for skill in skills}

    removed_skills = []
    for normalized, row in existing_lookup.items():
        if normalized not in desired_lookup:
            removed_skills.append(row.skill_text)

    added_skills = []
    for normalized, skill_text in desired_lookup.items():
        if normalized not in existing_lookup:
            db.add(StudentFreeTextSkill(student_id=student.id, skill_text=skill_text))
            added_skills.append(skill_text)

    kept_skills = [row.skill_text for normalized, row in existing_lookup.items() if normalized in desired_lookup]

    if removed_skills:
        db.query(StudentFreeTextSkill).filter(
            StudentFreeTextSkill.student_id == student.id,
            StudentFreeTextSkill.skill_text.in_(removed_skills),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to replace free-text skills due to invalid input",
        )

    return {
        "added_skills": added_skills,
        "removed_skills": removed_skills,
        "kept_skills": kept_skills,
    }


def remove_student_free_text_skills(db: Session, user_id: int, skills: list[str]) -> dict:
    student = _get_student_by_user_id(db, user_id)

    existing_rows = db.query(StudentFreeTextSkill).filter(
        StudentFreeTextSkill.student_id == student.id
    ).all()
    existing_lookup = {row.skill_text.casefold(): row.skill_text for row in existing_rows}

    removed_skills = []
    not_linked_skills = []

    for skill_text in skills:
        normalized = skill_text.casefold()
        stored_text = existing_lookup.get(normalized)
        if stored_text is None:
            not_linked_skills.append(skill_text)
        else:
            removed_skills.append(stored_text)

    if removed_skills:
        db.query(StudentFreeTextSkill).filter(
            StudentFreeTextSkill.student_id == student.id,
            StudentFreeTextSkill.skill_text.in_(removed_skills),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove free-text skills due to invalid input",
        )

    return {
        "removed_skills": removed_skills,
        "not_linked_skills": not_linked_skills,
    }


def get_student_profile_details(db: Session, user_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)

    user = db.query(User).filter(User.id == student.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User record for student profile not found",
        )

    department = db.query(Department).filter(Department.id == student.department_id).first()
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department for student profile not found",
        )

    skills_rows = db.query(Skill.id, Skill.name).join(
        StudentSkill,
        StudentSkill.skill_id == Skill.id,
    ).filter(
        StudentSkill.student_id == student.id
    ).order_by(Skill.name).all()

    tools_rows = db.query(Tool.id, Tool.name).join(
        StudentTool,
        StudentTool.tool_id == Tool.id,
    ).filter(
        StudentTool.student_id == student.id
    ).order_by(Tool.name).all()

    industries_rows = db.query(Industry.id, Industry.name).join(
        StudentPreferredIndustry,
        StudentPreferredIndustry.industry_id == Industry.id,
    ).filter(
        StudentPreferredIndustry.student_id == student.id
    ).order_by(Industry.name).all()

    cities_rows = db.query(City.id, City.name, City.state).join(
        StudentPreferredCity,
        StudentPreferredCity.city_id == City.id,
    ).filter(
        StudentPreferredCity.student_id == student.id
    ).order_by(City.state, City.name).all()

    free_text_rows = db.query(StudentFreeTextSkill.skill_text).filter(
        StudentFreeTextSkill.student_id == student.id
    ).order_by(StudentFreeTextSkill.id).all()

    return {
        "student_id": student.id,
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "matric_no": student.matric_no,
        "level": student.level,
        "department": {
            "id": department.id,
            "name": department.name,
            "college": department.college,
        },
        "skills": [{"id": skill_id, "name": name} for (skill_id, name) in skills_rows],
        "tools": [{"id": tool_id, "name": name} for (tool_id, name) in tools_rows],
        "preferred_industries": [
            {"id": industry_id, "name": name} for (industry_id, name) in industries_rows
        ],
        "preferred_cities": [
            {"id": city_id, "name": name, "state": state}
            for (city_id, name, state) in cities_rows
        ],
        "free_text_skills": [skill_text for (skill_text,) in free_text_rows],
    }
