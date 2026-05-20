from typing import List

from pydantic import BaseModel, Field, field_validator


class AddStudentTools(BaseModel):
    tool_ids: List[int] = Field(min_length=1)

    @field_validator("tool_ids")
    @classmethod
    def validate_tool_ids(cls, value: List[int]) -> List[int]:
        unique_tool_ids: List[int] = []

        for tool_id in value:
            if tool_id <= 0:
                raise ValueError("All tool IDs must be positive integers")

            if tool_id not in unique_tool_ids:
                unique_tool_ids.append(tool_id)

        return unique_tool_ids


class ReplaceStudentTools(BaseModel):
    tool_ids: List[int] = Field(default_factory=list)

    @field_validator("tool_ids")
    @classmethod
    def validate_tool_ids(cls, value: List[int]) -> List[int]:
        unique_tool_ids: List[int] = []

        for tool_id in value:
            if tool_id <= 0:
                raise ValueError("All tool IDs must be positive integers")

            if tool_id not in unique_tool_ids:
                unique_tool_ids.append(tool_id)

        return unique_tool_ids


class RemoveStudentTools(BaseModel):
    tool_ids: List[int] = Field(min_length=1)

    @field_validator("tool_ids")
    @classmethod
    def validate_tool_ids(cls, value: List[int]) -> List[int]:
        unique_tool_ids: List[int] = []

        for tool_id in value:
            if tool_id <= 0:
                raise ValueError("All tool IDs must be positive integers")

            if tool_id not in unique_tool_ids:
                unique_tool_ids.append(tool_id)

        return unique_tool_ids


class AddStudentPreferredIndustries(BaseModel):
    industry_ids: List[int] = Field(min_length=1)

    @field_validator("industry_ids")
    @classmethod
    def validate_industry_ids(cls, value: List[int]) -> List[int]:
        unique_industry_ids: List[int] = []

        for industry_id in value:
            if industry_id <= 0:
                raise ValueError("All industry IDs must be positive integers")

            if industry_id not in unique_industry_ids:
                unique_industry_ids.append(industry_id)

        return unique_industry_ids


class ReplaceStudentPreferredIndustries(BaseModel):
    industry_ids: List[int] = Field(default_factory=list)

    @field_validator("industry_ids")
    @classmethod
    def validate_industry_ids(cls, value: List[int]) -> List[int]:
        unique_industry_ids: List[int] = []

        for industry_id in value:
            if industry_id <= 0:
                raise ValueError("All industry IDs must be positive integers")

            if industry_id not in unique_industry_ids:
                unique_industry_ids.append(industry_id)

        return unique_industry_ids


class RemoveStudentPreferredIndustries(BaseModel):
    industry_ids: List[int] = Field(min_length=1)

    @field_validator("industry_ids")
    @classmethod
    def validate_industry_ids(cls, value: List[int]) -> List[int]:
        unique_industry_ids: List[int] = []

        for industry_id in value:
            if industry_id <= 0:
                raise ValueError("All industry IDs must be positive integers")

            if industry_id not in unique_industry_ids:
                unique_industry_ids.append(industry_id)

        return unique_industry_ids


class AddStudentPreferredCities(BaseModel):
    city_ids: List[int] = Field(min_length=1)

    @field_validator("city_ids")
    @classmethod
    def validate_city_ids(cls, value: List[int]) -> List[int]:
        unique_city_ids: List[int] = []

        for city_id in value:
            if city_id <= 0:
                raise ValueError("All city IDs must be positive integers")

            if city_id not in unique_city_ids:
                unique_city_ids.append(city_id)

        return unique_city_ids


class ReplaceStudentPreferredCities(BaseModel):
    city_ids: List[int] = Field(default_factory=list)

    @field_validator("city_ids")
    @classmethod
    def validate_city_ids(cls, value: List[int]) -> List[int]:
        unique_city_ids: List[int] = []

        for city_id in value:
            if city_id <= 0:
                raise ValueError("All city IDs must be positive integers")

            if city_id not in unique_city_ids:
                unique_city_ids.append(city_id)

        return unique_city_ids


