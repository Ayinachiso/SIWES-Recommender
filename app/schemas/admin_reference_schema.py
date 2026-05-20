from pydantic import BaseModel, Field


class DepartmentItem(BaseModel):
    id: int
    name: str
    college: str


class CityItem(BaseModel):
    id: int
    name: str
    state: str


class DepartmentListResponse(BaseModel):
    total: int
    items: list[DepartmentItem]


class CityListResponse(BaseModel):
    total: int
    items: list[CityItem]


class DepartmentCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    college: str = Field(min_length=2, max_length=10)


class DepartmentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    college: str | None = Field(default=None, min_length=2, max_length=10)


class CityCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)


class CityUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    state: str | None = Field(default=None, min_length=2, max_length=100)


class DepartmentResponse(BaseModel):
    message: str
    item: DepartmentItem


class CityResponse(BaseModel):
    message: str
    item: CityItem


class DepartmentDeleteResponse(BaseModel):
    message: str
    id: int


class CityDeleteResponse(BaseModel):
    message: str
    id: int
