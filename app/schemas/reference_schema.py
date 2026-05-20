from typing import List

from pydantic import BaseModel


class DepartmentItem(BaseModel):
    id: int
    name: str
    college: str


class IndustryItem(BaseModel):
    id: int
    name: str


class SkillItem(BaseModel):
    id: int
    name: str


class ToolItem(BaseModel):
    id: int
    name: str


class CityItem(BaseModel):
    id: int
    name: str
    state: str


class DepartmentListResponse(BaseModel):
    total: int
    items: List[DepartmentItem]


class IndustryListResponse(BaseModel):
    total: int
    items: List[IndustryItem]


class SkillListResponse(BaseModel):
    total: int
    items: List[SkillItem]


class ToolListResponse(BaseModel):
    total: int
    items: List[ToolItem]


class CityListResponse(BaseModel):
    total: int
    items: List[CityItem]
