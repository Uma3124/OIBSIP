"""Core BMI calculation, validation, and classification logic."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Tuple


@dataclass(frozen=True)
class BmiCategory:
    """Represents a BMI health category and its UI styling metadata."""

    name: str
    description: str
    color_hex: str
    bg_hex: str


CATEGORIES: Tuple[Tuple[float, BmiCategory], ...] = (
    (
        18.5,
        BmiCategory(
            name="Underweight",
            description="BMI < 18.5",
            color_hex="#1D4ED8",
            bg_hex="#DBEAFE",
        ),
    ),
    (
        25.0,
        BmiCategory(
            name="Normal",
            description="BMI 18.5 - 24.9",
            color_hex="#15803D",
            bg_hex="#DCFCE7",
        ),
    ),
    (
        30.0,
        BmiCategory(
            name="Overweight",
            description="BMI 25.0 - 29.9",
            color_hex="#B45309",
            bg_hex="#FEF3C7",
        ),
    ),
)

OBESE_CATEGORY = BmiCategory(
    name="Obese",
    description="BMI >= 30.0",
    color_hex="#B91C1C",
    bg_hex="#FEE2E2",
)


def parse_positive_float(raw_value: str | float | int, field_name: str) -> float:
    """Parse and validate a positive finite number from user input."""
    if isinstance(raw_value, bool):
        raise ValueError(f"{field_name} must be a valid number.")

    if isinstance(raw_value, str):
        cleaned = raw_value.strip()
        if not cleaned:
            raise ValueError(f"{field_name} cannot be empty. Please enter a positive number.")
        try:
            value = float(cleaned)
        except ValueError as exc:
            raise ValueError(
                f"Invalid {field_name.lower()} '{raw_value}'. Please enter a numeric value."
            ) from exc
    elif isinstance(raw_value, (int, float)):
        value = float(raw_value)
    else:
        raise ValueError(f"{field_name} must be a numeric value.")

    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number.")
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative. Please enter a positive value.")
    if value == 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return value


def calculate_bmi(weight_kg: float, height_m: float) -> float:
    """Calculate BMI = weight / (height^2), rounded to 2 decimal places."""
    weight = parse_positive_float(weight_kg, "Weight (kg)")
    height = parse_positive_float(height_m, "Height (m)")
    bmi = weight / (height ** 2)
    return round(bmi, 2)


def classify_bmi(bmi: float) -> BmiCategory:
    """Classify a BMI value into its standard WHO health category."""
    if not math.isfinite(bmi) or bmi <= 0:
        raise ValueError("BMI must be a positive finite number.")

    for upper_bound, category in CATEGORIES:
        if bmi < upper_bound:
            return category
    return OBESE_CATEGORY


def evaluate_bmi(
    raw_weight: str | float | int, raw_height: str | float | int
) -> Tuple[float, BmiCategory]:
    """Validate inputs, compute rounded BMI, and return (bmi, category)."""
    weight = parse_positive_float(raw_weight, "Weight (kg)")
    height = parse_positive_float(raw_height, "Height (m)")
    bmi = round(weight / (height ** 2), 2)
    category = classify_bmi(bmi)
    return bmi, category
