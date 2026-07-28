"""Consistent professional dialogs shared by the calculator modules."""

import tkinter as tk


def show_error(
    parent: tk.Misc,
    title: str,
    explanation: str,
    suggestion: str = "Check the entered values and try again.",
) -> None:
    """Show a friendly modal error dialog with a suggested correction."""
    window = tk.Toplevel(parent)
    window.title(title)
    window.geometry("430x280")
    window.resizable(False, False)
    window.configure(bg="#0b1120")
    window.transient(parent.winfo_toplevel())
    window.grab_set()

    card = tk.Frame(window, bg="#162033", padx=24, pady=22)
    card.pack(fill="both", expand=True, padx=18, pady=18)
    heading = tk.Frame(card, bg="#162033")
    heading.pack(fill="x")
    tk.Label(
        heading, text="!", bg="#e11d48", fg="#ffffff",
        font=("Segoe UI", 16, "bold"), width=2, height=1,
    ).pack(side="left", padx=(0, 12))
    tk.Label(
        heading, text=title, bg="#162033", fg="#f8fafc",
        font=("Segoe UI", 15, "bold"), anchor="w",
    ).pack(side="left", fill="x", expand=True)
    tk.Label(
        card, text=explanation, bg="#162033", fg="#e2e8f0",
        font=("Segoe UI", 10), justify="left", anchor="w", wraplength=350,
    ).pack(fill="x", pady=(18, 10))
    tk.Label(
        card, text=f"Suggested fix: {suggestion}", bg="#162033", fg="#94a3b8",
        font=("Segoe UI", 9, "italic"), justify="left", anchor="w",
        wraplength=350,
    ).pack(fill="x")
    tk.Button(
        card, text="Close", command=window.destroy, bg="#e11d48", fg="#ffffff",
        activebackground="#be123c", activeforeground="#ffffff",
        font=("Segoe UI", 10, "bold"), bd=0, padx=20, pady=8,
    ).pack(anchor="e", pady=(18, 0))

