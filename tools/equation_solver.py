"""Linear and simple quadratic equation solver."""

import math
import re
import tkinter as tk

from .base import ToolWindow


class EquationSolver(ToolWindow):
    TERM = re.compile(r"([+-]?)(?:(\d+(?:\.\d+)?)?)?(x(?:\^?2|²)?)?$")

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Equation Solver")
        self.equation = self.entry("Equation", "2x+5=15")
        self.button("Solve", self.solve)
        self.result = self.result_label()
        self.help_button(
            "Enter a linear or simple quadratic equation.\n\n"
            "Examples: 2x+5=15 or x²-9=0.\n"
            "Expected output: x = 5 or x = -3, 3."
        )

    def _polynomial(self, expression: str) -> tuple[float, float, float]:
        expression = expression.replace(" ", "").replace("-", "+-")
        if expression.startswith("+"):
            expression = expression[1:]
        coefficients = [0.0, 0.0, 0.0]
        for term in expression.split("+"):
            if not term:
                continue
            match = self.TERM.fullmatch(term)
            if match is None:
                raise ValueError
            sign, number, variable = match.groups()
            if variable:
                coefficient = float(number) if number else 1.0
                power = 2 if variable.endswith(("2", "²")) else 1
            else:
                if number is None:
                    raise ValueError
                coefficient, power = float(number), 0
            coefficients[power] += -coefficient if sign == "-" else coefficient
        return coefficients[2], coefficients[1], coefficients[0]

    def solve(self) -> None:
        equation = self.equation.get().strip()
        if equation.count("=") != 1:
            self.error("Invalid Equation", "Example format: 2x+5=15")
            return
        try:
            left, right = equation.split("=")
            la, lb, lc = self._polynomial(left)
            ra, rb, rc = self._polynomial(right)
            a, b, c = la - ra, lb - rb, lc - rc
        except (ValueError, OverflowError):
            self.error("Invalid Equation", "Example format: 2x+5=15")
            return
        if abs(a) < 1e-12:
            if abs(b) < 1e-12:
                answer = "All real numbers" if abs(c) < 1e-12 else "No solution"
            else:
                answer = f"x = {-c / b:g}"
        else:
            discriminant = b * b - 4 * a * c
            if discriminant < 0:
                answer = "No real solutions"
            else:
                root = math.sqrt(discriminant)
                first, second = (-b - root) / (2 * a), (-b + root) / (2 * a)
                answer = (
                    f"x = {first:g}" if math.isclose(first, second)
                    else f"x = {first:g}, {second:g}"
                )
        self.result.set(answer)

