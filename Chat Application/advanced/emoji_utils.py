"""Emoji shortcode conversion utilities."""

from __future__ import annotations

import re


EMOJI_SHORTCODES: dict[str, str] = {
    ":smile:": "😄",
    ":grin:": "😁",
    ":joy:": "😂",
    ":rofl:": "🤣",
    ":laughing:": "😆",
    ":wink:": "😉",
    ":blush:": "😊",
    ":heart_eyes:": "😍",
    ":sunglasses:": "😎",
    ":thinking:": "🤔",
    ":neutral_face:": "😐",
    ":sweat_smile:": "😅",
    ":cry:": "😢",
    ":sob:": "😭",
    ":angry:": "😠",
    ":scream:": "😱",
    ":partying:": "🥳",
    ":wave:": "👋",
    ":thumbsup:": "👍",
    ":+1:": "👍",
    ":thumbsdown:": "👎",
    ":-1:": "👎",
    ":clap:": "👏",
    ":pray:": "🙏",
    ":ok_hand:": "👌",
    ":muscle:": "💪",
    ":eyes:": "👀",
    ":heart:": "❤️",
    ":broken_heart:": "💔",
    ":fire:": "🔥",
    ":sparkles:": "✨",
    ":star:": "⭐",
    ":100:": "💯",
    ":tada:": "🎉",
    ":rocket:": "🚀",
    ":bulb:": "💡",
    ":coffee:": "☕",
    ":check:": "✅",
    ":white_check_mark:": "✅",
    ":x:": "❌",
    ":warning:": "⚠️",
    ":lock:": "🔒",
}

QUICK_EMOJIS: list[tuple[str, str]] = [
    (":smile:", "😄"),
    (":joy:", "😂"),
    (":heart:", "❤️"),
    (":thumbsup:", "👍"),
    (":fire:", "🔥"),
    (":tada:", "🎉"),
    (":rocket:", "🚀"),
    (":wave:", "👋"),
    (":thinking:", "🤔"),
    (":sunglasses:", "😎"),
    (":clap:", "👏"),
    (":coffee:", "☕"),
    (":100:", "💯"),
    (":cry:", "😢"),
    (":sparkles:", "✨"),
    (":check:", "✅"),
]

_SHORTCODE_PATTERN = re.compile(r":[a-zA-Z0-9_+-]+:")


def replace_shortcodes(text: str) -> str:
    """Convert known :shortcode: tokens in `text` to Unicode emoji characters."""
    return _SHORTCODE_PATTERN.sub(
        lambda match: EMOJI_SHORTCODES.get(match.group(0).lower(), match.group(0)),
        text,
    )
