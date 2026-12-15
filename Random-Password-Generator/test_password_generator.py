"""Automated tests for Beginner CLI, Advanced Core, and GUI modules."""

from __future__ import annotations

import ast
from pathlib import Path
import string
import tkinter as tk
import unittest
from unittest.mock import patch

import password_core
import password_generator_cli
from password_generator_gui import MAX_HISTORY_ITEMS, PasswordGeneratorApp


class TestPasswordCore(unittest.TestCase):
    """Tests for cryptographically secure generation and strength scoring."""

    def test_uses_secrets_and_not_random(self) -> None:
        source = Path(password_core.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module)

        self.assertIn("secrets", imported_modules)
        self.assertNotIn("random", imported_modules)

    def test_rejects_short_length_and_too_few_types(self) -> None:
        with self.assertRaises(ValueError):
            password_core.generate_secure_password(
                password_core.PasswordOptions(length=7)
            )

        with self.assertRaises(ValueError):
            password_core.generate_secure_password(
                password_core.PasswordOptions(
                    length=12,
                    include_uppercase=True,
                    include_lowercase=False,
                    include_numbers=False,
                    include_symbols=False,
                )
            )

        with self.assertRaises(ValueError):
            password_core.generate_secure_password(
                password_core.PasswordOptions(
                    length=12,
                    include_uppercase=False,
                    include_lowercase=False,
                    include_numbers=False,
                    include_symbols=False,
                )
            )

    def test_guarantees_each_selected_character_type(self) -> None:
        options = password_core.PasswordOptions(
            length=8,
            include_uppercase=True,
            include_lowercase=True,
            include_numbers=True,
            include_symbols=True,
        )
        for _ in range(30):
            pw = password_core.generate_secure_password(options)
            self.assertEqual(len(pw), 8)
            self.assertTrue(any(c in string.ascii_uppercase for c in pw))
            self.assertTrue(any(c in string.ascii_lowercase for c in pw))
            self.assertTrue(any(c in string.digits for c in pw))
            self.assertTrue(any(c in string.punctuation for c in pw))

    def test_exclude_ambiguous_characters(self) -> None:
        options = password_core.PasswordOptions(
            length=64,
            include_uppercase=True,
            include_lowercase=True,
            include_numbers=True,
            include_symbols=False,
            exclude_ambiguous=True,
        )
        for _ in range(10):
            pw = password_core.generate_secure_password(options)
            self.assertFalse(
                any(ch in password_core.AMBIGUOUS_CHARACTERS for ch in pw)
            )

    def test_strength_evaluation_levels(self) -> None:
        weak = password_core.evaluate_password_strength("abc12345")
        self.assertEqual(weak.label, "Weak")

        too_short = password_core.evaluate_password_strength("Ab1!x")
        self.assertEqual(too_short.label, "Weak")

        medium = password_core.evaluate_password_strength("Abcdef1234")
        self.assertEqual(medium.label, "Medium")

        strong = password_core.evaluate_password_strength("Abcdef1234!@#XYZ")
        self.assertEqual(strong.label, "Strong")


class TestBeginnerCLI(unittest.TestCase):
    """Tests for the Beginner Tier CLI password generator."""

    def test_cli_validation_and_multi_generation_session(self) -> None:
        # Session:
        # 1) Invalid length "abc", too short "5", valid "10"
        # 2) Only 1 type selected (y, n, n, n) -> rejected -> then 2 types (y, y, n, n)
        # 3) Generate another? "maybe" -> rejected -> "y"
        # 4) Second password length "12", all 4 types (y, y, y, y), then "n"
        inputs = [
            "abc",
            "5",
            "10",
            "y",
            "n",
            "n",
            "n",
            "y",
            "y",
            "n",
            "n",
            "maybe",
            "y",
            "12",
            "y",
            "y",
            "y",
            "y",
            "n",
        ]
        printed_lines: list[str] = []

        with (
            patch("builtins.input", side_effect=inputs),
            patch(
                "builtins.print",
                side_effect=lambda *args, **kwargs: printed_lines.append(
                    " ".join(str(a) for a in args)
                ),
            ),
        ):
            password_generator_cli.main()

        generated_lines = [
            line for line in printed_lines if "Generated Password:" in line
        ]
        self.assertEqual(len(generated_lines), 2)

        pw1 = generated_lines[0].split("Generated Password:", 1)[1].strip()
        pw2 = generated_lines[1].split("Generated Password:", 1)[1].strip()

        self.assertEqual(len(pw1), 10)
        self.assertTrue(any(c in string.ascii_uppercase for c in pw1))
        self.assertTrue(any(c in string.ascii_lowercase for c in pw1))

        self.assertEqual(len(pw2), 12)
        self.assertTrue(any(c in string.ascii_uppercase for c in pw2))
        self.assertTrue(any(c in string.ascii_lowercase for c in pw2))
        self.assertTrue(any(c in string.digits for c in pw2))
        self.assertTrue(any(c in string.punctuation for c in pw2))


class TestAdvancedGUI(unittest.TestCase):
    """Tests for the Advanced Tier tkinter GUI application."""

    def setUp(self) -> None:
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tkinter display unavailable: {exc}")
        self.app = PasswordGeneratorApp(self.root)

    def tearDown(self) -> None:
        if hasattr(self, "root"):
            self.root.destroy()

    def test_auto_copy_and_history_limit(self) -> None:
        with patch("password_generator_gui.pyperclip.copy") as mock_copy:
            for _ in range(7):
                self.app.generate_and_display(auto_copy=True)

        self.assertEqual(mock_copy.call_count, 7)
        self.assertEqual(len(self.app.history), MAX_HISTORY_ITEMS)
        self.assertEqual(self.app.history_listbox.size(), MAX_HISTORY_ITEMS)
        self.assertEqual(mock_copy.call_args[0][0], self.app.password_var.get())

    def test_gui_rejects_invalid_length_and_few_types(self) -> None:
        self.app.length_var.set("4")
        self.app.generate_and_display(auto_copy=False)
        self.assertTrue(self.app.status_is_error)
        self.assertEqual(self.app.password_var.get(), "")
        self.assertIn("at least 8", self.app.status_var.get())

        self.app.length_var.set("12")
        self.app.upper_var.set(True)
        self.app.lower_var.set(False)
        self.app.digits_var.set(False)
        self.app.symbols_var.set(False)
        self.app.generate_and_display(auto_copy=False)
        self.assertTrue(self.app.status_is_error)
        self.assertEqual(self.app.password_var.get(), "")
        self.assertIn("at least 2", self.app.status_var.get())

    def test_copy_button_and_clear_history(self) -> None:
        with patch("password_generator_gui.pyperclip.copy") as mock_copy:
            self.app.copy_current_password()
            mock_copy.assert_called_once_with(self.app.password_var.get())

        self.app.clear_history()
        self.assertEqual(len(self.app.history), 0)
        self.assertEqual(self.app.history_listbox.size(), 0)


if __name__ == "__main__":
    unittest.main()
