"""Automated tests for BMI core logic, SQLite storage, CLI, and Tkinter GUI."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from bmi_cli import run_cli
from bmi_core import calculate_bmi, classify_bmi, evaluate_bmi, parse_positive_float
from database import BmiDatabase, DatabaseError


class TestBmiCore(unittest.TestCase):
    def test_calculate_bmi_rounds_to_two_decimals(self) -> None:
        self.assertEqual(calculate_bmi(70, 1.75), 22.86)
        self.assertEqual(calculate_bmi(50, 1.70), 17.30)

    def test_classify_bmi_boundaries(self) -> None:
        self.assertEqual(classify_bmi(18.49).name, "Underweight")
        self.assertEqual(classify_bmi(18.5).name, "Normal")
        self.assertEqual(classify_bmi(24.9).name, "Normal")
        self.assertEqual(classify_bmi(24.99).name, "Normal")
        self.assertEqual(classify_bmi(25.0).name, "Overweight")
        self.assertEqual(classify_bmi(29.9).name, "Overweight")
        self.assertEqual(classify_bmi(29.99).name, "Overweight")
        self.assertEqual(classify_bmi(30.0).name, "Obese")
        self.assertEqual(classify_bmi(38.4).name, "Obese")

    def test_input_validation_rejects_invalid_values(self) -> None:
        for bad in ("", "   ", "abc", "70kg", "nan", "inf", "-inf", True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_positive_float(bad, "Weight (kg)")

        for non_positive in ("-5", -0.1, "0", 0):
            with self.subTest(non_positive=non_positive):
                with self.assertRaises(ValueError):
                    parse_positive_float(non_positive, "Height (m)")

    def test_evaluate_bmi_returns_bmi_and_category(self) -> None:
        bmi, category = evaluate_bmi("95", "1.70")
        self.assertEqual(bmi, 32.87)
        self.assertEqual(category.name, "Obese")
        self.assertEqual(category.color_hex, "#B91C1C")


class TestBmiDatabase(unittest.TestCase):
    def test_multi_user_crud_and_chronological_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test_bmi.db"
            db = BmiDatabase(db_path)

            db.add_record("Alice", 60.0, 1.65, 22.04, "Normal", "2026-01-01T09:00:00")
            db.add_record("alice", 59.0, 1.65, 21.67, "Normal", "2026-01-15T09:00:00")
            db.add_record("Bob", 95.0, 1.75, 31.02, "Obese", "2026-01-10T09:00:00")

            self.assertEqual(db.list_users(), ["Alice", "Bob"])

            alice_records = db.get_records("ALICE")
            self.assertEqual(len(alice_records), 2)
            self.assertEqual([r.bmi for r in alice_records], [22.04, 21.67])

            self.assertTrue(db.delete_record(alice_records[0].id))
            self.assertEqual(len(db.get_records("Alice")), 1)

            self.assertTrue(db.delete_user("Bob"))
            self.assertEqual(db.list_users(), ["Alice"])
            self.assertEqual(db.get_records("Bob"), [])

    def test_database_init_error_on_invalid_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not_a_dir"
            blocker.write_text("file", encoding="utf-8")
            with self.assertRaises(DatabaseError):
                BmiDatabase(blocker / "bmi.db")

    def test_database_read_write_errors_wrapped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "broken.db"
            db = BmiDatabase(db_path)

            # Drop tables to simulate schema corruption / read-write failure
            conn = sqlite3.connect(str(db_path))
            try:
                conn.execute("DROP TABLE bmi_records;")
                conn.execute("DROP TABLE users;")
                conn.commit()
            finally:
                conn.close()

            with self.assertRaises(DatabaseError):
                db.list_users()
            with self.assertRaises(DatabaseError):
                db.add_record("Alice", 60.0, 1.65, 22.04, "Normal")
            with self.assertRaises(DatabaseError):
                db.get_records("Alice")
            with self.assertRaises(DatabaseError):
                db.delete_record(1)
            with self.assertRaises(DatabaseError):
                db.delete_user("Alice")


class TestBmiCli(unittest.TestCase):
    def test_cli_validates_and_prints_bmi(self) -> None:
        inputs = iter(["abc", "-10", "70", "0", "1.75"])
        outputs: list[str] = []
        exit_code = run_cli(
            input_fn=lambda _prompt: next(inputs),
            output_fn=outputs.append,
        )
        self.assertEqual(exit_code, 0)
        joined = "\n".join(outputs)
        self.assertIn("Error:", joined)
        self.assertIn("22.86", joined)
        self.assertIn("Normal", joined)


class TestBmiGui(unittest.TestCase):
    def test_gui_calculate_persist_and_plot(self) -> None:
        import tkinter as tk
        from bmi_gui import BmiTrackerApp

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

        root.withdraw()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                db_path = Path(tmp) / "gui_test.db"
                app = BmiTrackerApp(root, db_path=db_path)

                app.user_var.set("Alice")
                app.weight_var.set("68")
                app.height_var.set("1.75")
                app.on_calculate()

                self.assertEqual(app.bmi_display_var.get(), "BMI: 22.20")
                self.assertIn("Normal", app.category_display_var.get())
                self.assertEqual(app.bmi_label.cget("fg"), "#15803D")
                self.assertEqual(len(app.history_tree.get_children()), 1)
                self.assertGreater(len(app.ax.lines), 0)

                # Second user with Obese BMI -> red feedback
                app.user_var.set("Bob")
                app.weight_var.set("110")
                app.height_var.set("1.75")
                app.on_calculate()

                self.assertEqual(app.bmi_display_var.get(), "BMI: 35.92")
                self.assertIn("Obese", app.category_display_var.get())
                self.assertEqual(app.bmi_label.cget("fg"), "#B91C1C")
                self.assertEqual(app.db.list_users(), ["Alice", "Bob"])

                # Simulate DB write failure and confirm messagebox.showerror is called gracefully
                with patch.object(
                    app.db, "add_record", side_effect=DatabaseError("disk full")
                ), patch("bmi_gui.messagebox.showerror") as mock_err:
                    app.weight_var.set("70")
                    app.height_var.set("1.75")
                    app.on_calculate()
                    mock_err.assert_called_once()
                    self.assertEqual(app.bmi_display_var.get(), "BMI: 22.86")
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
