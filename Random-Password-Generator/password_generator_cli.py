"""Beginner Tier: Command-Line Random Password Generator.

Uses Python's built-in ``random`` and ``string`` modules to generate passwords
meeting user-defined length and character-type criteria.
"""

from __future__ import annotations

import random
import string

MIN_PASSWORD_LENGTH = 8
MIN_CHARACTER_TYPES = 2

CHARACTER_TYPES: list[tuple[str, str]] = [
    ("uppercase letters (A-Z)", string.ascii_uppercase),
    ("lowercase letters (a-z)", string.ascii_lowercase),
    ("numbers (0-9)", string.digits),
    ("symbols (!@#$...)", string.punctuation),
]


def prompt_password_length() -> int:
    """Prompt the user until a valid integer length >= 8 is provided."""
    while True:
        raw_value = input(
            f"Enter desired password length (minimum {MIN_PASSWORD_LENGTH}): "
        ).strip()
        try:
            length = int(raw_value)
        except ValueError:
            print("Invalid input. Please enter a whole number.")
            continue

        if length < MIN_PASSWORD_LENGTH:
            print(
                f"Password length must be at least {MIN_PASSWORD_LENGTH} characters."
            )
            continue

        return length


def prompt_yes_no(prompt_text: str) -> bool:
    """Prompt the user for a yes/no response and validate input."""
    while True:
        answer = input(f"{prompt_text} (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Invalid input. Please enter 'y' or 'n'.")


def prompt_character_types() -> list[str]:
    """Prompt the user to select at least 2 character types."""
    while True:
        print("\nSelect character types to include (choose at least 2):")
        selected_pools: list[str] = []
        for label, charset in CHARACTER_TYPES:
            if prompt_yes_no(f"Include {label}?"):
                selected_pools.append(charset)

        if len(selected_pools) < MIN_CHARACTER_TYPES:
            print(
                f"You selected {len(selected_pools)} type(s). "
                f"Please select at least {MIN_CHARACTER_TYPES} character types."
            )
            continue

        return selected_pools


def generate_password(length: int, selected_pools: list[str]) -> str:
    """Generate a random password matching the length and character pools.

    Guarantees at least one character from each selected character type.
    """
    if length < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password length must be at least {MIN_PASSWORD_LENGTH}."
        )
    if len(selected_pools) < MIN_CHARACTER_TYPES:
        raise ValueError(
            f"At least {MIN_CHARACTER_TYPES} character types must be selected."
        )

    combined_pool = "".join(selected_pools)
    password_chars = [random.choice(pool) for pool in selected_pools]
    remaining_count = length - len(password_chars)
    password_chars.extend(
        random.choice(combined_pool) for _ in range(remaining_count)
    )
    random.shuffle(password_chars)
    return "".join(password_chars)


def main() -> None:
    """Run the interactive beginner CLI password generator loop."""
    print("=== Random Password Generator (Beginner CLI) ===")
    while True:
        length = prompt_password_length()
        selected_pools = prompt_character_types()
        password = generate_password(length, selected_pools)

        print(f"\nGenerated Password: {password}\n")

        if not prompt_yes_no("Generate another password?"):
            print("Goodbye!")
            break
        print()


if __name__ == "__main__":
    main()
