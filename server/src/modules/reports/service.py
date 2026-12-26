import csv
import io
from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...shared import clock
from ..tokens.models import OPEN, Status, Token
from .schemas import DailyReport, DayCount, DepartmentTotals, HourCount, Totals


def _average_minutes(spans: Sequence[tuple[datetime | None, datetime | None]]) -> float | None:
    minutes = [(end - start).total_seconds() / 60 for start, end in spans if start and end]
    return round(sum(minutes) / len(minutes), 1) if minutes else None


def _totals(tokens: Sequence[Token]) -> dict:
    status = Counter(t.status for t in tokens)
    return {
        "registered": len(tokens),
        "completed": status[Status.COMPLETED],
        "no_show": status[Status.NO_SHOW],
        "cancelled": status[Status.CANCELLED],
        "unfinished": sum(status[s] for s in OPEN),
        "average_wait_minutes": _average_minutes([(t.created_at, t.first_called_at) for t in tokens]),
        "average_service_minutes": _average_minutes(
            [(t.started_at, t.ended_at) for t in tokens if t.status == Status.COMPLETED]
        ),
    }


def daily_report(db: Session, day: date) -> DailyReport:
    tokens = list(db.scalars(select(Token).where(Token.service_date == day)))

    by_department: dict[int, list[Token]] = defaultdict(list)
    for token in tokens:
        by_department[token.department_id].append(token)

    hours = Counter(clock.to_local(t.created_at).hour for t in tokens)
    hour_range = range(min(hours), max(hours) + 1) if hours else ()

    week = [day - timedelta(days=n) for n in range(6, -1, -1)]
    counts = dict(
        db.execute(
            select(Token.service_date, func.count())
            .where(Token.service_date.between(week[0], week[-1]))
            .group_by(Token.service_date)
        ).all()
    )

    departments = [
        DepartmentTotals(
            department_id=department_id,
            department_name=group[0].department.name,
            **_totals(group),
        )
        for department_id, group in by_department.items()
    ]
    return DailyReport(
        date=day,
        unique_patients=len({t.patient_id for t in tokens}),
        totals=Totals(**_totals(tokens)),
        departments=sorted(departments, key=lambda d: d.department_name),
        by_hour=[HourCount(hour=h, registered=hours[h]) for h in hour_range],
        last_7_days=[DayCount(date=d, registered=counts.get(d, 0)) for d in week],
    )


def _safe_cell(text: str) -> str:
    """Stops spreadsheets from running a name such as "=HYPERLINK(...)" as a formula."""
    return f"'{text}" if text[:1] in "=+-@" else text


def report_csv(report: DailyReport) -> str:
    fields = list(Totals.model_fields)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["date", "department", *fields])
    for row in report.departments:
        writer.writerow(
            [report.date, _safe_cell(row.department_name), *(getattr(row, f) for f in fields)]
        )
    writer.writerow([report.date, "All departments", *(getattr(report.totals, f) for f in fields)])
    return out.getvalue()