class RemoveStudentPreferredCities(BaseModel):
    city_ids: List[int] = Field(min_length=1)

    @field_validator("city_ids")
    @classmethod
    def validate_city_ids(cls, value: List[int]) -> List[int]:
        unique_city_ids: List[int] = []

        for city_id in value:
            if city_id <= 0:
                raise ValueError("All city IDs must be positive integers")

            if city_id not in unique_city_ids:
                unique_city_ids.append(city_id)

        return unique_city_ids


class AddStudentFreeTextSkills(BaseModel):
    skills: List[str] = Field(min_length=1)

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value: List[str]) -> List[str]:
        unique_skills: List[str] = []
        seen = set()

        for skill_text in value:
            cleaned = " ".join(skill_text.strip().split())

            if len(cleaned) < 2:
                raise ValueError("Each free-text skill must contain at least 2 characters")

            if len(cleaned) > 5000:
                raise ValueError("Each free-text description must contain at most 5000 characters")

            normalized = cleaned.casefold()
            if normalized not in seen:
                seen.add(normalized)
                unique_skills.append(cleaned)

        return unique_skills


class ReplaceStudentFreeTextSkills(BaseModel):
    skills: List[str] = Field(default_factory=list)

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value: List[str]) -> List[str]:
        unique_skills: List[str] = []
        seen = set()

        for skill_text in value:
            cleaned = " ".join(skill_text.strip().split())

            if len(cleaned) < 2:
                raise ValueError("Each free-text skill must contain at least 2 characters")

            if len(cleaned) > 5000:
                raise ValueError("Each free-text description must contain at most 5000 characters")

            normalized = cleaned.casefold()
            if normalized not in seen:
                seen.add(normalized)
                unique_skills.append(cleaned)

        return unique_skills


class RemoveStudentFreeTextSkills(BaseModel):
    skills: List[str] = Field(min_length=1)

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value: List[str]) -> List[str]:
        unique_skills: List[str] = []
        seen = set()

        for skill_text in value:
            cleaned = " ".join(skill_text.strip().split())

            if len(cleaned) < 2:
                raise ValueError("Each free-text skill must contain at least 2 characters")

            if len(cleaned) > 5000:
                raise ValueError("Each free-text description must contain at most 5000 characters")

            normalized = cleaned.casefold()
            if normalized not in seen:
                seen.add(normalized)
                unique_skills.append(cleaned)

        return unique_skills


class ListUpdateResponse(BaseModel):
    message: str
    added_ids: List[int]
    already_added_ids: List[int]


class ListReplaceResponse(BaseModel):
    message: str
    added_ids: List[int]
    removed_ids: List[int]
    kept_ids: List[int]


class ListRemoveResponse(BaseModel):
    message: str
    removed_ids: List[int]
    not_linked_ids: List[int]


class FreeTextSkillUpdateResponse(BaseModel):
    message: str
    added_skills: List[str]
    already_existing_skills: List[str]


class FreeTextSkillReplaceResponse(BaseModel):
    message: str
    added_skills: List[str]
    removed_skills: List[str]
    kept_skills: List[str]


class FreeTextSkillRemoveResponse(BaseModel):
    message: str
    removed_skills: List[str]
    not_linked_skills: List[str]


class SkillItem(BaseModel):
    id: int
    name: str


class ToolItem(BaseModel):
    id: int
    name: str


class IndustryItem(BaseModel):
    id: int
    name: str


class CityItem(BaseModel):
    id: int
    name: str
    state: str


class DepartmentItem(BaseModel):
    id: int
    name: str
    college: str


class StudentProfileDetailsResponse(BaseModel):
    student_id: int
    user_id: int
    full_name: str
    email: str
    matric_no: str
    level: str
    department: DepartmentItem
    skills: List[SkillItem]
    tools: List[ToolItem]
    preferred_industries: List[IndustryItem]
    preferred_cities: List[CityItem]
    free_text_skills: List[str]
