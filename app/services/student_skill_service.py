from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.skill import Skill
from app.models.student import Student
from app.models.student_skill import StudentSkill

def add_student_skills(db: Session, user_id: int, skill_ids: list[int]):

    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account"
        )

    student_id = student.id

    existing_skills = db.query(Skill.id).filter(Skill.id.in_(skill_ids)).all()
    existing_skill_ids = {skill_id for (skill_id,) in existing_skills}
    missing_skill_ids = sorted(set(skill_ids) - existing_skill_ids)

    if missing_skill_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Skill IDs not found: {missing_skill_ids}"
        )

    existing_links = db.query(StudentSkill.skill_id).filter(
        StudentSkill.student_id == student_id,
        StudentSkill.skill_id.in_(skill_ids)
    ).all()
    already_added_skill_ids = sorted(skill_id for (skill_id,) in existing_links)
    already_added_skill_id_set = set(already_added_skill_ids)

    added_skill_ids = []

    for skill_id in skill_ids:
        if skill_id in already_added_skill_id_set:
            continue

        db.add(StudentSkill(
            student_id=student_id,
            skill_id=skill_id
        ))
        added_skill_ids.append(skill_id)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add skills due to invalid references or duplicate entries"
        )

    return {
        "added_skill_ids": added_skill_ids,
        "already_added_skill_ids": already_added_skill_ids
    }


def replace_student_skills(db: Session, user_id: int, skill_ids: list[int]) -> dict:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )

    if skill_ids:
        existing_skills = db.query(Skill.id).filter(Skill.id.in_(skill_ids)).all()
        existing_skill_ids = {skill_id for (skill_id,) in existing_skills}
        missing_skill_ids = sorted(set(skill_ids) - existing_skill_ids)
        if missing_skill_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Skill IDs not found: {missing_skill_ids}",
            )

    existing_links = db.query(StudentSkill.skill_id).filter(
        StudentSkill.student_id == student.id,
    ).all()
    existing_skill_ids = {skill_id for (skill_id,) in existing_links}
    desired_skill_ids = set(skill_ids)

    to_add = sorted(desired_skill_ids - existing_skill_ids)
    to_remove = sorted(existing_skill_ids - desired_skill_ids)
    kept = sorted(existing_skill_ids.intersection(desired_skill_ids))

    if to_remove:
        db.query(StudentSkill).filter(
            StudentSkill.student_id == student.id,
            StudentSkill.skill_id.in_(to_remove),
        ).delete(synchronize_session=False)

    for skill_id in to_add:
        db.add(StudentSkill(student_id=student.id, skill_id=skill_id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to replace skills due to invalid references or duplicate entries",
        )

    return {
        "added_ids": to_add,
        "removed_ids": to_remove,
        "kept_ids": kept,
    }


def remove_student_skills(db: Session, user_id: int, skill_ids: list[int]) -> dict:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )

    existing_skills = db.query(Skill.id).filter(Skill.id.in_(skill_ids)).all()
    existing_skill_ids = {skill_id for (skill_id,) in existing_skills}
    missing_skill_ids = sorted(set(skill_ids) - existing_skill_ids)
    if missing_skill_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Skill IDs not found: {missing_skill_ids}",
        )

    existing_links = db.query(StudentSkill.skill_id).filter(
        StudentSkill.student_id == student.id,
        StudentSkill.skill_id.in_(skill_ids),
    ).all()
    linked_skill_ids = {skill_id for (skill_id,) in existing_links}

    to_remove = sorted(linked_skill_ids)
    not_linked = sorted(set(skill_ids) - linked_skill_ids)

    if to_remove:
        db.query(StudentSkill).filter(
            StudentSkill.student_id == student.id,
            StudentSkill.skill_id.in_(to_remove),
        ).delete(synchronize_session=False)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove skills due to invalid references",
        )

    return {
        "removed_ids": to_remove,
        "not_linked_ids": not_linked,
    }