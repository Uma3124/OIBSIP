"""Cryptographically secure password generation and strength evaluation.

Uses Python's ``secrets`` module (never ``random``) so all password choices
and shuffles are suitable for security-sensitive contexts.
"""

from __future__ import annotations

from dataclasses import dataclass
import secrets
import string
from typing import Literal

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MIN_CHARACTER_TYPES = 2
AMBIGUOUS_CHARACTERS = frozenset("0OIl1")

StrengthLabel = Literal["Weak", "Medium", "Strong"]


@dataclass(frozen=True)
class PasswordOptions:
    """Configuration options for password generation."""

    length: int = 16
    include_uppercase: bool = True
    include_lowercase: bool = True
    include_numbers: bool = True
    include_symbols: bool = True
    exclude_ambiguous: bool = False


@dataclass(frozen=True)
class StrengthResult:
    """Evaluated password strength details for UI display."""

    label: StrengthLabel
    score: int
    color: str
    diversity_count: int


def _filter_pool(pool: str, exclude_ambiguous: bool) -> str:
    if not exclude_ambiguous:
        return pool
    return "".join(ch for ch in pool if ch not in AMBIGUOUS_CHARACTERS)


def build_character_pools(options: PasswordOptions) -> list[str]:
    """Validate options and return active character pools."""
    if not isinstance(options.length, int) or isinstance(options.length, bool):
        raise ValueError("Password length must be a whole number.")
    if options.length < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password length must be at least {MIN_PASSWORD_LENGTH} characters."
        )
    if options.length > MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password length cannot exceed {MAX_PASSWORD_LENGTH} characters."
        )

    candidates: list[tuple[bool, str]] = [
        (options.include_uppercase, string.ascii_uppercase),
        (options.include_lowercase, string.ascii_lowercase),
        (options.include_numbers, string.digits),
        (options.include_symbols, string.punctuation),
    ]

    pools: list[str] = []
    for enabled, raw_pool in candidates:
        if enabled:
            filtered = _filter_pool(raw_pool, options.exclude_ambiguous)
            if filtered:
                pools.append(filtered)

    if len(pools) < MIN_CHARACTER_TYPES:
        raise ValueError(
            f"Select at least {MIN_CHARACTER_TYPES} character types."
        )

    return pools


def secure_shuffle(chars: list[str]) -> list[str]:
    """Perform an unbiased Fisher-Yates shuffle using ``secrets.randbelow``."""
    shuffled = list(chars)
    for idx in range(len(shuffled) - 1, 0, -1):
        swap_idx = secrets.randbelow(idx + 1)
        shuffled[idx], shuffled[swap_idx] = shuffled[swap_idx], shuffled[idx]
    return shuffled


def generate_secure_password(options: PasswordOptions) -> str:
    """Generate a cryptographically secure password matching ``options``.

    Guarantees at least one character from every selected character pool.
    """
    pools = build_character_pools(options)
    combined_pool = "".join(pools)

    # Guarantee at least one character from each enabled character type.
    password_chars = [secrets.choice(pool) for pool in pools]
    remaining = options.length - len(password_chars)
    password_chars.extend(
        secrets.choice(combined_pool) for _ in range(remaining)
    )

    return "".join(secure_shuffle(password_chars))


def evaluate_password_strength(password: str) -> StrengthResult:
    """Evaluate password strength based on length and character diversity."""
    if not password:
        return StrengthResult(label="Weak", score=0, color="#dc2626", diversity_count=0)

    has_upper = any(ch in string.ascii_uppercase for ch in password)
    has_lower = any(ch in string.ascii_lowercase for ch in password)
    has_digit = any(ch in string.digits for ch in password)
    has_symbol = any(ch in string.punctuation for ch in password)

    diversity = sum((has_upper, has_lower, has_digit, has_symbol))
    length = len(password)

    # Length contributes up to 60 points; character diversity up to 40 points.
    length_score = min(60, max(0, (length - 4) * 4))
    diversity_score = diversity * 10
    score = min(100, length_score + diversity_score)

    if length < MIN_PASSWORD_LENGTH or diversity < MIN_CHARACTER_TYPES:
        return StrengthResult(
            label="Weak",
            score=min(score, 35),
            color="#dc2626",
            diversity_count=diversity,
        )

    if length >= 12 and diversity >= 3 and score >= 70:
        return StrengthResult(
            label="Strong",
            score=score,
            color="#16a34a",
            diversity_count=diversity,
        )

    if length >= 10 or diversity >= 3:
        return StrengthResult(
            label="Medium",
            score=max(score, 45),
            color="#d97706",
            diversity_count=diversity,
        )

    return StrengthResult(
        label="Weak",
        score=min(score, 39),
        color="#dc2626",
        diversity_count=diversity,
    )
