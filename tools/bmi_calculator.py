"""Body mass index calculator."""

import tkinter as tk

from .base import ToolWindow


class BMICalculator(ToolWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "BMI Calculator")
        self.height = self.entry("Height (centimeters)", "170")
        self.weight = self.entry("Weight (kilograms)", "70")
        self.button("Calculate BMI", self.calculate)
        self.result = self.result_label()
        self.help_button(
            "Enter height in centimeters and weight in kilograms.\n\n"
            "Example: 170 cm and 70 kg.\nExpected output: BMI value and category."
        )

    def calculate(self) -> None:
        height = self.positive_float(
            self.height, "Invalid Input",
            "Please enter a valid height in centimeters."
        )
        if height is None or height > 300:
            if height is not None:
                self.error("Invalid Input", "Please enter a valid height in centimeters.")
            return
        weight = self.positive_float(
            self.weight, "Invalid Input", "Please enter a valid weight."
        )
        if weight is None or weight > 1000:
            if weight is not None:
                self.error("Invalid Input", "Please enter a valid weight.")
            return
        bmi = weight / ((height / 100) ** 2)
        category = (
            "Underweight" if bmi < 18.5 else
            "Normal" if bmi < 25 else
            "Overweight" if bmi < 30 else "Obese"
        )
        self.result.set(f"BMI: {bmi:.2f}\nCategory: {category}")

