from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...shared.errors import Conflict, NotFound
from .models import Department
from .schemas import DepartmentCreate, DepartmentUpdate


def list_departments(db: Session, include_inactive: bool = False) -> list[Department]:
    query = select(Department).order_by(Department.name)
    if not include_inactive:
        query = query.where(Department.active)
    return list(db.scalars(query))


def get_department(db: Session, department_id: int, lock: bool = False) -> Department:
    """`lock` serialises queue changes per department on databases with row locks.

    SQLite ignores it; there the write transaction already holds the only write lock.
    """
    query = select(Department).where(Department.id == department_id)
    department = db.scalar(query.with_for_update() if lock else query)
    if department is None:
        raise NotFound("department_not_found", "That department does not exist.")
    return department


def _check_name(db: Session, name: str, ignore_id: int | None = None) -> None:
    owner = db.scalar(
        select(Department.id).where(func.lower(Department.name) == name.lower())
    )
    if owner is not None and owner != ignore_id:
        raise Conflict("department_name_taken", f"There is already a department called {name}.")


def create_department(db: Session, data: DepartmentCreate) -> Department:
    _check_name(db, data.name)
    if db.scalar(select(Department.id).where(Department.code == data.code)):
        raise Conflict("department_code_taken", f"The code {data.code} is already in use.")
    department = Department(**data.model_dump(), active=True)
    db.add(department)
    db.flush()
    return department


def update_department(db: Session, department_id: int, data: DepartmentUpdate) -> Department:
    department = get_department(db, department_id, lock=True)
    changes = data.model_dump(exclude_none=True)
    if "name" in changes:
        _check_name(db, changes["name"], ignore_id=department.id)
    for field, value in changes.items():
        setattr(department, field, value)
    db.flush()
    return department
