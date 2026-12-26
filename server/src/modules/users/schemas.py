from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .models import Role

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=3, max_length=40, pattern=r"^[A-Za-z0-9._-]+$"
    ),
]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class LoginIn(BaseModel):
    username: str = Field(max_length=40)
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    role: Role
    department_id: int | None
    active: bool


class LoginOut(BaseModel):
    access_token: str
    expires_at: datetime
    user: UserOut


class UserCreate(BaseModel):
    username: Username
    full_name: FullName
    password: Password
    role: Role = Role.STAFF
    department_id: int | None = None


class UserUpdate(BaseModel):
    """Only the fields sent are changed. Send department_id: null to clear the assignment."""

    full_name: FullName | None = None
    password: Password | None = None
    department_id: int | None = None
    active: bool | None = None
