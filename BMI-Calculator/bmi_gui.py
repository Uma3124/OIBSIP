"""Advanced Tier: Tkinter GUI BMI Tracker with SQLite persistence and Matplotlib trend chart."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from bmi_core import BmiCategory, evaluate_bmi
from database import BmiDatabase, BmiRecord, DEFAULT_DB_PATH, DatabaseError, normalize_user_name


class BmiTrackerApp:
    """Full-featured Tkinter GUI for multi-user BMI calculation and trend visualization."""

    def __init__(self, root: tk.Tk, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.root = root
        self.root.title("BMI Calculator & Health Trend Tracker")
        self.root.geometry("980x660")
        self.root.minsize(820, 560)

        self.db: Optional[BmiDatabase] = None
        self._db_init_error: Optional[str] = None
        try:
            self.db = BmiDatabase(db_path=db_path)
        except DatabaseError as exc:
            self._db_init_error = str(exc)

        self.user_var = tk.StringVar(value="Default")
        self.weight_var = tk.StringVar()
        self.height_var = tk.StringVar()
        self.save_history_var = tk.BooleanVar(value=True)
        self.bmi_display_var = tk.StringVar(value="BMI: --")
        self.category_display_var = tk.StringVar(value="Enter weight and height to calculate")
        self.status_var = tk.StringVar(value="Ready")

        self._configure_styles()
        self._build_layout()

        if self._db_init_error:
            self._handle_db_error("Database Initialization Error", self._db_init_error)
        else:
            self._refresh_users(select_first_if_empty=True)
            self._load_user_history()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        available = style.theme_names()
        if "clam" in available:
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(
            header, text="BMI Calculator & Trend Tracker", style="Title.TLabel"
        ).pack(side=tk.LEFT)
        ttk.Label(
            header,
            text="Underweight < 18.5  |  Normal 18.5-24.9  |  Overweight 25-29.9  |  Obese >= 30",
            foreground="#4B5563",
        ).pack(side=tk.RIGHT, pady=4)

        body = ttk.Frame(outer)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left_panel = ttk.Frame(body, width=330)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_panel.grid_propagate(False)

        right_panel = ttk.Frame(body)
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.rowconfigure(0, weight=3)
        right_panel.rowconfigure(1, weight=2)
        right_panel.columnconfigure(0, weight=1)

        self._build_user_section(left_panel)
        self._build_calculator_section(left_panel)
        self._build_result_card(left_panel)
        self._build_chart_section(right_panel)
        self._build_history_section(right_panel)

        status_bar = ttk.Label(
            outer,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(6, 3),
        )
        status_bar.pack(fill=tk.X, pady=(10, 0))

    def _build_user_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="User Profile", style="Section.TLabelframe", padding=10
        )
        frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(frame, text="Select or type user name:").pack(anchor=tk.W)
        row = ttk.Frame(frame)
        row.pack(fill=tk.X, pady=(4, 6))

        self.user_combo = ttk.Combobox(row, textvariable=self.user_var)
        self.user_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.user_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_user_history())
        self.user_combo.bind("<Return>", lambda _e: self._on_switch_or_create_user())

        ttk.Button(
            row, text="Load", width=7, command=self._on_switch_or_create_user
        ).pack(side=tk.LEFT, padx=(6, 0))

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X)
        ttk.Button(
            btn_row, text="Add / Switch User", command=self._on_switch_or_create_user
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        ttk.Button(
            btn_row, text="Delete User", command=self._on_delete_user
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

    def _build_calculator_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="BMI Input", style="Section.TLabelframe", padding=10
        )
        frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(frame, text="Weight (kg):").pack(anchor=tk.W)
        self.weight_entry = ttk.Entry(frame, textvariable=self.weight_var)
        self.weight_entry.pack(fill=tk.X, pady=(2, 8))
        self.weight_entry.bind("<Return>", lambda _e: self.on_calculate())

        ttk.Label(frame, text="Height (m):").pack(anchor=tk.W)
        self.height_entry = ttk.Entry(frame, textvariable=self.height_var)
        self.height_entry.pack(fill=tk.X, pady=(2, 8))
        self.height_entry.bind("<Return>", lambda _e: self.on_calculate())

        ttk.Checkbutton(
            frame,
            text="Save measurement to user history",
            variable=self.save_history_var,
        ).pack(anchor=tk.W, pady=(0, 8))

        self.calc_button = ttk.Button(
            frame,
            text="Calculate",
            style="Primary.TButton",
            command=self.on_calculate,
        )
        self.calc_button.pack(fill=tk.X)

    def _build_result_card(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="Result", style="Section.TLabelframe", padding=10
        )
        frame.pack(fill=tk.BOTH, expand=True)

        self.result_box = tk.Frame(
            frame,
            bg="#F3F4F6",
            highlightbackground="#D1D5DB",
            highlightthickness=1,
            padx=12,
            pady=16,
        )
        self.result_box.pack(fill=tk.BOTH, expand=True)

        self.bmi_label = tk.Label(
            self.result_box,
            textvariable=self.bmi_display_var,
            font=("Segoe UI", 22, "bold"),
            bg="#F3F4F6",
            fg="#111827",
        )
        self.bmi_label.pack(pady=(6, 4))

        self.category_label = tk.Label(
            self.result_box,
            textvariable=self.category_display_var,
            font=("Segoe UI", 11, "bold"),
            bg="#F3F4F6",
            fg="#374151",
            wraplength=260,
            justify=tk.CENTER,
        )
        self.category_label.pack(pady=(0, 6))

    def _build_chart_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="BMI Trend Over Time", style="Section.TLabelframe", padding=8
        )
        frame.grid(row=0, column=0, sticky="nsew", pady=(0, 10))

        self.figure = Figure(figsize=(6.0, 3.3), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _build_history_section(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent, text="Recorded History", style="Section.TLabelframe", padding=8
        )
        frame.grid(row=1, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        columns = ("recorded_at", "weight", "height", "bmi", "category")
        self.history_tree = ttk.Treeview(
            frame, columns=columns, show="headings", selectmode="browse"
        )
        self.history_tree.heading("recorded_at", text="Date / Time")
        self.history_tree.heading("weight", text="Weight (kg)")
        self.history_tree.heading("height", text="Height (m)")
        self.history_tree.heading("bmi", text="BMI")
        self.history_tree.heading("category", text="Category")

        self.history_tree.column("recorded_at", width=155, anchor=tk.W)
        self.history_tree.column("weight", width=90, anchor=tk.E)
        self.history_tree.column("height", width=90, anchor=tk.E)
        self.history_tree.column("bmi", width=80, anchor=tk.E)
        self.history_tree.column("category", width=110, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(
            frame, orient=tk.VERTICAL, command=self.history_tree.yview
        )
        self.history_tree.configure(yscrollcommand=scrollbar.set)

        self.history_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        actions = ttk.Frame(frame)
        actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(
            actions, text="Delete Selected Record", command=self._on_delete_record
        ).pack(side=tk.RIGHT)

    def _handle_db_error(self, title: str, message: str) -> None:
        self.status_var.set(f"Database error: {message}")
        messagebox.showerror(title, message, parent=self.root)

    def _apply_result_style(self, bmi: float, category: BmiCategory) -> None:
        self.bmi_display_var.set(f"BMI: {bmi:.2f}")
        self.category_display_var.set(f"{category.name} ({category.description})")
        self.result_box.configure(
            bg=category.bg_hex, highlightbackground=category.color_hex
        )
        self.bmi_label.configure(bg=category.bg_hex, fg=category.color_hex)
        self.category_label.configure(bg=category.bg_hex, fg=category.color_hex)

    def _refresh_users(self, select_first_if_empty: bool = False) -> None:
        if self.db is None:
            return
        try:
            users = self.db.list_users()
        except DatabaseError as exc:
            self._handle_db_error("Database Read Error", str(exc))
            return

        self.user_combo["values"] = users
        current = self.user_var.get().strip()
        if select_first_if_empty and users and current == "Default" and "Default" not in users:
            self.user_var.set(users[0])

    def _on_switch_or_create_user(self) -> None:
        if self.db is None:
            self._handle_db_error(
                "Database Unavailable",
                "Cannot switch or create users because the database failed to initialize.",
            )
            return
        try:
            name = normalize_user_name(self.user_var.get())
        except ValueError as exc:
            messagebox.showwarning("Invalid User Name", str(exc), parent=self.root)
            return

        try:
            self.db.ensure_user(name)
        except DatabaseError as exc:
            self._handle_db_error("Database Write Error", str(exc))
            return

        self.user_var.set(name)
        self._refresh_users()
        self._load_user_history()
        self.status_var.set(f"Active user: {name}")

    def _on_delete_user(self) -> None:
        if self.db is None:
            self._handle_db_error(
                "Database Unavailable",
                "Cannot delete users because the database failed to initialize.",
            )
            return
        try:
            name = normalize_user_name(self.user_var.get())
        except ValueError as exc:
            messagebox.showwarning("Invalid User Name", str(exc), parent=self.root)
            return

        confirmed = messagebox.askyesno(
            "Delete User",
            f"Delete user '{name}' and all of their BMI records?",
            parent=self.root,
        )
        if not confirmed:
            return

        try:
            deleted = self.db.delete_user(name)
        except DatabaseError as exc:
            self._handle_db_error("Database Write Error", str(exc))
            return

        if not deleted:
            messagebox.showinfo(
                "User Not Found",
                f"No saved user named '{name}' was found.",
                parent=self.root,
            )
            return

        self._refresh_users()
        users = list(self.user_combo["values"])
        self.user_var.set(users[0] if users else "Default")
        self._load_user_history()
        self.status_var.set(f"Deleted user '{name}'.")

    def _on_delete_record(self) -> None:
        if self.db is None:
            self._handle_db_error(
                "Database Unavailable",
                "Cannot delete records because the database failed to initialize.",
            )
            return
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showinfo(
                "No Selection",
                "Please select a record from the table to delete.",
                parent=self.root,
            )
            return

        record_id = int(selected[0])
        try:
            self.db.delete_record(record_id)
        except DatabaseError as exc:
            self._handle_db_error("Database Write Error", str(exc))
            return

        self._load_user_history()
        self.status_var.set("Deleted selected BMI record.")

    def on_calculate(self) -> None:
        """Validate weight and height, display color-coded BMI, and optionally persist record."""
        try:
            bmi, category = evaluate_bmi(self.weight_var.get(), self.height_var.get())
        except ValueError as exc:
            messagebox.showwarning("Invalid Input", str(exc), parent=self.root)
            self.status_var.set(f"Input error: {exc}")
            return

        self._apply_result_style(bmi, category)

        if not self.save_history_var.get():
            self.status_var.set(f"Calculated BMI: {bmi:.2f} ({category.name}) - not saved.")
            return

        if self.db is None:
            self._handle_db_error(
                "Database Write Error",
                "BMI was calculated, but the database is unavailable so the record could not be saved.",
            )
            return

        try:
            user_name = normalize_user_name(self.user_var.get())
        except ValueError as exc:
            messagebox.showwarning("Invalid User Name", str(exc), parent=self.root)
            return

        weight_kg = float(self.weight_var.get().strip())
        height_m = float(self.height_var.get().strip())

        try:
            self.db.add_record(
                user_name=user_name,
                weight_kg=weight_kg,
                height_m=height_m,
                bmi=bmi,
                category=category.name,
            )
        except DatabaseError as exc:
            self._handle_db_error("Database Write Error", str(exc))
            return

        self.user_var.set(user_name)
        self._refresh_users()
        self._load_user_history()
        self.status_var.set(f"Saved BMI {bmi:.2f} ({category.name}) for {user_name}.")

    def _load_user_history(self) -> None:
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        raw_name = self.user_var.get().strip()
        if self.db is None or not raw_name:
            self._update_chart([], raw_name or "No User")
            return

        try:
            records = self.db.get_records(raw_name)
        except ValueError:
            self._update_chart([], raw_name)
            return
        except DatabaseError as exc:
            self._handle_db_error("Database Read Error", str(exc))
            self._update_chart([], raw_name)
            return

        for rec in reversed(records):
            self.history_tree.insert(
                "",
                tk.END,
                iid=str(rec.id),
                values=(
                    rec.recorded_at.replace("T", " "),
                    f"{rec.weight_kg:.1f}",
                    f"{rec.height_m:.2f}",
                    f"{rec.bmi:.2f}",
                    rec.category,
                ),
            )

        self._update_chart(records, raw_name)

    def _update_chart(self, records: List[BmiRecord], user_name: str) -> None:
        self.ax.clear()

        if not records:
            self.ax.set_title(f"BMI Trend - {user_name}")
            self.ax.text(
                0.5,
                0.5,
                "No BMI records yet.\nEnter weight and height, then click Calculate.",
                ha="center",
                va="center",
                transform=self.ax.transAxes,
                color="#6B7280",
                fontsize=10,
            )
            self.ax.set_xticks([])
            self.ax.set_yticks([])
            self.figure.tight_layout()
            self.canvas.draw_idle()
            return

        labels: List[str] = []
        bmis: List[float] = []
        for rec in records:
            try:
                dt = datetime.fromisoformat(rec.recorded_at)
                labels.append(dt.strftime("%m-%d\n%H:%M"))
            except ValueError:
                labels.append(rec.recorded_at)
            bmis.append(rec.bmi)

        x_positions = list(range(len(bmis)))
        y_min = min(15.0, min(bmis) - 2.0)
        y_max = max(34.0, max(bmis) + 2.0)

        # Health zone reference bands
        self.ax.axhspan(0, 18.5, color="#DBEAFE", alpha=0.45, label="Underweight (<18.5)")
        self.ax.axhspan(18.5, 25.0, color="#DCFCE7", alpha=0.45, label="Normal (18.5-24.9)")
        self.ax.axhspan(25.0, 30.0, color="#FEF3C7", alpha=0.45, label="Overweight (25-29.9)")
        self.ax.axhspan(30.0, max(50.0, y_max + 5.0), color="#FEE2E2", alpha=0.45, label="Obese (>=30)")

        self.ax.axhline(18.5, color="#1D4ED8", linestyle="--", linewidth=0.8, alpha=0.7)
        self.ax.axhline(25.0, color="#15803D", linestyle="--", linewidth=0.8, alpha=0.7)
        self.ax.axhline(30.0, color="#B91C1C", linestyle="--", linewidth=0.8, alpha=0.7)

        self.ax.plot(
            x_positions,
            bmis,
            marker="o",
            linewidth=2.2,
            markersize=6,
            color="#1F2937",
            zorder=4,
        )

        for x_val, y_val in zip(x_positions, bmis):
            self.ax.annotate(
                f"{y_val:.1f}",
                (x_val, y_val),
                textcoords="offset points",
                xytext=(0, 7),
                ha="center",
                fontsize=8,
                color="#111827",
            )

        self.ax.set_title(f"BMI Trend Over Time - {user_name}", fontsize=11, fontweight="bold")
        self.ax.set_ylabel("BMI (kg/m²)")
        self.ax.set_ylim(y_min, y_max)
        self.ax.set_xticks(x_positions)
        self.ax.set_xticklabels(labels, fontsize=8)
        self.ax.grid(axis="x", linestyle=":", alpha=0.5)
        self.ax.legend(loc="upper left", fontsize=7, ncol=2, framealpha=0.85)

        self.figure.tight_layout()
        self.canvas.draw_idle()


def main() -> None:
    """Launch the BMI Tracker GUI application."""
    root = tk.Tk()
    BmiTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
