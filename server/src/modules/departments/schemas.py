from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]
Code = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{2,5}$")
]
Minutes = Annotated[int, Field(ge=1, le=240)]


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    default_service_minutes: int
    active: bool


class DepartmentCreate(BaseModel):
    code: Code
    name: Name
    default_service_minutes: Minutes = 10


class DepartmentUpdate(BaseModel):
    name: Name | None = None
    default_service_minutes: Minutes | None = None
    active: bool | None = None
