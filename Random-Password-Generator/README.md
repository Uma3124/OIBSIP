# Random Password Generator

A Python password generator suite implementing both the **Beginner CLI** and **Advanced GUI** tiers.

## Files

- `password_generator_cli.py` — Beginner Tier CLI using `random` and `string`
- `password_core.py` — Cryptographically secure generation (`secrets`) and strength evaluation
- `password_generator_gui.py` — Advanced Tier `tkinter` GUI with `pyperclip` clipboard integration
- `test_password_generator.py` — Automated `unittest` suite

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### Beginner Tier (CLI)

```bash
python password_generator_cli.py
```

### Advanced Tier (GUI)

```bash
python password_generator_gui.py
```

## Run Tests

```bash
python -m unittest -v
```
