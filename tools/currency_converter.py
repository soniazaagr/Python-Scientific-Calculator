"""Offline currency conversion utility."""

import tkinter as tk
from tkinter import ttk

from .base import ToolWindow


class CurrencyConverter(ToolWindow):
    """Convert common currencies using bundled reference rates."""

    # Approximate units per US dollar; deliberately local so the tool works offline.
    RATES = {
        "USD": 1.0, "EUR": 0.92, "GBP": 0.78, "PKR": 278.0,
        "INR": 83.5, "AED": 3.6725, "SAR": 3.75, "JPY": 157.0,
    }

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, "Currency Converter")
        self.amount = self.entry("Amount", "100")
        row = tk.Frame(self.body, bg="#162033")
        row.pack(fill="x", pady=10)
        self.source = ttk.Combobox(row, values=list(self.RATES), state="readonly")
        self.target = ttk.Combobox(row, values=list(self.RATES), state="readonly")
        self.source.set("USD")
        self.target.set("PKR")
        self.source.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.target.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.button("Convert", self.convert)
        self.result = self.result_label()
        self.help_button(
            "Enter a positive amount, choose source and target currencies, then "
            "select Convert.\n\nExample: 100 USD to PKR.\nExpected output: converted amount."
        )

    def convert(self) -> None:
        amount = self.positive_float(
            self.amount, "Invalid Currency Amount", "Please enter a positive number."
        )
        if amount is None:
            return
        source, target = self.source.get(), self.target.get()
        if source not in self.RATES or target not in self.RATES:
            self.error("Invalid Currency", "Please select both currencies.")
            return
        converted = amount / self.RATES[source] * self.RATES[target]
        self.result.set(f"{amount:,.2f} {source} = {converted:,.2f} {target}")

