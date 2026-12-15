"""Advanced Tier: Cryptographically Secure Password Generator GUI.

Built with ``tkinter`` and backed by ``password_core`` (using ``secrets``)
and ``pyperclip`` for clipboard integration.
"""

from __future__ import annotations

from collections import deque
import tkinter as tk
from tkinter import ttk

import pyperclip

from password_core import (
    MAX_PASSWORD_LENGTH,
    MIN_CHARACTER_TYPES,
    MIN_PASSWORD_LENGTH,
    PasswordOptions,
    StrengthResult,
    evaluate_password_strength,
    generate_secure_password,
)

MAX_HISTORY_ITEMS = 5


class PasswordGeneratorApp:
    """Tkinter GUI application for cryptographically secure password generation."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Secure Password Generator (Advanced)")
        self.root.minsize(520, 560)
        self.root.resizable(True, False)

        self.history: deque[str] = deque(maxlen=MAX_HISTORY_ITEMS)

        # Control variables
        self.length_var = tk.StringVar(value="16")
        self.slider_var = tk.DoubleVar(value=16.0)
        self.upper_var = tk.BooleanVar(value=True)
        self.lower_var = tk.BooleanVar(value=True)
        self.digits_var = tk.BooleanVar(value=True)
        self.symbols_var = tk.BooleanVar(value=True)
        self.exclude_ambiguous_var = tk.BooleanVar(value=False)

        self.password_var = tk.StringVar(value="")
        self.strength_text_var = tk.StringVar(value="Strength: --")
        self.status_var = tk.StringVar(
            value="Configure options and click Generate Password."
        )
        self.status_is_error = False

        self._configure_styles()
        self._build_ui()
        self.generate_and_display(auto_copy=False)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground="#475569")
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"))

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            container, text="Secure Password Generator", style="Title.TLabel"
        ).pack(anchor=tk.W)
        ttk.Label(
            container,
            text="Cryptographically secure generation powered by Python's secrets module",
            style="Subtitle.TLabel",
        ).pack(anchor=tk.W, pady=(2, 12))

        self._build_length_section(container)
        self._build_options_section(container)
        self._build_output_section(container)

        self.status_label = ttk.Label(
            container,
            textvariable=self.status_var,
            foreground="#0f766e",
            font=("Segoe UI", 9, "bold"),
        )
        self.status_label.pack(anchor=tk.W, pady=(0, 8))

        self._build_strength_section(container)
        self._build_history_section(container)

        self.root.bind("<Return>", lambda _event: self.generate_and_display())

    def _build_length_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent,
            text=f"Password Length (min {MIN_PASSWORD_LENGTH}, max {MAX_PASSWORD_LENGTH})",
            padding=10,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X, pady=(0, 10))

        slider = ttk.Scale(
            frame,
            from_=MIN_PASSWORD_LENGTH,
            to=MAX_PASSWORD_LENGTH,
            orient=tk.HORIZONTAL,
            variable=self.slider_var,
            command=self._on_slider_change,
        )
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12))

        spinbox = ttk.Spinbox(
            frame,
            from_=MIN_PASSWORD_LENGTH,
            to=MAX_PASSWORD_LENGTH,
            width=6,
            textvariable=self.length_var,
            command=self._on_spinbox_change,
        )
        spinbox.pack(side=tk.RIGHT)
        spinbox.bind("<KeyRelease>", lambda _e: self._on_spinbox_change())
        spinbox.bind("<FocusOut>", lambda _e: self._on_spinbox_change())

    def _build_options_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent,
            text=f"Character Types (select at least {MIN_CHARACTER_TYPES})",
            padding=10,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X, pady=(0, 10))

        grid = ttk.Frame(frame)
        grid.pack(fill=tk.X)

        checks = [
            ("Uppercase Letters (A-Z)", self.upper_var, 0, 0),
            ("Lowercase Letters (a-z)", self.lower_var, 0, 1),
            ("Numbers (0-9)", self.digits_var, 1, 0),
            ("Symbols (!@#$...)", self.symbols_var, 1, 1),
        ]
        for label, var, row, col in checks:
            ttk.Checkbutton(grid, text=label, variable=var).grid(
                row=row, column=col, sticky=tk.W, padx=(0, 20), pady=2
            )

        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)

        ttk.Checkbutton(
            frame,
            text="Exclude ambiguous characters (0, O, I, l, 1)",
            variable=self.exclude_ambiguous_var,
        ).pack(anchor=tk.W)

    def _build_output_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="Generated Password", padding=10, style="Section.TLabelframe"
        )
        frame.pack(fill=tk.X, pady=(0, 10))

        entry = ttk.Entry(
            frame,
            textvariable=self.password_var,
            font=("Consolas", 13, "bold"),
            state="readonly",
        )
        entry.pack(fill=tk.X, pady=(0, 8))

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X)

        ttk.Button(
            btn_row,
            text="Generate Password",
            style="Primary.TButton",
            command=lambda: self.generate_and_display(auto_copy=True),
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            btn_row,
            text="Copy to Clipboard",
            command=self.copy_current_password,
        ).pack(side=tk.LEFT)

    def _build_strength_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=(0, 10))

        self.strength_label = ttk.Label(
            frame,
            textvariable=self.strength_text_var,
            font=("Segoe UI", 10, "bold"),
        )
        self.strength_label.pack(anchor=tk.W, pady=(0, 4))

        self.strength_canvas = tk.Canvas(
            frame, height=12, bg="#e2e8f0", highlightthickness=0
        )
        self.strength_canvas.pack(fill=tk.X)
        self.strength_canvas.bind(
            "<Configure>", lambda _e: self._redraw_strength_bar()
        )
        self._last_strength: StrengthResult | None = None

    def _build_history_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent,
            text=f"Session History (last {MAX_HISTORY_ITEMS}, never saved to disk)",
            padding=10,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.BOTH, expand=True)

        list_frame = ttk.Frame(frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.history_listbox = tk.Listbox(
            list_frame,
            height=MAX_HISTORY_ITEMS,
            font=("Consolas", 10),
            activestyle="dotbox",
        )
        self.history_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.history_listbox.bind(
            "<Double-Button-1>", lambda _e: self.copy_selected_history()
        )

        hist_btns = ttk.Frame(frame)
        hist_btns.pack(fill=tk.X, pady=(8, 0))

        ttk.Button(
            hist_btns,
            text="Copy Selected",
            command=self.copy_selected_history,
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            hist_btns,
            text="Clear History",
            command=self.clear_history,
        ).pack(side=tk.LEFT)

    def _on_slider_change(self, raw_value: str) -> None:
        rounded = int(round(float(raw_value)))
        self.length_var.set(str(rounded))

    def _on_spinbox_change(self) -> None:
        try:
            value = int(self.length_var.get().strip())
        except ValueError:
            return
        clamped = max(MIN_PASSWORD_LENGTH, min(MAX_PASSWORD_LENGTH, value))
        self.slider_var.set(float(clamped))

    def _read_options(self) -> PasswordOptions:
        raw_length = self.length_var.get().strip()
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValueError("Password length must be a whole number.") from exc

        return PasswordOptions(
            length=length,
            include_uppercase=self.upper_var.get(),
            include_lowercase=self.lower_var.get(),
            include_numbers=self.digits_var.get(),
            include_symbols=self.symbols_var.get(),
            exclude_ambiguous=self.exclude_ambiguous_var.get(),
        )

    def _set_status(self, message: str, *, is_error: bool = False) -> None:
        self.status_is_error = is_error
        self.status_var.set(message)
        color = "#dc2626" if is_error else "#0f766e"
        self.status_label.configure(foreground=color)

    def _copy_text(self, text: str) -> bool:
        try:
            pyperclip.copy(text)
            return True
        except pyperclip.PyperclipException:
            # Fallback to Tk clipboard if OS clipboard helper is missing.
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
                self.root.update_idletasks()
                return True
            except tk.TclError:
                return False

    def _update_strength_display(self, password: str) -> None:
        strength = evaluate_password_strength(password)
        self._last_strength = strength
        self.strength_text_var.set(
            f"Strength: {strength.label} ({strength.diversity_count}/4 character types, {len(password)} chars)"
        )
        self.strength_label.configure(foreground=strength.color)
        self._redraw_strength_bar()

    def _redraw_strength_bar(self) -> None:
        self.strength_canvas.delete("all")
        if self._last_strength is None:
            return
        width = max(1, self.strength_canvas.winfo_width())
        height = max(1, self.strength_canvas.winfo_height())
        fill_width = int(width * (self._last_strength.score / 100.0))
        if fill_width > 0:
            self.strength_canvas.create_rectangle(
                0, 0, fill_width, height, fill=self._last_strength.color, width=0
            )

    def _refresh_history_listbox(self) -> None:
        self.history_listbox.delete(0, tk.END)
        for item in self.history:
            self.history_listbox.insert(tk.END, item)

    def _clear_strength_display(self) -> None:
        self._last_strength = None
        self.strength_text_var.set("Strength: --")
        self.strength_label.configure(foreground="#475569")
        self._redraw_strength_bar()

    def generate_and_display(self, *, auto_copy: bool = True) -> None:
        """Validate options, generate password, update UI/history, and copy."""
        try:
            options = self._read_options()
            password = generate_secure_password(options)
        except ValueError as err:
            self.password_var.set("")
            self._clear_strength_display()
            self._set_status(str(err), is_error=True)
            return

        self.password_var.set(password)
        self.history.appendleft(password)
        self._refresh_history_listbox()
        self._update_strength_display(password)

        if auto_copy:
            copied = self._copy_text(password)
            if copied:
                self._set_status("Password generated and copied to clipboard.")
            else:
                self._set_status(
                    "Password generated, but clipboard copy failed.",
                    is_error=True,
                )
        else:
            self._set_status("Password generated.")

    def copy_current_password(self) -> None:
        """Copy the currently displayed password to the clipboard."""
        password = self.password_var.get()
        if not password:
            self._set_status("No password to copy yet.", is_error=True)
            return
        if self._copy_text(password):
            self._set_status("Password copied to clipboard.")
        else:
            self._set_status("Unable to access system clipboard.", is_error=True)

    def copy_selected_history(self) -> None:
        """Copy the selected password from session history."""
        selection = self.history_listbox.curselection()
        if not selection:
            self._set_status("Select a password from history first.", is_error=True)
            return
        password = self.history_listbox.get(selection[0])
        if self._copy_text(password):
            self._set_status("Selected history password copied to clipboard.")
        else:
            self._set_status("Unable to access system clipboard.", is_error=True)

    def clear_history(self) -> None:
        """Clear in-memory session password history."""
        self.history.clear()
        self._refresh_history_listbox()
        self._set_status("Session history cleared.")


def main() -> None:
    """Launch the Secure Password Generator GUI."""
    root = tk.Tk()
    PasswordGeneratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
