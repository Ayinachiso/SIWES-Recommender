from pydantic import BaseModel, Field, field_validator
from typing import List

class AddStudentSkills(BaseModel):
    skill_ids: List[int] = Field(min_length=1)

    @field_validator("skill_ids")
    @classmethod
    def validate_skill_ids(cls, value: List[int]) -> List[int]:
        unique_skill_ids: List[int] = []

        for skill_id in value:
            if skill_id <= 0:
                raise ValueError("All skill IDs must be positive integers")

            if skill_id not in unique_skill_ids:
                unique_skill_ids.append(skill_id)

        return unique_skill_ids


class ReplaceStudentSkills(BaseModel):
    skill_ids: List[int] = Field(default_factory=list)

    @field_validator("skill_ids")
    @classmethod
    def validate_skill_ids(cls, value: List[int]) -> List[int]:
        unique_skill_ids: List[int] = []

        for skill_id in value:
            if skill_id <= 0:
                raise ValueError("All skill IDs must be positive integers")

            if skill_id not in unique_skill_ids:
                unique_skill_ids.append(skill_id)

        return unique_skill_ids


class RemoveStudentSkills(BaseModel):
    skill_ids: List[int] = Field(min_length=1)

    @field_validator("skill_ids")
    @classmethod
    def validate_skill_ids(cls, value: List[int]) -> List[int]:
        unique_skill_ids: List[int] = []

        for skill_id in value:
            if skill_id <= 0:
                raise ValueError("All skill IDs must be positive integers")

            if skill_id not in unique_skill_ids:
                unique_skill_ids.append(skill_id)

        return unique_skill_ids


class SkillReplaceResponse(BaseModel):
    message: str
    added_ids: List[int]
    removed_ids: List[int]
    kept_ids: List[int]


class SkillRemoveResponse(BaseModel):
    message: str
    removed_ids: List[int]
    not_linked_ids: List[int]