"""Age calculator utility."""

import tkinter as tk
from datetime import date

from .base import ToolWindow
from .date_utils import calendar_difference, parse_date


class AgeCalculator(ToolWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Age Calculator")
        self.birth_date = self.entry("Date of Birth (YYYY-MM-DD)", "2000-01-01")
        self.button("Calculate Age", self.calculate)
        self.result = self.result_label()
        self.help_button(
            "Enter the birth date as YYYY-MM-DD.\n\nExample: 2000-01-01.\n"
            "Expected output: age in years, months, and days."
        )

    def calculate(self) -> None:
        try:
            birth = parse_date(self.birth_date.get())
        except ValueError:
            self.error("Invalid Date", "Use the format YYYY-MM-DD.")
            return
        today = date.today()
        if birth > today:
            self.error("Future Date", "Birth date cannot be in the future.")
            return
        years, months, days = calendar_difference(birth, today)
        self.result.set(f"{years} years, {months} months, {days} days")

