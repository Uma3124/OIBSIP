"""Beginner Tier: Command-line BMI calculator with input validation."""

from __future__ import annotations

from typing import Callable

from bmi_core import evaluate_bmi, parse_positive_float


def prompt_positive_value(
    prompt_text: str,
    field_name: str,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> float:
    """Repeatedly prompt the user until a valid positive float is entered."""
    while True:
        raw = input_fn(prompt_text)
        try:
            return parse_positive_float(raw, field_name)
        except ValueError as exc:
            output_fn(f"Error: {exc}")


def run_cli(
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> int:
    """Run the interactive command-line BMI calculator."""
    output_fn("=== BMI Calculator (Command Line) ===")
    try:
        weight_kg = prompt_positive_value(
            "Enter weight in kg: ", "Weight (kg)", input_fn=input_fn, output_fn=output_fn
        )
        height_m = prompt_positive_value(
            "Enter height in m: ", "Height (m)", input_fn=input_fn, output_fn=output_fn
        )
    except (EOFError, KeyboardInterrupt):
        output_fn("\nCancelled.")
        return 1

    bmi, category = evaluate_bmi(weight_kg, height_m)
    output_fn(f"\nYour BMI is: {bmi:.2f}")
    output_fn(f"Category: {category.name} ({category.description})")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
