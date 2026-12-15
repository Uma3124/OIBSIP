# BMI Calculator & Health Trend Tracker

A Python BMI calculator and multi-user trend tracker implementing both the Beginner (CLI) and Advanced (Tkinter GUI + SQLite + Matplotlib) tiers.

## Project Structure

- `bmi_core.py` — Shared BMI calculation (`weight / height²`), input validation, and WHO category classification (`Underweight`, `Normal`, `Overweight`, `Obese`) with color metadata.
- `database.py` — SQLite persistence (`bmi_history.db`) for multi-user profiles and historical BMI records with `DatabaseError` handling.
- `bmi_cli.py` — Beginner Tier command-line calculator with input validation and retry prompts.
- `bmi_gui.py` — Advanced Tier Tkinter desktop application with color-coded results, multi-user profile management, history table, and an embedded Matplotlib BMI trend line chart.
- `test_bmi.py` — Unit and integration tests covering calculation, classification, validation, SQLite CRUD/error handling, CLI flow, and GUI behavior.

## Requirements

- Python 3.10+ (standard library includes `tkinter` and `sqlite3`)
- `matplotlib` (for the GUI trend chart)

Install `matplotlib` if needed:

```bash
pip install matplotlib
```

## Running the Applications

### Advanced Tier (GUI Application)

```bash
python bmi_gui.py
```

### Beginner Tier (Command-Line Tool)

```bash
python bmi_cli.py
```

## Running Tests

```bash
python -m unittest discover -v
```
