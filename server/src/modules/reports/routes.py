from datetime import date

from fastapi import APIRouter, Response

from ...middleware.dependencies import AdminUser, ReadDb
from ...shared import clock
from . import service
from .schemas import DailyReport

router = APIRouter(prefix="/reports", tags=["Reports (admin)"])


@router.get("/daily", response_model=DailyReport, summary="Daily footfall report")
def daily(_admin: AdminUser, db: ReadDb, date: date | None = None):
    """Defaults to today."""
    return service.daily_report(db, date or clock.today())


@router.get("/daily.csv", response_class=Response, summary="Daily footfall report as CSV")
def daily_csv(_admin: AdminUser, db: ReadDb, date: date | None = None):
    day = date or clock.today()
    return Response(
        service.report_csv(service.daily_report(db, day)),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="footfall-{day}.csv"'},
    )
