"""SQLite persistence layer for users, chat rooms, and message history."""

from __future__ import annotations

from datetime import datetime
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
from typing import Optional


DEFAULT_DB_PATH = "chat_app.db"
PBKDF2_ITERATIONS = 120_000
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{2,32}$")
ROOM_CLEAN_RE = re.compile(r"[^a-z0-9_-]+")


def normalize_room_name(name: str) -> str:
    """Normalize a user-supplied room name into a clean slug (without leading #)."""
    cleaned = name.strip().lstrip("#").lower().replace(" ", "-")
    cleaned = ROOM_CLEAN_RE.sub("-", cleaned).strip("-")
    return cleaned[:32]


def _hash_password(password: str, salt_hex: str) -> str:
    """Derive a PBKDF2-HMAC-SHA256 digest for `password` using hex-encoded `salt_hex`."""
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return digest.hex()


class ChatDatabase:
    """Thread-safe SQLite storage for authentication, rooms, and chat history."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys = ON;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS rooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_name TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (room_name) REFERENCES rooms(name) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_room_id
                ON messages(room_name, id);
                """
            )
            now = datetime.now().isoformat(timespec="seconds")
            for default_room in ("general", "random"):
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO rooms (name, created_by, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (default_room, "system", now),
                )
            self._conn.commit()

    def close(self) -> None:
        """Close the SQLite connection."""
        with self._lock:
            self._conn.close()

    def register_user(self, username: str, password: str) -> tuple[bool, str]:
        """Register a new user with salted PBKDF2 password hashing."""
        clean_user = username.strip()
        if not USERNAME_RE.match(clean_user):
            return (
                False,
                "Username must be 2-32 characters (letters, numbers, _, -, .).",
            )
        if len(password) < 4:
            return False, "Password must be at least 4 characters long."

        salt_hex = secrets.token_hex(16)
        pw_hash = _hash_password(password, salt_hex)
        now = datetime.now().isoformat(timespec="seconds")

        with self._lock:
            existing = self._conn.execute(
                "SELECT 1 FROM users WHERE username = ?",
                (clean_user,),
            ).fetchone()
            if existing is not None:
                return False, f"Username '{clean_user}' is already taken."

            self._conn.execute(
                """
                INSERT INTO users (username, password_hash, salt, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (clean_user, pw_hash, salt_hex, now),
            )
            self._conn.commit()

        return True, "Account registered successfully."

    def authenticate_user(self, username: str, password: str) -> tuple[bool, str, str]:
        """Verify credentials and return (ok, message, canonical_username)."""
        clean_user = username.strip()
        if not clean_user or not password:
            return False, "Username and password are required.", ""

        with self._lock:
            row = self._conn.execute(
                "SELECT username, password_hash, salt FROM users WHERE username = ?",
                (clean_user,),
            ).fetchone()

        if row is None:
            return False, "Account not found. Click Register to create it.", ""

        candidate_hash = _hash_password(password, row["salt"])
        if not hmac.compare_digest(candidate_hash, row["password_hash"]):
            return False, "Invalid username or password.", ""

        return True, "Login successful.", str(row["username"])

    def list_rooms(self) -> list[str]:
        """Return all chat room names ordered alphabetically with 'general' first."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT name FROM rooms ORDER BY (name != 'general'), name ASC"
            ).fetchall()
        return [str(r["name"]) for r in rows]

    def room_exists(self, room_name: str) -> bool:
        """Check whether a normalized room exists."""
        slug = normalize_room_name(room_name)
        if not slug:
            return False
        with self._lock:
            row = self._conn.execute(
                "SELECT 1 FROM rooms WHERE name = ?",
                (slug,),
            ).fetchone()
        return row is not None

    def create_room(self, room_name: str, created_by: str) -> tuple[bool, str, str]:
        """Create a new named room; returns (created, message, normalized_name)."""
        slug = normalize_room_name(room_name)
        if not slug:
            return False, "Room name must contain letters or numbers.", ""

        now = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            existing = self._conn.execute(
                "SELECT 1 FROM rooms WHERE name = ?",
                (slug,),
            ).fetchone()
            if existing is not None:
                return False, f"Room '#{slug}' already exists.", slug

            self._conn.execute(
                """
                INSERT INTO rooms (name, created_by, created_at)
                VALUES (?, ?, ?)
                """,
                (slug, created_by, now),
            )
            self._conn.commit()
        return True, f"Created room '#{slug}'.", slug

    def save_message(
        self,
        room_name: str,
        sender: str,
        content: str,
        timestamp: Optional[str] = None,
    ) -> dict[str, str]:
        """Persist a chat message for `room_name` and return its stored record."""
        slug = normalize_room_name(room_name)
        ts = timestamp or datetime.now().strftime("%H:%M")
        now = datetime.now().isoformat(timespec="seconds")

        with self._lock:
            self._conn.execute(
                """
                INSERT INTO messages (room_name, sender, content, timestamp, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (slug, sender, content, ts, now),
            )
            self._conn.commit()

        return {
            "room": slug,
            "sender": sender,
            "content": content,
            "timestamp": ts,
        }

    def get_room_history(self, room_name: str, limit: int = 100) -> list[dict[str, str]]:
        """Return up to `limit` past messages in `room_name` in chronological order."""
        slug = normalize_room_name(room_name)
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT room_name, sender, content, timestamp
                FROM (
                    SELECT id, room_name, sender, content, timestamp
                    FROM messages
                    WHERE room_name = ?
                    ORDER BY id DESC
                    LIMIT ?
                )
                ORDER BY id ASC
                """,
                (slug, limit),
            ).fetchall()

        return [
            {
                "room": str(r["room_name"]),
                "sender": str(r["sender"]),
                "content": str(r["content"]),
                "timestamp": str(r["timestamp"]),
            }
            for r in rows
        ]
