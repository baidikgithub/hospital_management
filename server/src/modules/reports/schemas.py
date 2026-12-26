from datetime import date

from pydantic import BaseModel, Field


class Totals(BaseModel):
    registered: int = Field(description="Tokens issued: the day's footfall")
    completed: int
    no_show: int = Field(description="Missed their call and never came back")
    cancelled: int
    unfinished: int = Field(description="Still open; on a past day, never served")
    average_wait_minutes: float | None = Field(description="Registration to first call")
    average_service_minutes: float | None = Field(description="Start to completion")


class DepartmentTotals(Totals):
    department_id: int
    department_name: str


class HourCount(BaseModel):
    hour: int
    registered: int


class DayCount(BaseModel):
    date: date
    registered: int


class DailyReport(BaseModel):
    date: date
    unique_patients: int
    totals: Totals
    departments: list[DepartmentTotals]
    by_hour: list[HourCount]
    last_7_days: list[DayCount]
