from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.department import Department
from app.models.student import Student
from app.models.user import User


def create_student_profile(db: Session, user_id: int, matric_no: str, department_id: int, level: str):

    existing = db.query(Student).filter(Student.user_id == user_id).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student profile already exists"
        )

    user_exists = db.query(User.id).filter(User.id == user_id).first()
    if not user_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )

    department_exists = db.query(Department.id).filter(Department.id == department_id).first()
    if not department_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department with ID {department_id} not found"
        )

    student = Student(
        user_id=user_id,
        matric_no=matric_no,
        department_id=department_id,
        level=level
    )

    db.add(student)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create student profile due to invalid references or duplicate values"
        )

    db.refresh(student)

    return student


def update_student_profile(
    db: Session,
    user_id: int,
    matric_no: str | None,
    department_id: int | None,
    level: str | None,
):
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )

    if matric_no is None and department_id is None and level is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No updates provided",
        )

    if department_id is not None:
        department_exists = db.query(Department.id).filter(Department.id == department_id).first()
        if not department_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID {department_id} not found",
            )
        student.department_id = department_id

    if matric_no is not None:
        student.matric_no = matric_no

    if level is not None:
        student.level = level

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update student profile due to invalid references or duplicate values",
        )

    db.refresh(student)
    return student