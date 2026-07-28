"""Shared date parsing and calendar difference helpers."""

import calendar
from datetime import date, datetime


def parse_date(value: str) -> date:
    """Parse an ISO-style date in YYYY-MM-DD format."""
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def calendar_difference(start: date, end: date) -> tuple[int, int, int]:
    """Return complete calendar years, months, and remaining days."""
    years = end.year - start.year
    anniversary = add_months(start, years * 12)
    if anniversary > end:
        years -= 1
        anniversary = add_months(start, years * 12)
    months = 0
    while add_months(anniversary, months + 1) <= end:
        months += 1
    cursor = add_months(anniversary, months)
    return years, months, (end - cursor).days

