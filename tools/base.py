"""Shared Tkinter presentation helpers for calculator tools."""

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox

from dialogs import show_error as show_professional_error


class ToolWindow:
    """Base class for a consistent, independent tool window."""

    def __init__(self, parent: tk.Misc, title: str) -> None:
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("440x500")
        self.window.minsize(400, 440)
        self.window.configure(bg="#0b1120")
        self.window.transient(parent)
        self.body = tk.Frame(self.window, bg="#162033", padx=24, pady=20)
        self.body.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(
            self.body, text=title, bg="#162033", fg="#f8fafc",
            font=("Segoe UI", 18, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 16))

    def entry(self, label: str, placeholder: str = "") -> tk.Entry:
        tk.Label(
            self.body, text=label, bg="#162033", fg="#cbd5e1",
            font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(fill="x", pady=(8, 4))
        field = tk.Entry(
            self.body, bg="#233149", fg="#f8fafc", insertbackground="#f8fafc",
            font=("Segoe UI", 12), bd=0,
        )
        field.pack(fill="x", ipady=8)
        if placeholder:
            field.insert(0, placeholder)
            field.selection_range(0, tk.END)
        return field

    def button(self, text: str, command: Callable[[], None]) -> tk.Button:
        button = tk.Button(
            self.body, text=text, command=command, bg="#e11d48", fg="#ffffff",
            activebackground="#be123c", activeforeground="#ffffff",
            font=("Segoe UI", 11, "bold"), bd=0, padx=14, pady=10,
        )
        button.pack(fill="x", pady=(16, 6))
        return button

    def result_label(self) -> tk.StringVar:
        value = tk.StringVar(value="Ready")
        tk.Label(
            self.body, textvariable=value, bg="#162033", fg="#f8fafc",
            font=("Segoe UI", 13, "bold"), justify="left", anchor="w",
            wraplength=350,
        ).pack(fill="x", pady=14)
        return value

    def help_button(self, instructions: str) -> None:
        tk.Button(
            self.body, text="Help", command=lambda: messagebox.showinfo(
                "How to use this tool", instructions, parent=self.window
            ),
            bg="#233149", fg="#f8fafc", activebackground="#334766",
            activeforeground="#f8fafc", font=("Segoe UI", 9, "bold"),
            bd=0, padx=12, pady=7,
        ).pack(anchor="e", pady=(4, 0))

    def error(self, title: str, guidance: str) -> None:
        show_professional_error(
            self.window,
            title,
            guidance,
            "Correct the input using the example in Help, then try again.",
        )

    def positive_float(
        self, field: tk.Entry, title: str, guidance: str
    ) -> float | None:
        try:
            value = float(field.get().strip())
        except ValueError:
            self.error(title, guidance)
            return None
        if value <= 0:
            self.error(title, guidance)
            return None
        return value
