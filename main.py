"""Application entry point for the Python Scientific Calculator."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from ui import CalculatorUI


class SplashScreen:
    """Brief non-blocking application splash shown before calculator setup."""

    def __init__(self, root: tk.Tk, on_complete: Callable[[], None]) -> None:
        self.root = root
        self.on_complete = on_complete
        self.window = tk.Toplevel(root)
        self.window.overrideredirect(True)
        self.window.configure(bg="#0b1120")
        width, height = 520, 330
        x = (self.window.winfo_screenwidth() - width) // 2
        y = (self.window.winfo_screenheight() - height) // 2
        self.window.geometry(f"{width}x{height}+{x}+{y}")

        card = tk.Frame(self.window, bg="#162033", padx=38, pady=30)
        card.pack(fill="both", expand=True, padx=3, pady=3)
        tk.Label(
            card, text="◆", bg="#162033", fg="#e11d48",
            font=("Segoe UI", 32, "bold"),
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Python Scientific Calculator", bg="#162033",
            fg="#f8fafc", font=("Segoe UI", 21, "bold"),
        ).pack()
        tk.Label(
            card, text="Version 1.0", bg="#162033", fg="#94a3b8",
            font=("Segoe UI", 10, "bold"),
        ).pack(pady=(5, 18))
        tk.Label(
            card, text="Developed By\nMuhammad Jafir Nawab", bg="#162033",
            fg="#cbd5e1", font=("Segoe UI", 11), justify="center",
        ).pack()
        self.loading = tk.StringVar(value="Loading...")
        tk.Label(
            card, textvariable=self.loading, bg="#162033", fg="#94a3b8",
            font=("Segoe UI", 9),
        ).pack(pady=(20, 7))
        style = ttk.Style(self.window)
        style.configure(
            "Splash.Horizontal.TProgressbar",
            troughcolor="#233149", background="#e11d48", borderwidth=0,
        )
        self.progress = ttk.Progressbar(
            card, maximum=100, mode="determinate",
            style="Splash.Horizontal.TProgressbar",
        )
        self.progress.pack(fill="x")
        self.step = 0
        self._animate()

    def _animate(self) -> None:
        self.step += 2
        self.progress["value"] = self.step
        self.loading.set(f"Loading{'.' * ((self.step // 12) % 3 + 1)}")
        if self.step >= 100:
            self.window.destroy()
            self.on_complete()
            return
        self.root.after(40, self._animate)


def main() -> None:
    """Create and run the calculator window."""
    root = tk.Tk()
    root.withdraw()

    def launch_calculator() -> None:
        CalculatorUI(root)
        root.deiconify()

    SplashScreen(root, launch_calculator)
    root.mainloop()


if __name__ == "__main__":
    main()
