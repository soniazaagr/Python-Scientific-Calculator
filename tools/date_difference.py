"""Calendar date difference utility."""

import tkinter as tk

from .base import ToolWindow
from .date_utils import calendar_difference, parse_date


class DateDifferenceCalculator(ToolWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Date Difference Calculator")
        self.start = self.entry("Start Date (YYYY-MM-DD)", "2025-01-01")
        self.end = self.entry("End Date (YYYY-MM-DD)", "2026-01-01")
        self.button("Calculate Difference", self.calculate)
        self.result = self.result_label()
        self.help_button(
            "Enter start and end dates as YYYY-MM-DD.\n\n"
            "Example: 2025-01-01 and 2026-01-01.\n"
            "Expected output: 1 year, 0 months, 0 days."
        )

    def calculate(self) -> None:
        try:
            start, end = parse_date(self.start.get()), parse_date(self.end.get())
        except ValueError:
            self.error("Invalid Date", "Use the format YYYY-MM-DD for both dates.")
            return
        if end < start:
            self.error("Invalid Date Range", "End date cannot be before start date.")
            return
        years, months, days = calendar_difference(start, end)
        self.result.set(f"{years} years, {months} months, {days} days")

