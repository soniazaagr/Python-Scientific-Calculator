"""Random integer generator utility."""

import random
import tkinter as tk

from .base import ToolWindow


class RandomNumberGenerator(ToolWindow):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Random Number Generator")
        self.minimum = self.entry("Minimum", "1")
        self.maximum = self.entry("Maximum", "100")
        self.button("Generate", self.generate)
        self.result = self.result_label()
        self.help_button(
            "Enter whole-number minimum and maximum values.\n\n"
            "Example: 1 and 100.\nExpected output: one random integer in that range."
        )

    def generate(self) -> None:
        try:
            minimum = int(self.minimum.get().strip())
            maximum = int(self.maximum.get().strip())
        except ValueError:
            self.error("Invalid Input", "Please enter whole numbers only.")
            return
        if minimum > maximum:
            self.error(
                "Invalid Range", "Minimum cannot be greater than Maximum."
            )
            return
        self.result.set(f"Random Number: {random.randint(minimum, maximum)}")

