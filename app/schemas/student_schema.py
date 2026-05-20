from pydantic import BaseModel, Field

class CreateStudentProfile(BaseModel):
    matric_no: str = Field(min_length=3, max_length=50)
    department_id: int = Field(gt=0)
    level: str = Field(min_length=2, max_length=20)


class StudentProfileCreateResponse(BaseModel):
    message: str
    student_id: int


class UpdateStudentProfile(BaseModel):
    matric_no: str | None = Field(default=None, min_length=3, max_length=50)
    department_id: int | None = Field(default=None, gt=0)
    level: str | None = Field(default=None, min_length=2, max_length=20)


class StudentProfileUpdateResponse(BaseModel):
    message: str
    student_id: int