from fastapi import APIRouter

from ...middleware.dependencies import AdminUser, ReadDb, WriteDb
from ...realtime.hub import Realtime
from . import service
from .schemas import DepartmentCreate, DepartmentOut, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("", response_model=list[DepartmentOut], summary="Departments open for registration")
def list_open(db: ReadDb):
    return service.list_departments(db)


@router.get("/all", response_model=list[DepartmentOut], summary="All departments (admin)")
def list_all(_admin: AdminUser, db: ReadDb):
    return service.list_departments(db, include_inactive=True)


@router.post("", response_model=DepartmentOut, status_code=201, summary="Add a department (admin)")
def create(body: DepartmentCreate, _admin: AdminUser, db: WriteDb, hub: Realtime):
    department = service.create_department(db, body)
    db.commit()
    hub.queue_changed(department.id)
    return department


@router.patch("/{department_id}", response_model=DepartmentOut, summary="Change a department (admin)")
def update(department_id: int, body: DepartmentUpdate, _admin: AdminUser, db: WriteDb, hub: Realtime):
    """Closing a department (`active: false`) stops new tokens; staff can still finish its queue."""
    department = service.update_department(db, department_id, body)
    db.commit()
    hub.queue_changed(department.id)
    return department
