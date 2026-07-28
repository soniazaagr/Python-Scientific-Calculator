"""Tkinter user interface for the Python Scientific Calculator."""

import ast
import csv
import json
import math
import re
import tkinter as tk
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox

from dialogs import show_error as show_professional_error
from history import CalculationHistory
from settings import SettingsStore


class RoundedButton(tk.Canvas):
    """Rounded calculator button with lightweight hover and press animation."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None] | None,
        background: str,
        foreground: str,
        activebackground: str,
        font: tuple[str, int, str],
    ) -> None:
        super().__init__(
            parent,
            height=52,
            width=84,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._text = text
        self._command = command
        self._background = background
        self._foreground = foreground
        self._activebackground = activebackground
        self._font = font
        self._hover_progress = 0.0
        self._hover_target = 0.0
        self._pressed = False
        self._animation_job: str | None = None
        self.bind("<Button-1>", self._invoke)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Configure>", lambda _event: self._draw())
        self._draw()

    def cget(self, option: str) -> object:
        """Expose the text option used by the calculator's button wiring."""
        if option == "text":
            return self._text
        if option in {"bg", "background"}:
            return self._background
        if option in {"fg", "foreground"}:
            return self._foreground
        return super().cget(option)

    def configure(self, cnf: dict[str, object] | None = None, **kwargs: object) -> None:
        """Support standard button options while redrawing the rounded face."""
        options = dict(cnf or {})
        options.update(kwargs)
        if "text" in options:
            self._text = str(options.pop("text"))
        if "command" in options:
            self._command = options.pop("command")
        if "bg" in options or "background" in options:
            self._background = str(options.pop("bg", options.pop("background", self._background)))
        if "fg" in options or "foreground" in options:
            self._foreground = str(options.pop("fg", options.pop("foreground", self._foreground)))
        if "activebackground" in options:
            self._activebackground = str(options.pop("activebackground"))
        if "font" in options:
            self._font = options.pop("font")  # type: ignore[assignment]
        if options:
            super().configure(**options)
        self._draw()

    def _draw(self) -> None:
        """Draw a rounded rectangle and centered label within the widget bounds."""
        try:
            super().configure(bg=self.master.cget("bg"))
        except tk.TclError:
            pass
        self.delete("all")
        width = max(self.winfo_width(), 2)
        height = max(self.winfo_height(), 2)
        radius = min(14, width // 4, height // 4)
        fill = self._blend_color(
            self._background, self._activebackground, self._hover_progress
        )
        offset = 2 if self._pressed else 0
        shadow_color = self._blend_color(self._background, "#000000", 0.28)
        self._rounded_polygon(width, height, radius, 0, 3, shadow_color)
        self._rounded_polygon(width, height, radius, 0, offset, fill)
        self.create_text(
            width / 2,
            height / 2 + offset,
            text=self._text,
            fill=self._foreground,
            font=self._fitted_font(width - 14),
        )

    def _fitted_font(self, available_width: int) -> tuple[str, int, str]:
        """Shrink long captions only as much as needed to keep them visible."""
        family, requested_size, weight = self._font
        size = requested_size
        while size > 8:
            candidate = tkfont.Font(family=family, size=size, weight=weight)
            if candidate.measure(self._text) <= available_width:
                break
            size -= 1
        return family, size, weight

    def _rounded_polygon(
        self,
        width: int,
        height: int,
        radius: int,
        x_offset: int,
        y_offset: int,
        fill: str,
    ) -> None:
        """Draw one smooth rounded layer used by the face and its shadow."""
        points = [
            radius + x_offset, 1 + y_offset,
            width - radius - 1 + x_offset, 1 + y_offset,
            width - 2 + x_offset, radius + y_offset,
            width - 2 + x_offset, height - radius - 3 + y_offset,
            width - radius - 1 + x_offset, height - 3 + y_offset,
            radius + x_offset, height - 3 + y_offset,
            1 + x_offset, height - radius - 3 + y_offset,
            1 + x_offset, radius + y_offset,
        ]
        self.create_polygon(points, fill=fill, outline=fill, smooth=True)

    def _invoke(self, _event: tk.Event) -> None:
        """Run the configured command when the rounded button is clicked."""
        self._pressed = True
        self._draw()
        self.after(90, self._release)
        if self._command is not None:
            self._command()

    def _enter(self, _event: tk.Event) -> None:
        self._hover_target = 1.0
        self._animate_hover()

    def _leave(self, _event: tk.Event) -> None:
        self._hover_target = 0.0
        self._animate_hover()

    def _release(self) -> None:
        self._pressed = False
        self._draw()

    def _animate_hover(self) -> None:
        """Ease the face color toward its hover state without blocking Tk."""
        if self._animation_job is not None:
            self.after_cancel(self._animation_job)
        difference = self._hover_target - self._hover_progress
        if abs(difference) < 0.04:
            self._hover_progress = self._hover_target
            self._animation_job = None
            self._draw()
            return
        self._hover_progress += difference * 0.32
        self._draw()
        self._animation_job = self.after(16, self._animate_hover)

    @staticmethod
    def _blend_color(start: str, end: str, amount: float) -> str:
        """Return a color between two six-digit hexadecimal colors."""
        start_rgb = tuple(int(start[index : index + 2], 16) for index in (1, 3, 5))
        end_rgb = tuple(int(end[index : index + 2], 16) for index in (1, 3, 5))
        mixed = tuple(
            round(first + (second - first) * amount)
            for first, second in zip(start_rgb, end_rgb)
        )
        return f"#{mixed[0]:02x}{mixed[1]:02x}{mixed[2]:02x}"


class ToolTip:
    """Small delayed tooltip used for scientific controls."""

    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.window: tk.Toplevel | None = None
        self.job: str | None = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _schedule(self, _event: tk.Event) -> None:
        self.job = self.widget.after(450, self._show)

    def _show(self) -> None:
        if self.window is not None:
            return
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(
            f"+{self.widget.winfo_rootx() + 12}+{self.widget.winfo_rooty() + self.widget.winfo_height() + 6}"
        )
        tk.Label(
            self.window,
            text=self.text,
            bg="#111827",
            fg="#f8fafc",
            font=("Segoe UI", 9),
            padx=9,
            pady=5,
        ).pack()

    def _hide(self, _event: tk.Event | None = None) -> None:
        if self.job is not None:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


class CalculatorUI:
    """Build the visual layout of the scientific calculator application."""

    FONT_FAMILY = "Segoe UI"
    SCIENTIFIC_TOOLTIPS = {
        "sin": "Calculate Sine",
        "cos": "Calculate Cosine",
        "tan": "Calculate Tangent",
        "log": "Base-10 Logarithm",
        "ln": "Natural Logarithm",
        "√": "Square Root",
        "x²": "Square the Current Value",
        "xʸ": "Raise to a Power",
        "π": "Insert Pi",
        "e": "Insert Euler's Number",
    }
    THEMES = {
        "dark": {
            "background": "#0b1120",
            "panel": "#162033",
            "button": "#233149",
            "operator": "#d97706",
            "equals": "#e11d48",
            "text": "#f8fafc",
            "border": "#334766",
        },
        "light": {
            "background": "#edf2f7",
            "panel": "#ffffff",
            "button": "#dce6f2",
            "operator": "#c86608",
            "equals": "#db1f55",
            "text": "#172033",
            "border": "#b7c6d8",
        },
    }
    THEME_PATH = Path(__file__).resolve().parent / "data" / "theme.json"

    def __init__(self, root: tk.Tk) -> None:
        """Configure the main application window and create its widgets."""
        self.root = root
        self.settings_store = SettingsStore()
        has_saved_settings = self.settings_store.path.exists()
        self.settings = self.settings_store.load()
        self.theme = (
            str(self.settings["theme"]) if has_saved_settings else self._load_theme()
        )
        self.settings["theme"] = self.theme
        self._set_theme_colors()
        self.root.title("Python Scientific Calculator")
        self.root.geometry("500x920")
        self.root.minsize(470, 840)
        self.root.configure(bg=self.BACKGROUND)
        self._set_window_icon()
        self.first_number: str | None = None
        self.selected_operator: str | None = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = False
        self.memory_value = 0.0
        self.memory_has_value = False
        self.undo_stack: list[str] = []
        self.redo_stack: list[str] = []
        self._restoring_display = False
        self.history_store = CalculationHistory()
        self.history = self.history_store.load()
        self._history_refreshers: list[Callable[[], None]] = []
        self.theme_button: RoundedButton | None = None
        self.sound_enabled = bool(self.settings["sound_enabled"])
        self.history_enabled = bool(self.settings["history_enabled"])
        self.display_font_size = int(self.settings["font_size"])
        self.sound_button: RoundedButton | None = None
        self.status_var = tk.StringVar(value="Ready")

        self._create_layout()
        self._connect_numeric_buttons()
        self._connect_operator_buttons()
        self._connect_scientific_buttons()
        self._connect_equals_button()
        self._connect_utility_buttons()
        self._connect_history_button()
        self._connect_theme_button()
        self._connect_sound_button()
        self._connect_extended_buttons()
        self._connect_keyboard_events()
        self._apply_theme()
        self._refresh_sound_caption()
        self._save_settings()

    def _create_layout(self) -> None:
        """Create and arrange the display, control, and keypad sections."""
        # Main container keeps the calculator sections consistently spaced.
        main_frame = tk.Frame(self.root, bg=self.BACKGROUND, padx=22, pady=18)
        main_frame.pack(fill="both", expand=True)

        title_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        title_frame.pack(fill="x", pady=(0, 12))
        title_icon = tk.Label(
            title_frame,
            text="◆",
            font=(self.FONT_FAMILY, 17, "bold"),
            bg=self.BACKGROUND,
            fg=self.EQUALS,
        )
        title_icon._calculator_accent = True  # type: ignore[attr-defined]
        title_icon.pack(side="left", padx=(2, 9))
        tk.Label(
            title_frame,
            text="Scientific Calculator",
            font=(self.FONT_FAMILY, 19, "bold"),
            bg=self.BACKGROUND,
            fg=self.TEXT,
        ).pack(side="left")
        tk.Button(
            title_frame, text="Help", command=self._show_help,
            bg=self.BUTTON, fg=self.TEXT, activebackground=self.BORDER,
            activeforeground=self.TEXT, font=(self.FONT_FAMILY, 9, "bold"),
            bd=0, padx=14, pady=7,
        ).pack(side="right")

        # Header provides a reserved location for the calculation-history control.
        header_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        header_frame.pack(fill="x", pady=(2, 15))
        self._create_button(header_frame, "History", 0, 0, button_type="secondary")
        self._create_button(header_frame, "Theme", 0, 1, button_type="secondary")
        self._create_button(header_frame, "Sound: On", 0, 2, button_type="secondary")
        self._create_button(header_frame, "Tools", 0, 3, button_type="secondary")
        for column in range(4):
            header_frame.columnconfigure(column, weight=1, uniform="header")

        action_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        action_frame.pack(fill="x", pady=(0, 15))
        for column, label in enumerate(
            ("Copy Result", "Paste Expression", "Settings", "About")
        ):
            action_frame.columnconfigure(column, weight=1, uniform="actions")
            self._create_button(
                action_frame, label, 0, column, button_type="secondary"
            )

        # Display frame presents the calculator output area without any input logic.
        display_frame = tk.Frame(
            main_frame,
            bg=self.BORDER,
            padx=2,
            pady=2,
        )
        display_frame._calculator_border = True  # type: ignore[attr-defined]
        display_frame.pack(fill="x", pady=(0, 18))
        self.display = tk.Entry(
            display_frame,
            font=(self.FONT_FAMILY, 38, "bold"),
            justify="right",
            state="readonly",
            bd=0,
            relief="flat",
            readonlybackground=self.PANEL,
            fg=self.TEXT,
            highlightthickness=1,
            highlightbackground="#3d465e",
        )
        self.display.pack(fill="x", ipady=27)

        # Scientific frame groups advanced controls in a compact five-column grid.
        scientific_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        scientific_frame.pack(fill="x", pady=(0, 12))
        scientific_labels = [
            ["sin", "cos", "tan", "log", "ln"],
            ["√", "x²", "xʸ", "π", "e"],
        ]
        self._populate_grid(scientific_frame, scientific_labels, button_type="scientific")

        memory_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        memory_frame.pack(fill="x", pady=(0, 10))
        self._populate_grid(
            memory_frame,
            [["MC", "MR", "MS", "M+", "M-"]],
            button_type="utility",
        )

        # Utility frame contains clearing, editing, percentage, and sign controls.
        utility_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        utility_frame.pack(fill="x", pady=(0, 12))
        utility_labels = [["C", "CE", "⌫", "%", "±"]]
        self._populate_grid(utility_frame, utility_labels, button_type="utility")

        # Keypad frame contains digits, grouping symbols, and arithmetic operators.
        keypad_frame = tk.Frame(main_frame, bg=self.BACKGROUND)
        keypad_frame.pack(fill="both", expand=True)
        keypad_labels = [
            ["7", "8", "9", "(", "÷"],
            ["4", "5", "6", ")", "×"],
            ["1", "2", "3", "!", "-"],
            ["0", ".", "", "", "+"],
        ]
        self._populate_grid(keypad_frame, keypad_labels)
        equals_button = self._create_button(
            keypad_frame, "=", 3, 2, button_type="equals"
        )
        equals_button.grid_configure(columnspan=2, padx=5, pady=5)

        # A compact status line reports actions without changing the keypad layout.
        self.status_bar = tk.Label(
            main_frame,
            textvariable=self.status_var,
            anchor="w",
            bg=self.BACKGROUND,
            fg=self.TEXT,
            bd=0,
            pady=6,
            font=(self.FONT_FAMILY, 9, "bold"),
        )
        self.status_bar.pack(fill="x", pady=(8, 0))

    def _populate_grid(
        self, parent: tk.Frame, labels: list[list[str]], button_type: str = "default"
    ) -> None:
        """Add visual-only buttons to a uniformly sized grid frame."""
        for column in range(5):
            parent.columnconfigure(column, weight=1, uniform="calculator")
        for row, row_labels in enumerate(labels):
            parent.rowconfigure(row, weight=1, uniform="calculator")
            for column, label in enumerate(row_labels):
                if label:
                    self._create_button(parent, label, row, column, button_type)

    def _create_button(
        self,
        parent: tk.Frame,
        label: str,
        row: int,
        column: int,
        button_type: str = "default",
    ) -> RoundedButton:
        """Create and position an unconnected calculator button."""
        # Colors distinguish ordinary, scientific, operator, and primary controls.
        is_operator = label in {"+", "-", "×", "÷", ":"}
        background = (
            self.EQUALS
            if button_type == "equals"
            else self.OPERATOR
            if is_operator
            else self.PANEL
            if button_type == "secondary"
            else self.BUTTON
        )
        font_size = 25 if button_type == "equals" else 11 if button_type == "scientific" else 13

        hover_background = RoundedButton._blend_color(background, "#ffffff", 0.10)
        button = RoundedButton(
            parent,
            text=label,
            command=self._play_click_sound,
            background=background,
            foreground=self.TEXT,
            activebackground=background,
            font=(self.FONT_FAMILY, font_size, "bold"),
        )
        button._calculator_button_type = button_type  # type: ignore[attr-defined]
        button.configure(activebackground=hover_background)
        if button_type == "equals":
            button.configure(height=64)
        button.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)
        if label in self.SCIENTIFIC_TOOLTIPS:
            ToolTip(button, self.SCIENTIFIC_TOOLTIPS[label])
        return button

    def _connect_numeric_buttons(self) -> None:
        """Connect only the existing digit and decimal-point buttons."""
        # No layout, style, operator, or scientific-button configuration is changed.
        for widget in self._find_buttons(self.root):
            label = widget.cget("text")
            if label.isdigit() or label == ".":
                self._set_button_command(
                    widget, lambda value=label: self._append_to_display(value)
                )

    def _connect_operator_buttons(self) -> None:
        """Connect only the existing basic arithmetic operator buttons."""
        for widget in self._find_buttons(self.root):
            label = widget.cget("text")
            if label in {"+", "-", "×", "÷", ":"}:
                self._set_button_command(
                    widget, lambda value=label: self._select_operator(value)
                )

    def _connect_scientific_buttons(self) -> None:
        """Connect the existing scientific buttons to their math operations."""
        unary_functions = {
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "log": math.log10,
            "ln": math.log,
            "√": math.sqrt,
            "x²": lambda value: math.pow(value, 2),
        }
        constants = {"π": math.pi, "e": math.e}

        for widget in self._find_buttons(self.root):
            label = widget.cget("text")
            if label in unary_functions:
                self._set_button_command(
                    widget,
                    lambda name=label, function=unary_functions[label]: self._apply_unary_function(
                        name, function
                    ),
                )
            elif label == "xʸ":
                self._set_button_command(widget, lambda: self._select_operator("xʸ"))
            elif label in constants:
                self._set_button_command(
                    widget, lambda value=constants[label]: self._insert_constant(value)
                )

    def _connect_equals_button(self) -> None:
        """Connect the existing equals button to complete a basic operation."""
        for widget in self._find_buttons(self.root):
            if widget.cget("text") == "=":
                self._set_button_command(widget, self._calculate_result)

    def _connect_utility_buttons(self) -> None:
        """Connect the existing clear and backspace controls only."""
        for widget in self._find_buttons(self.root):
            label = widget.cget("text")
            if label == "C":
                self._set_button_command(widget, self._clear_calculation)
            elif label == "CE":
                self._set_button_command(widget, self._clear_entry)
            elif label == "⌫":
                self._set_button_command(widget, self._backspace)
            elif label == "%":
                self._set_button_command(widget, self._apply_percentage)
            elif label == "±":
                self._set_button_command(widget, self._toggle_sign)
            elif label == "!":
                self._set_button_command(widget, self._apply_factorial)
            elif label in {"(", ")"}:
                self._set_button_command(
                    widget, lambda value=label: self._append_bracket(value)
                )

    def _connect_history_button(self) -> None:
        """Connect the existing History button without changing the main layout."""
        for widget in self._find_buttons(self.root):
            if widget.cget("text") == "History":
                self._set_button_command(widget, self._show_history)

    def _connect_theme_button(self) -> None:
        """Connect the theme toggle added beside the existing History control."""
        for widget in self._find_buttons(self.root):
            if widget.cget("text") == "Theme":
                self.theme_button = widget
                self._set_button_command(widget, self._toggle_theme)

    def _connect_sound_button(self) -> None:
        """Connect the sound control added beside the theme toggle."""
        for widget in self._find_buttons(self.root):
            if widget.cget("text") == "Sound: On":
                self.sound_button = widget
                self._set_button_command(widget, self._toggle_sound)

    def _connect_extended_buttons(self) -> None:
        """Connect memory, clipboard, settings, and information controls."""
        actions: dict[str, Callable[[], None]] = {
            "MC": self._memory_clear,
            "MR": self._memory_recall,
            "MS": self._memory_store,
            "M+": self._memory_add,
            "M-": self._memory_subtract,
            "Copy Result": self._copy_display,
            "Paste Expression": self._paste_expression,
            "Settings": self._show_settings,
            "About": self._show_about,
            "Tools": self._show_tools_center,
        }
        for widget in self._find_buttons(self.root):
            label = str(widget.cget("text"))
            if label in actions:
                self._set_button_command(widget, actions[label])

    def _show_tools_center(self) -> None:
        """Open the independent utilities launcher."""
        from tools.center import ToolsCenter

        ToolsCenter(self.root)
        self._set_status("Tools Center Opened")

    def _play_click_sound(self) -> None:
        """Play the platform's built-in notification sound when enabled."""
        if self.sound_enabled:
            self.root.bell()

    def _set_button_command(
        self, widget: RoundedButton, action: Callable[[], None]
    ) -> None:
        """Attach a button action while preserving the shared click-sound behavior."""
        def command() -> None:
            self._play_click_sound()
            action()

        widget.configure(command=command)

    def _toggle_sound(self) -> None:
        """Switch click sounds on or off without affecting calculator actions."""
        self.sound_enabled = not self.sound_enabled
        self._refresh_sound_caption()
        self._save_settings()
        self._set_status("Sound Changed")

    def _refresh_sound_caption(self) -> None:
        """Keep the complete sound caption visible and synchronized."""
        if self.sound_button is not None:
            state = "On" if self.sound_enabled else "Off"
            self.sound_button.configure(text=f"Sound: {state}")

    def _set_window_icon(self) -> None:
        """Create a small built-in calculator mark for the native title bar."""
        try:
            icon = tk.PhotoImage(width=32, height=32)
            icon.put(self.BACKGROUND, to=(0, 0, 32, 32))
            icon.put(self.EQUALS, to=(4, 3, 28, 29))
            icon.put(self.PANEL, to=(8, 7, 24, 13))
            for left, top in ((8, 17), (15, 17), (8, 23), (15, 23)):
                icon.put(self.TEXT, to=(left, top, left + 4, top + 3))
            self.root.iconphoto(True, icon)
            self._window_icon = icon
        except tk.TclError:
            self._window_icon = None

    def _save_settings(self) -> None:
        """Persist all user-configurable preferences."""
        self.settings.update(
            {
                "theme": self.theme,
                "sound_enabled": self.sound_enabled,
                "history_enabled": self.history_enabled,
                "font_size": self.display_font_size,
            }
        )
        self.settings_store.save(self.settings)

    def _display_number(self) -> float | None:
        """Return a finite displayed number for memory operations."""
        try:
            value = float(self.display.get())
        except ValueError:
            self._show_action_error("Memory requires a calculated number")
            return None
        if not math.isfinite(value):
            self._show_action_error("Memory requires a finite number")
            return None
        return value

    def _show_action_error(self, message: str) -> None:
        """Report a command error without changing the calculator display."""
        self._set_status(message)
        show_professional_error(
            self.root, "Invalid Action", message,
            "Complete the current expression, then try the action again.",
        )

    def _memory_clear(self) -> None:
        self.memory_value = 0.0
        self.memory_has_value = False
        self._set_status("Memory Cleared")

    def _memory_store(self) -> None:
        value = self._display_number()
        if value is not None:
            self.memory_value = value
            self.memory_has_value = True
            self._set_status("Memory Saved")

    def _memory_add(self) -> None:
        value = self._display_number()
        if value is not None:
            self.memory_value = (self.memory_value if self.memory_has_value else 0.0) + value
            self.memory_has_value = True
            self._set_status("Added to Memory")

    def _memory_subtract(self) -> None:
        value = self._display_number()
        if value is not None:
            self.memory_value = (self.memory_value if self.memory_has_value else 0.0) - value
            self.memory_has_value = True
            self._set_status("Subtracted from Memory")

    def _memory_recall(self) -> None:
        value = self.memory_value if self.memory_has_value else 0.0
        text = str(int(value)) if value.is_integer() else str(value)
        if self.expression_mode:
            current = self.display.get()
            if current and (current[-1].isdigit() or current[-1] in ".)²"):
                return
            self._update_display(f"{current}{text}")
        elif self.expression_prefix:
            self.awaiting_second_number = False
            self._update_display(f"{self.expression_prefix}{text}")
        else:
            self._update_display(text)
        self._set_status("Memory Recalled")

    def _copy_display(self) -> None:
        """Copy the current display exactly as shown."""
        value = self.display.get()
        if not value:
            self._set_status("Nothing to Copy")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.root.update_idletasks()
        self._set_status("Copied")

    def _paste_expression(self) -> None:
        """Paste only syntax supported by the existing expression parser."""
        try:
            value = self.root.clipboard_get().strip()
        except tk.TclError:
            self._show_action_error("Clipboard does not contain text")
            return
        if not self._is_valid_pasted_expression(value):
            self._show_action_error("Invalid pasted expression")
            return
        self.first_number = None
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = True
        self._update_display(value)
        self._set_status("Expression Pasted")

    def _is_valid_pasted_expression(self, value: str) -> bool:
        """Validate pasted calculator syntax without executing it."""
        if not value or len(value) > 500:
            return False
        if re.fullmatch(r"[0-9+\-×÷:*/().²^\sA-Za-z]+", value) is None:
            return False
        normalized = (
            value.replace("×", "*")
            .replace("÷", "/")
            .replace(":", "/")
            .replace("^", "**")
            .replace("²", "**2")
        )
        try:
            parsed = ast.parse(normalized, mode="eval")
        except SyntaxError:
            return False
        allowed_nodes = (
            ast.Expression, ast.Constant, ast.UnaryOp, ast.BinOp, ast.Call,
            ast.Name, ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow,
            ast.UAdd, ast.USub,
        )
        allowed_names = {"sin", "cos", "tan", "log", "ln", "sqrt"}
        return all(
            isinstance(node, allowed_nodes)
            and (not isinstance(node, ast.Name) or node.id in allowed_names)
            for node in ast.walk(parsed)
        )

    def _show_settings(self) -> None:
        """Open the persistent calculator settings window."""
        window = tk.Toplevel(self.root)
        window.title("Calculator Settings")
        window.geometry("440x500")
        window.resizable(False, False)
        window.configure(bg=self.BACKGROUND)
        window.transient(self.root)

        theme_var = tk.StringVar(value=self.theme)
        sound_var = tk.BooleanVar(value=self.sound_enabled)
        history_var = tk.BooleanVar(value=self.history_enabled)
        font_var = tk.IntVar(value=self.display_font_size)

        tk.Label(
            window, text="Settings", bg=self.BACKGROUND, fg=self.TEXT,
            font=(self.FONT_FAMILY, 20, "bold"),
        ).pack(anchor="w", padx=26, pady=(24, 4))
        tk.Label(
            window, text="Personalize your calculator experience",
            bg=self.BACKGROUND, fg=self.TEXT, font=(self.FONT_FAMILY, 9),
        ).pack(anchor="w", padx=26, pady=(0, 16))
        panel = tk.Frame(
            window, bg=self.PANEL, padx=22, pady=17,
            highlightthickness=1, highlightbackground=self.BORDER,
        )
        panel.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        def heading(text: str) -> None:
            tk.Label(
                panel, text=text, bg=self.PANEL, fg=self.TEXT,
                font=(self.FONT_FAMILY, 11, "bold"), anchor="w",
            ).pack(fill="x", pady=(10, 5))

        heading("Theme")
        theme_row = tk.Frame(panel, bg=self.PANEL)
        theme_row.pack(fill="x")
        for label, value in (("Dark", "dark"), ("Light", "light")):
            tk.Radiobutton(
                theme_row, text=label, value=value, variable=theme_var,
                bg=self.PANEL, fg=self.TEXT, selectcolor=self.BUTTON,
                activebackground=self.PANEL, activeforeground=self.TEXT,
            ).pack(side="left", padx=(0, 14))

        heading("Preferences")
        for text, variable in (
            ("Enable sound", sound_var),
            ("Save calculation history", history_var),
        ):
            tk.Checkbutton(
                panel, text=text, variable=variable, bg=self.PANEL, fg=self.TEXT,
                selectcolor=self.BUTTON, activebackground=self.PANEL,
                activeforeground=self.TEXT, anchor="w",
            ).pack(fill="x", pady=2)

        heading("Display Font Size")
        tk.Scale(
            panel, from_=20, to=42, orient="horizontal", variable=font_var,
            bg=self.PANEL, fg=self.TEXT, highlightthickness=0,
            troughcolor=self.BUTTON, activebackground=self.EQUALS,
        ).pack(fill="x")

        controls = tk.Frame(window, bg=self.BACKGROUND)
        controls.pack(fill="x", padx=24, pady=(0, 22))
        tk.Button(
            controls, text="Clear History", command=self._confirm_clear_history,
            bg=self.BUTTON, fg=self.TEXT, bd=0, padx=12, pady=8,
        ).pack(side="left")

        def apply_settings() -> None:
            selected_theme = theme_var.get()
            self.sound_enabled = sound_var.get()
            self.history_enabled = history_var.get()
            self.display_font_size = font_var.get()
            self._save_settings()
            self._refresh_sound_caption()
            self._update_display(self.display.get())
            if selected_theme != self.theme:
                self._toggle_theme()
            self._set_status("Settings Saved")

        tk.Button(
            controls, text="Save", command=apply_settings,
            bg=self.EQUALS, fg="#ffffff", bd=0, padx=18, pady=8,
        ).pack(side="right")

    def _show_about(self) -> None:
        """Show application identity and version information."""
        window = tk.Toplevel(self.root)
        window.title("About")
        window.geometry("500x520")
        window.resizable(False, False)
        window.configure(bg=self.BACKGROUND)
        window.transient(self.root)
        card = tk.Frame(
            window, bg=self.PANEL, padx=34, pady=28,
            highlightthickness=1, highlightbackground=self.BORDER,
        )
        card.pack(fill="both", expand=True, padx=22, pady=22)
        tk.Label(
            card, text="◆", bg=self.PANEL, fg=self.EQUALS,
            font=(self.FONT_FAMILY, 30, "bold"),
        ).pack(pady=(4, 8))
        tk.Label(
            card, text="Python Scientific Calculator",
            bg=self.PANEL, fg=self.TEXT,
            font=(self.FONT_FAMILY, 17, "bold"), wraplength=390,
            justify="center",
        ).pack()
        tk.Label(
            card, text="Version 1.0", bg=self.PANEL, fg=self.TEXT,
            font=(self.FONT_FAMILY, 10, "bold"),
        ).pack(pady=(5, 18))
        tk.Label(
            card,
            text=(
                "Developer\nMuhammad Jafir Nawab\n\n"
                "Built with Python and Tkinter\nScientific Calculator\n\n"
                "Copyright © 2026 Muhammad Jafir Nawab"
            ),
            bg=self.PANEL, fg=self.TEXT,
            font=(self.FONT_FAMILY, 10), justify="center", wraplength=390,
        ).pack(pady=8)
        tk.Button(
            card, text="Close", command=window.destroy,
            bg=self.EQUALS, fg="#ffffff", activebackground=self.EQUALS,
            activeforeground="#ffffff", bd=0, padx=24, pady=9,
            font=(self.FONT_FAMILY, 10, "bold"),
        ).pack(side="bottom", pady=(14, 0))

    def _show_help(self) -> None:
        """Open a concise guide to the calculator and its shortcuts."""
        window = tk.Toplevel(self.root)
        window.title("Calculator Help")
        window.geometry("520x600")
        window.minsize(460, 500)
        window.configure(bg=self.BACKGROUND)
        window.transient(self.root)
        tk.Label(
            window, text="Help & Quick Guide", bg=self.BACKGROUND, fg=self.TEXT,
            font=(self.FONT_FAMILY, 20, "bold"), anchor="w",
        ).pack(fill="x", padx=24, pady=(22, 12))
        frame = tk.Frame(window, bg=self.BORDER, padx=1, pady=1)
        frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")
        guide = tk.Text(
            frame, bg=self.PANEL, fg=self.TEXT, bd=0, padx=18, pady=16,
            font=(self.FONT_FAMILY, 10), wrap="word",
            yscrollcommand=scrollbar.set, spacing3=6,
        )
        guide.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=guide.yview)
        guide.insert(
            "1.0",
            "CALCULATOR\nEnter numbers and operators, then press = or Enter.\n\n"
            "SCIENTIFIC FUNCTIONS\nUse sin, cos, tan, log, ln, square root, "
            "powers, π, and e with the current value or expression.\n\n"
            "MEMORY BUTTONS\nMS stores, MR recalls, MC clears, and M+ / M- "
            "adjust the stored value.\n\n"
            "HISTORY\nOpen History to review, clear, or export calculations.\n\n"
            "TOOLS CENTER\nOpen Tools for currency, BMI, age, date difference, "
            "random number, and equation utilities.\n\n"
            "KEYBOARD SHORTCUTS\n"
            "Enter: calculate\nBackspace: remove character\nDelete: clear entry\n"
            "Escape: clear calculation\nCtrl+Z: undo\nCtrl+Y: redo\n"
            "Numbers, decimal, brackets, and arithmetic operators work directly.",
        )
        guide.configure(state="disabled")
        tk.Button(
            window, text="Close", command=window.destroy,
            bg=self.EQUALS, fg="#ffffff", bd=0, padx=22, pady=9,
            font=(self.FONT_FAMILY, 10, "bold"),
        ).pack(pady=(0, 20))

    def _load_theme(self) -> str:
        """Load the saved theme, defaulting safely to the dark theme."""
        try:
            saved_theme = json.loads(self.THEME_PATH.read_text(encoding="utf-8"))
            theme = saved_theme.get("theme") if isinstance(saved_theme, dict) else None
        except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
            theme = None

        if theme not in self.THEMES:
            theme = "dark"
            self._save_theme(theme)
        return theme

    def _save_theme(self, theme: str) -> None:
        """Persist the selected theme in the application data directory."""
        self.THEME_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.THEME_PATH.write_text(
            json.dumps({"theme": theme}, indent=2), encoding="utf-8"
        )

    def _set_theme_colors(self) -> None:
        """Set instance color values used by existing widget-creation code."""
        colors = self.THEMES[self.theme]
        self.BACKGROUND = colors["background"]
        self.PANEL = colors["panel"]
        self.BUTTON = colors["button"]
        self.OPERATOR = colors["operator"]
        self.EQUALS = colors["equals"]
        self.TEXT = colors["text"]
        self.BORDER = colors["border"]

    def _toggle_theme(self) -> None:
        """Switch between dark and light themes and save the new selection."""
        self.theme = "light" if self.theme == "dark" else "dark"
        self._save_theme(self.theme)
        self.settings["theme"] = self.theme
        self._save_settings()
        self._apply_theme()
        self._set_status("Theme Changed")

    def _apply_theme(self) -> None:
        """Apply the selected palette to the existing widget hierarchy."""
        self._set_theme_colors()
        self.root.configure(bg=self.BACKGROUND)
        self._style_widgets(self.root)
        if self.theme_button is not None:
            next_theme = "Light" if self.theme == "dark" else "Dark"
            self.theme_button.configure(text=f"{next_theme} Theme")

    def _style_widgets(self, parent: tk.Misc) -> None:
        """Restyle existing widgets without adding or moving any of them."""
        for widget in parent.winfo_children():
            if isinstance(widget, (tk.Frame, tk.Toplevel)):
                widget.configure(
                    bg=(
                        self.BORDER
                        if getattr(widget, "_calculator_border", False)
                        else self.BACKGROUND
                    )
                )
            elif isinstance(widget, tk.Entry):
                widget.configure(
                    readonlybackground=self.PANEL,
                    fg=self.TEXT,
                    highlightbackground=self.BORDER,
                )
            elif isinstance(widget, tk.Text):
                widget.configure(bg=self.PANEL, fg=self.TEXT)
            elif isinstance(widget, tk.Label):
                widget.configure(
                    bg=self.BACKGROUND,
                    fg=(
                        self.EQUALS
                        if getattr(widget, "_calculator_accent", False)
                        else self.TEXT
                    ),
                )
            elif isinstance(widget, RoundedButton):
                label = str(widget.cget("text"))
                background = (
                    self.EQUALS
                    if label == "="
                    else self.OPERATOR
                    if label in {"+", "-", "×", "÷", ":"}
                    else self.PANEL
                    if getattr(widget, "_calculator_button_type", "") == "secondary"
                    else self.BUTTON
                )
                widget.configure(
                    background=background,
                    foreground=self.TEXT,
                    activebackground=RoundedButton._blend_color(
                        background, "#ffffff", 0.10
                    ),
                )
            elif isinstance(widget, tk.Button):
                label = widget.cget("text")
                background = (
                    self.EQUALS
                    if label == "="
                    else self.OPERATOR
                    if label in {"+", "-", "×", "÷", ":"}
                    else self.PANEL
                    if label
                    in {
                        "History",
                        "Theme",
                        "Light Theme",
                        "Dark Theme",
                        "Sound: On",
                        "Sound: Off",
                    }
                    else self.BUTTON
                )
                widget.configure(
                    bg=background,
                    fg=self.TEXT,
                    activebackground=background,
                    activeforeground=self.TEXT,
                )
            self._style_widgets(widget)

    def _show_history(self) -> None:
        """Open a dialog containing the newest saved calculations."""
        history_window = tk.Toplevel(self.root)
        history_window.title("Calculation History")
        history_window.geometry("440x520")
        history_window.minsize(380, 420)
        history_window.configure(bg=self.BACKGROUND)

        tk.Label(
            history_window,
            text="Calculation History",
            bg=self.BACKGROUND,
            fg=self.TEXT,
            font=(self.FONT_FAMILY, 17, "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(18, 10))

        history_frame = tk.Frame(history_window, bg=self.BORDER, padx=1, pady=1)
        history_frame._calculator_border = True  # type: ignore[attr-defined]
        history_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        scrollbar = tk.Scrollbar(history_frame, bd=0)
        scrollbar.pack(side="right", fill="y")
        history_text = tk.Text(
            history_frame,
            width=38,
            height=20,
            bg=self.PANEL,
            fg=self.TEXT,
            bd=0,
            padx=14,
            pady=14,
            font=(self.FONT_FAMILY, 11),
            spacing1=2,
            spacing3=6,
            wrap="word",
            yscrollcommand=scrollbar.set,
            state="normal",
        )
        history_text.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=history_text.yview)

        def refresh_history() -> None:
            if not history_window.winfo_exists():
                return
            history_text.configure(state="normal")
            history_text.delete("1.0", tk.END)
            if self.history:
                entries = [
                    (
                        f"Expression: {entry['expression']}\n"
                        f"Answer: {entry['result']}\n"
                        f"Date: {self._format_history_date(entry['date'])}\n"
                        f"Time: {self._format_history_time(entry['time'])}"
                    )
                    for entry in self.history
                ]
                history_text.insert("1.0", "\n\n".join(entries))
                history_text.see(tk.END)
            else:
                history_text.insert("1.0", "No calculations yet.")
            history_text.configure(state="disabled")

        refresh_history()
        self._history_refreshers.append(refresh_history)

        def unregister_history(_event: tk.Event) -> None:
            if refresh_history in self._history_refreshers:
                self._history_refreshers.remove(refresh_history)

        history_window.bind("<Destroy>", unregister_history, add="+")

        history_controls = tk.Frame(history_window, bg=self.BACKGROUND)
        history_controls.pack(fill="x", padx=13, pady=(0, 13))
        for column, (label, action) in enumerate(
            (
                ("Export History", self._export_history),
                (
                    "Clear History",
                    lambda: self._clear_history_and_refresh(refresh_history),
                ),
            )
        ):
            history_controls.columnconfigure(column, weight=1, uniform="history")
            button = RoundedButton(
                history_controls,
                text=label,
                command=None,
                background=self.BUTTON,
                foreground=self.TEXT,
                activebackground=RoundedButton._blend_color(
                    self.BUTTON, "#ffffff", 0.10
                ),
                font=(self.FONT_FAMILY, 11, "bold"),
            )
            self._set_button_command(button, action)
            button.grid(row=0, column=column, sticky="ew", padx=5)
        self._set_status("History Opened")

    def _clear_history(self) -> None:
        """Clear every saved calculation from the current history."""
        self.history_store.clear(self.history)
        for refresh in tuple(self._history_refreshers):
            refresh()
        self._set_status("History Cleared")

    def _clear_history_window(self, history_window: tk.Toplevel) -> None:
        """Backward-compatible history clear action without closing its window."""
        if self._confirm_clear_history() and history_window.winfo_exists():
            for refresh in tuple(self._history_refreshers):
                refresh()

    def _clear_history_and_refresh(self, refresh: Callable[[], None]) -> None:
        """Confirm, clear, and redraw the existing history window."""
        if self._confirm_clear_history():
            refresh()

    @staticmethod
    def _format_history_date(value: str) -> str:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d %B %Y")

    @staticmethod
    def _format_history_time(value: str) -> str:
        return datetime.strptime(value, "%H:%M:%S").strftime("%I:%M %p").lstrip("0")

    def _confirm_clear_history(self) -> bool:
        """Clear history only after explicit user confirmation."""
        confirmed = messagebox.askyesno(
            "Clear History",
            "Are you sure you want to clear all calculation history?",
            parent=self.root,
        )
        if confirmed:
            self._clear_history()
        return confirmed

    def _export_history(self) -> None:
        """Export history as text, CSV, or JSON based on the selected suffix."""
        if not self.history:
            messagebox.showinfo(
                "Export History", "There is no history to export.", parent=self.root
            )
            return
        destination = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export Calculation History",
            defaultextension=".txt",
            filetypes=(
                ("Text file", "*.txt"),
                ("CSV file", "*.csv"),
                ("JSON file", "*.json"),
            ),
        )
        if not destination:
            return
        path = Path(destination)
        try:
            if path.suffix.lower() == ".csv":
                with path.open("w", encoding="utf-8", newline="") as output:
                    writer = csv.DictWriter(
                        output,
                        fieldnames=("expression", "result", "date", "time"),
                        extrasaction="ignore",
                    )
                    writer.writeheader()
                    for entry in self.history:
                        writer.writerow(
                            {
                                "expression": entry["expression"],
                                "result": entry["result"],
                                "date": entry.get("date", ""),
                                "time": entry.get("time", ""),
                            }
                        )
            elif path.suffix.lower() == ".json":
                path.write_text(
                    json.dumps(self.history, indent=2), encoding="utf-8"
                )
            else:
                lines = [
                    (
                        f"{entry.get('date', '')} {entry.get('time', '')} | "
                        f"{entry['expression']} = {entry['result']}"
                    ).strip()
                    for entry in self.history
                ]
                path.write_text("\n".join(lines), encoding="utf-8")
        except OSError as error:
            show_professional_error(
                self.root,
                "History Export Error",
                f"Could not export history:\n{error}",
                "Choose a writable folder and try exporting again.",
            )
            return
        self._set_status("History Exported")

    def _connect_keyboard_events(self) -> None:
        """Connect keyboard input to the same handlers as the calculator buttons."""
        self.root.bind("<Key>", self._handle_keypress)

    def _handle_keypress(self, event: tk.Event) -> str | None:
        """Route supported keyboard keys through the existing calculator actions."""
        if event.state & 0x4 and event.keysym.lower() == "z":
            self._undo()
        elif event.state & 0x4 and event.keysym.lower() == "y":
            self._redo()
        elif event.char.isdigit() or event.char == ".":
            self._append_to_display(event.char)
        elif event.char in {"+", "-", ":"}:
            self._select_operator(event.char)
        elif event.char == "*":
            self._select_operator("×")
        elif event.char == "/":
            self._select_operator("÷")
        elif event.char in {"(", ")"}:
            self._append_bracket(event.char)
        elif event.keysym in {"Return", "KP_Enter"}:
            self._calculate_result()
        elif event.keysym == "BackSpace":
            self._backspace()
        elif event.keysym == "Delete":
            self._clear_entry()
        elif event.char == "!":
            self._apply_factorial()
        elif event.keysym == "Escape":
            self._clear_calculation()
        else:
            return None

        return "break"

    def _undo(self) -> None:
        """Restore the previous display edit."""
        if not self.undo_stack:
            self._set_status("Nothing to Undo")
            return
        current = self.display.get()
        previous = self.undo_stack.pop()
        self.redo_stack.append(current)
        self._restore_display(previous)
        self._set_status("Undo")

    def _redo(self) -> None:
        """Restore the most recently undone display edit."""
        if not self.redo_stack:
            self._set_status("Nothing to Redo")
            return
        current = self.display.get()
        next_value = self.redo_stack.pop()
        self.undo_stack.append(current)
        self._restore_display(next_value)
        self._set_status("Redo")

    def _restore_display(self, value: str) -> None:
        """Restore a display snapshot in expression-safe calculator state."""
        self.first_number = None
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = bool(
            re.search(r"[+×÷:()²^]|[A-Za-z]|-(?!\d*$)", value)
        )
        self._restoring_display = True
        self._update_display(value)
        self._restoring_display = False

    def _find_buttons(self, parent: tk.Misc) -> list[RoundedButton]:
        """Return every button already created within a widget hierarchy."""
        buttons: list[RoundedButton] = []
        for child in parent.winfo_children():
            if isinstance(child, RoundedButton):
                buttons.append(child)
            buttons.extend(self._find_buttons(child))
        return buttons

    def _append_to_display(self, value: str) -> None:
        """Append a valid digit or decimal point to the current operand."""
        if self.expression_mode:
            display_text = self.display.get()
            if self._is_error_value(display_text):
                display_text = ""
            number = self._trailing_number(display_text)
            if value == "." and "." in number:
                return
            if value == "." and not number:
                value = "0."
            self._update_display(f"{display_text}{value}")
            return

        current_value = self._current_operand_text()

        # A new digit starts a fresh second operand or recovers from an error.
        if self.awaiting_second_number or self._is_error_value(current_value):
            current_value = ""
            self.awaiting_second_number = False

        # Each operand may contain only one decimal point.
        if value == ".":
            if "." in current_value:
                return
            if not current_value:
                current_value = "0"

        self._update_display(f"{self.expression_prefix}{current_value}{value}")

    def _select_operator(self, operator: str) -> None:
        """Store an operator after a valid first operand has been entered."""
        if self.expression_mode:
            display_text = self.display.get()
            if not display_text or self._is_error_value(display_text):
                return
            displayed_operator = "^" if operator == "xʸ" else operator
            if display_text[-1] in {"+", "-", "×", "÷", ":", "^"}:
                self._update_display(f"{display_text[:-1]}{displayed_operator}")
            elif display_text[-1] != "(":
                self._update_display(f"{display_text}{displayed_operator}")
            return

        # Replace the displayed operator while the second operand is still empty.
        # This keeps the expression to one trailing operator without evaluating it.
        if self.awaiting_second_number:
            display_text = self.display.get()
            if display_text and display_text[-1] in {"+", "-", "×", "÷", ":"}:
                self.selected_operator = operator
                self.expression_prefix = f"{display_text[:-1]}{operator}"
                self._update_display(self.expression_prefix)
            return

        current_value = self._current_operand_text()
        if not current_value or self._is_error_value(current_value):
            return

        # Complete an existing operation before beginning a chained one.
        if self.selected_operator is not None:
            self.expression_mode = True
            self.first_number = None
            self.selected_operator = None
            self.awaiting_second_number = False
            self.expression_prefix = ""
            self._update_display(f"{self.display.get()}{operator}")
            return

        self.first_number = current_value
        self.selected_operator = operator
        self.awaiting_second_number = True
        self.expression_prefix = f"{self.first_number}{operator}"
        self._update_display(self.expression_prefix)

    def _calculate_result(self) -> None:
        """Calculate and display the result of the stored basic operation."""
        if self.expression_mode:
            self._calculate_expression()
            return

        if (
            self.first_number is None
            or self.selected_operator is None
            or self.awaiting_second_number
        ):
            if not self.display.get():
                self._show_error("Error: Enter an expression")
            elif self.awaiting_second_number:
                self._show_error("Error: Incomplete expression")
            return

        try:
            first_number = float(self.first_number)
            second_number = float(self._current_operand_text())
            result = self._apply_operator(first_number, second_number)
        except (ValueError, ZeroDivisionError, OverflowError) as error:
            error_message = "Error"
            if isinstance(error, ZeroDivisionError):
                error_message = "Error: Cannot divide by zero"
            elif isinstance(error, OverflowError):
                error_message = "Error: Result is too large"
            elif self.selected_operator == "xʸ":
                error_message = "Error: Invalid power operation"
            self._show_error(error_message)
            return

        result_text = str(int(result)) if result.is_integer() else str(result)
        expression = f"{self.first_number}{self.selected_operator}{self._current_operand_text()}"
        self._save_successful_calculation(expression, result_text)
        self._update_display(result_text)
        self.first_number = result_text
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""

    def _apply_unary_function(
        self, name: str, function: Callable[[float], float]
    ) -> None:
        """Apply one math function to the currently entered operand."""
        current_value = self._current_operand_text()
        if self.expression_mode and name == "x²":
            if current_value and current_value[-1] not in "+-×÷:(^":
                self._update_display(f"{self.display.get()}²")
            return
        if not current_value or self._is_error_value(current_value):
            if not current_value:
                function_name = "sqrt" if name == "√" else name
                self.expression_mode = True
                self._update_display(f"{function_name}(")
            return

        try:
            operand = float(current_value)
        except ValueError:
            self._show_error("Error: Invalid number")
            return

        if name == "√" and operand < 0:
            self._show_error("Error: Square root needs a non-negative number")
            return
        if name in {"log", "ln"} and operand <= 0:
            self._show_error("Error: Logarithm needs a positive number")
            return

        try:
            result = function(operand)
        except OverflowError:
            self._show_error("Error: Result is too large")
            return
        except ValueError:
            self._show_error(f"Error: Cannot calculate {name}")
            return

        result_text = str(int(result)) if result.is_integer() else str(result)
        self._save_successful_calculation(f"{name}({current_value})", result_text)
        self.awaiting_second_number = False
        self._update_display(f"{self.expression_prefix}{result_text}")

    def _insert_constant(self, value: float) -> None:
        """Place a mathematical constant into the current operand."""
        if self._is_error_value(self._current_operand_text()):
            self._clear_calculation()

        if self.expression_mode:
            display_text = self.display.get()
            if display_text and (display_text[-1].isdigit() or display_text[-1] in ".)²"):
                return
            self._update_display(f"{display_text}{value}")
            return

        self.awaiting_second_number = False
        self._update_display(f"{self.expression_prefix}{value}")

    def _apply_percentage(self) -> None:
        """Convert the current operand to a standard calculator percentage."""
        current_value = self._current_operand_text()
        if not current_value or self._is_error_value(current_value):
            return

        try:
            percentage = float(current_value) / 100
            if self.selected_operator in {"+", "-"} and self.first_number is not None:
                percentage *= float(self.first_number)
        except ValueError:
            self._show_error()
            return

        percentage_text = (
            str(int(percentage)) if percentage.is_integer() else str(percentage)
        )
        self.awaiting_second_number = False
        self._update_display(f"{self.expression_prefix}{percentage_text}")

    def _apply_factorial(self) -> None:
        """Apply factorial to the current non-negative whole-number operand."""
        display_text = self.display.get()
        if not display_text or self._is_error_value(display_text):
            self._show_error("Invalid factorial")
            return

        number_text = self._trailing_number(display_text)
        number_start = len(display_text) - len(number_text)
        is_negative = (
            number_start > 0
            and display_text[number_start - 1] == "-"
            and (
                number_start == 1
                or display_text[number_start - 2] in "(+−-×÷:"
            )
        )
        try:
            number = float(number_text)
            if is_negative or number < 0 or not number.is_integer():
                raise ValueError
        except ValueError:
            self._show_error("Invalid factorial: enter a non-negative whole number")
            return

        if number > 10000:
            self._show_error("Invalid factorial: result is too large")
            return
        try:
            result_text = str(math.factorial(int(number)))
        except (OverflowError, ValueError):
            self._show_error("Invalid factorial: result is too large")
            return

        expression = f"{number_text}!"
        if self.expression_mode:
            self._update_display(f"{display_text[:number_start]}{result_text}")
        else:
            self._update_display(f"{self.expression_prefix}{result_text}")
        self.awaiting_second_number = False
        self._save_successful_calculation(expression, result_text)

    def _apply_operator(self, first_number: float, second_number: float) -> float:
        """Apply the stored basic arithmetic operator to two numbers."""
        if self.selected_operator == "+":
            return first_number + second_number
        if self.selected_operator == "-":
            return first_number - second_number
        if self.selected_operator == "×":
            return first_number * second_number
        if self.selected_operator == "÷":
            return first_number / second_number
        if self.selected_operator == ":":
            return first_number / second_number
        if self.selected_operator == "xʸ":
            return math.pow(first_number, second_number)
        raise ValueError("Unsupported operator")

    def _update_display(self, value: str) -> None:
        """Replace the read-only display text with a programmatic value."""
        current = self.display.get()
        if (
            current != value
            and not getattr(self, "_restoring_display", False)
            and hasattr(self, "undo_stack")
        ):
            self.undo_stack.append(current)
            del self.undo_stack[:-100]
            self.redo_stack.clear()
        length = len(value)
        base_size = getattr(self, "display_font_size", 34)
        font_size = (
            base_size
            if length <= 14
            else max(18, base_size - 7)
            if length <= 22
            else max(16, base_size - 13)
            if length <= 34
            else max(12, base_size - 18)
        )
        self.display.configure(state="normal")
        self.display.configure(font=(self.FONT_FAMILY, font_size, "bold"))
        self.display.delete(0, tk.END)
        self.display.insert(0, value)
        self.display.xview_moveto(1.0)
        self.display.configure(state="readonly")

    def _clear_calculation(self) -> None:
        """Clear the display and reset the stored calculator state."""
        self.first_number = None
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = False
        self._update_display("")

    def _clear_entry(self) -> None:
        """Clear only the operand currently being entered."""
        if self.expression_mode:
            display_text = self.display.get()
            end = len(display_text)
            start = end
            while start and (display_text[start - 1].isdigit() or display_text[start - 1] == "."):
                start -= 1
            self._update_display(display_text[:start])
            return

        if self.expression_prefix:
            self.awaiting_second_number = True
            self._update_display(self.expression_prefix)
        else:
            self._update_display("")

    def _toggle_sign(self) -> None:
        """Toggle the sign of the number currently being entered."""
        display_text = self.display.get()
        if not display_text or self._is_error_value(display_text):
            return

        if self.expression_mode:
            end = len(display_text)
            start = end
            while start and (display_text[start - 1].isdigit() or display_text[start - 1] == "."):
                start -= 1
            if start == end:
                return
            if start and display_text[start - 1] == "-" and (
                start == 1 or display_text[start - 2] in "(+−-×÷:"
            ):
                self._update_display(display_text[: start - 1] + display_text[start:])
            else:
                self._update_display(display_text[:start] + "-" + display_text[start:])
            return

        current_value = self._current_operand_text()
        if not current_value:
            return
        toggled = current_value[1:] if current_value.startswith("-") else f"-{current_value}"
        self.awaiting_second_number = False
        self._update_display(f"{self.expression_prefix}{toggled}")

    def _append_bracket(self, bracket: str) -> None:
        """Append a syntactically valid opening or closing bracket."""
        display_text = self.display.get()
        if self._is_error_value(display_text):
            display_text = ""
        self.expression_mode = True

        if bracket == "(":
            if display_text and (display_text[-1].isdigit() or display_text[-1] in ".)"):
                return
            self._update_display(f"{display_text}(")
            return

        if (
            not display_text
            or display_text.count("(") <= display_text.count(")")
            or display_text[-1] in "(+−-×÷:^"
        ):
            return
        self._update_display(f"{display_text})")

    @staticmethod
    def _trailing_number(value: str) -> str:
        """Return the numeric token at the end of an expression."""
        start = len(value)
        while start and (value[start - 1].isdigit() or value[start - 1] == "."):
            start -= 1
        return value[start:]

    def _calculate_expression(self) -> None:
        """Safely validate and evaluate a complete bracketed expression."""
        expression = self.display.get().strip()
        if not expression:
            self._show_error("Error: Enter an expression")
            return
        if expression.count("(") != expression.count(")"):
            self._show_error("Error: Complete the brackets")
            return
        if expression[-1] in "+-×÷:^":
            self._show_error("Error: Incomplete expression")
            return

        normalized = (
            expression.replace("×", "*")
            .replace("÷", "/")
            .replace(":", "/")
            .replace("^", "**")
            .replace("²", "**2")
        )
        try:
            parsed = ast.parse(normalized, mode="eval")
            result = self._evaluate_node(parsed.body)
            if not math.isfinite(result):
                raise OverflowError
        except ZeroDivisionError:
            self._show_error("Error: Cannot divide by zero")
            return
        except OverflowError:
            self._show_error("Error: Result is too large")
            return
        except ValueError as error:
            message = (
                "Error: Math domain error"
                if "math domain" in str(error).lower()
                else "Error: Invalid expression"
            )
            self._show_error(message)
            return
        except (SyntaxError, TypeError):
            self._show_error("Error: Invalid expression")
            return

        result_text = str(int(result)) if result.is_integer() else str(result)
        self._save_successful_calculation(expression, result_text)
        self._update_display(result_text)
        self.first_number = result_text
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = False

    def _evaluate_node(self, node: ast.AST) -> float:
        """Evaluate only calculator-approved arithmetic syntax."""
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = self._evaluate_node(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)
            operations: tuple[tuple[type[ast.operator], Callable[[float, float], float]], ...] = (
                (ast.Add, lambda a, b: a + b),
                (ast.Sub, lambda a, b: a - b),
                (ast.Mult, lambda a, b: a * b),
                (ast.Div, lambda a, b: a / b),
                (ast.Pow, math.pow),
            )
            for operator_type, operation in operations:
                if isinstance(node.op, operator_type):
                    return float(operation(left, right))
            raise ValueError("Unsupported operator")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            functions: dict[str, Callable[[float], float]] = {
                "sin": math.sin,
                "cos": math.cos,
                "tan": math.tan,
                "log": math.log10,
                "ln": math.log,
                "sqrt": math.sqrt,
            }
            if node.func.id in functions and len(node.args) == 1 and not node.keywords:
                return float(functions[node.func.id](self._evaluate_node(node.args[0])))
        raise ValueError("Unsupported expression")

    def _backspace(self) -> None:
        """Remove one final character from the display, when present."""
        display_text = self.display.get()
        if not display_text:
            return

        updated_text = display_text[:-1]
        if self.expression_mode:
            self._update_display(updated_text)
            return
        if self.expression_prefix and updated_text == self.expression_prefix[:-1]:
            # Deleting the pending operator cancels the incomplete operation.
            self.first_number = None
            self.selected_operator = None
            self.awaiting_second_number = False
            self.expression_prefix = ""
        elif self.expression_prefix:
            # Deleting a second-operand digit may leave only the operator behind.
            self.awaiting_second_number = updated_text == self.expression_prefix

        self._update_display(updated_text)

    def _show_error(self, message: str = "Error") -> None:
        """Display an error while clearing any incomplete calculation state."""
        self.first_number = None
        self.selected_operator = None
        self.awaiting_second_number = False
        self.expression_prefix = ""
        self.expression_mode = False
        self._update_display(message)
        self._set_status("Invalid Expression")
        try:
            show_professional_error(
                self.root,
                "Calculation Error",
                message,
                "Review the expression, correct the highlighted issue, and try again.",
            )
        except (AttributeError, tk.TclError):
            # Headless validation can exercise the same error path without a window.
            pass

    def _save_successful_calculation(self, expression: str, result: str) -> None:
        """Persist one valid result and report completion consistently."""
        if getattr(self, "history_enabled", True):
            self.history_store.add(self.history, expression, result)
            for refresh in tuple(getattr(self, "_history_refreshers", ())):
                refresh()
        self._set_status("Calculation Completed")

    def _set_status(self, message: str) -> None:
        """Update the calculator's non-intrusive status line."""
        if hasattr(self, "status_var"):
            self.status_var.set(message)

    @staticmethod
    def _is_error_value(value: str) -> bool:
        """Return whether a display value represents a calculator error message."""
        return value == "Error" or value.startswith("Error:")

    def _current_operand_text(self) -> str:
        """Return the visible operand after the display's expression prefix."""
        display_text = self.display.get()
        if self.expression_prefix and display_text.startswith(self.expression_prefix):
            return display_text[len(self.expression_prefix) :]
        return display_text
