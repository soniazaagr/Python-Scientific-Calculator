"""Professional launcher window for independent calculator tools."""

import tkinter as tk
from collections.abc import Callable

from .age_calculator import AgeCalculator
from .bmi_calculator import BMICalculator
from .currency_converter import CurrencyConverter
from .date_difference import DateDifferenceCalculator
from .equation_solver import EquationSolver
from .random_generator import RandomNumberGenerator


class ToolsCenter:
    """Display tool cards without sharing state with the main calculator."""

    def __init__(self, parent: tk.Misc) -> None:
        self.window = tk.Toplevel(parent)
        self.window.title("Tools Center")
        self.window.geometry("620x480")
        self.window.minsize(560, 430)
        self.window.configure(bg="#0b1120")
        self.window.transient(parent)
        tk.Label(
            self.window, text="Tools Center", bg="#0b1120", fg="#f8fafc",
            font=("Segoe UI", 22, "bold"), anchor="w",
        ).pack(fill="x", padx=28, pady=(24, 4))
        tk.Label(
            self.window, text="Choose an independent utility",
            bg="#0b1120", fg="#94a3b8", font=("Segoe UI", 11), anchor="w",
        ).pack(fill="x", padx=28, pady=(0, 18))
        grid = tk.Frame(self.window, bg="#0b1120")
        grid.pack(fill="both", expand=True, padx=22, pady=(0, 24))
        tools: tuple[tuple[str, str, Callable[[tk.Misc], object]], ...] = (
            ("Currency Converter", "Convert common currencies", CurrencyConverter),
            ("BMI Calculator", "Calculate BMI and category", BMICalculator),
            ("Age Calculator", "Find age from date of birth", AgeCalculator),
            ("Date Difference", "Compare two calendar dates", DateDifferenceCalculator),
            ("Random Generator", "Generate an integer in a range", RandomNumberGenerator),
            ("Equation Solver", "Solve linear and quadratic equations", EquationSolver),
        )
        for column in range(2):
            grid.columnconfigure(column, weight=1, uniform="tools")
        for row in range(3):
            grid.rowconfigure(row, weight=1, uniform="tools")
        for index, (title, subtitle, tool_class) in enumerate(tools):
            self._card(
                grid, title, subtitle,
                lambda selected=tool_class: selected(self.window),
                index // 2, index % 2,
            )

    @staticmethod
    def _card(
        parent: tk.Frame,
        title: str,
        subtitle: str,
        command: Callable[[], object],
        row: int,
        column: int,
    ) -> None:
        card = tk.Button(
            parent, text=f"{title}\n{subtitle}", command=command,
            bg="#162033", fg="#f8fafc", activebackground="#233149",
            activeforeground="#ffffff", font=("Segoe UI", 11, "bold"),
            justify="left", anchor="w", bd=0, padx=18, pady=14,
        )
        card.grid(row=row, column=column, sticky="nsew", padx=7, pady=7)
