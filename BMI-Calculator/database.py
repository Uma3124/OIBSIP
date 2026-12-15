"""SQLite persistence layer for multi-user BMI records with robust error handling."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Iterator, List, Optional


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "bmi_history.db"


class DatabaseError(Exception):
    """Raised when a database read or write operation fails."""


@dataclass(frozen=True)
class BmiRecord:
    """Represents a single persisted BMI measurement for a user."""

    id: int
    user_name: str
    weight_kg: float
    height_m: float
    bmi: float
    category: str
    recorded_at: str


def normalize_user_name(user_name: str) -> str:
    """Validate and normalize a user's display name."""
    if not isinstance(user_name, str):
        raise ValueError("User name must be a string.")
    cleaned = " ".join(user_name.strip().split())
    if not cleaned:
        raise ValueError("User name cannot be empty. Please enter or select a user.")
    if len(cleaned) > 64:
        raise ValueError("User name must be 64 characters or fewer.")
    return cleaned


class BmiDatabase:
    """SQLite storage manager for multi-user BMI measurements."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._initialize_schema()

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
        except (sqlite3.Error, OSError) as exc:
            raise DatabaseError(f"Could not open database '{self.db_path}': {exc}") from exc

        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize_schema(self) -> None:
        try:
            with self._session() as conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS bmi_records (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        weight_kg REAL NOT NULL,
                        height_m REAL NOT NULL,
                        bmi REAL NOT NULL,
                        category TEXT NOT NULL,
                        recorded_at TEXT NOT NULL,
                        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                    );

                    CREATE INDEX IF NOT EXISTS idx_bmi_records_user_time
                        ON bmi_records (user_id, recorded_at, id);
                    """
                )
        except DatabaseError:
            raise
        except (sqlite3.Error, OSError) as exc:
            raise DatabaseError(f"Failed to initialize database schema: {exc}") from exc

    def list_users(self) -> List[str]:
        """Return all registered user names sorted alphabetically."""
        try:
            with self._session() as conn:
                rows = conn.execute(
                    "SELECT name FROM users ORDER BY name COLLATE NOCASE ASC;"
                ).fetchall()
                return [str(row["name"]) for row in rows]
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to read users from database: {exc}") from exc

    def ensure_user(self, user_name: str) -> int:
        """Fetch an existing user's ID or create a new user record."""
        cleaned = normalize_user_name(user_name)
        now_iso = datetime.now().isoformat(timespec="seconds")
        try:
            with self._session() as conn:
                row = conn.execute(
                    "SELECT id FROM users WHERE name = ? COLLATE NOCASE;",
                    (cleaned,),
                ).fetchone()
                if row is not None:
                    return int(row["id"])
                cursor = conn.execute(
                    "INSERT INTO users (name, created_at) VALUES (?, ?);",
                    (cleaned, now_iso),
                )
                return int(cursor.lastrowid)
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to save user '{cleaned}' to database: {exc}") from exc

    def add_record(
        self,
        user_name: str,
        weight_kg: float,
        height_m: float,
        bmi: float,
        category: str,
        recorded_at: Optional[str] = None,
    ) -> BmiRecord:
        """Persist a new BMI record for the specified user."""
        cleaned = normalize_user_name(user_name)
        timestamp = recorded_at or datetime.now().isoformat(timespec="seconds")
        try:
            with self._session() as conn:
                row = conn.execute(
                    "SELECT id, name FROM users WHERE name = ? COLLATE NOCASE;",
                    (cleaned,),
                ).fetchone()
                if row is not None:
                    user_id = int(row["id"])
                    canonical_name = str(row["name"])
                else:
                    user_cursor = conn.execute(
                        "INSERT INTO users (name, created_at) VALUES (?, ?);",
                        (cleaned, timestamp),
                    )
                    user_id = int(user_cursor.lastrowid)
                    canonical_name = cleaned

                cursor = conn.execute(
                    """
                    INSERT INTO bmi_records (
                        user_id, weight_kg, height_m, bmi, category, recorded_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (user_id, weight_kg, height_m, bmi, category, timestamp),
                )
                return BmiRecord(
                    id=int(cursor.lastrowid),
                    user_name=canonical_name,
                    weight_kg=float(weight_kg),
                    height_m=float(height_m),
                    bmi=float(bmi),
                    category=category,
                    recorded_at=timestamp,
                )
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Failed to write BMI record for '{cleaned}' to database: {exc}"
            ) from exc

    def get_records(self, user_name: str) -> List[BmiRecord]:
        """Return all BMI records for a user ordered chronologically."""
        cleaned = normalize_user_name(user_name)
        try:
            with self._session() as conn:
                rows = conn.execute(
                    """
                    SELECT
                        r.id,
                        u.name AS user_name,
                        r.weight_kg,
                        r.height_m,
                        r.bmi,
                        r.category,
                        r.recorded_at
                    FROM bmi_records r
                    JOIN users u ON r.user_id = u.id
                    WHERE u.name = ? COLLATE NOCASE
                    ORDER BY r.recorded_at ASC, r.id ASC;
                    """,
                    (cleaned,),
                ).fetchall()
                return [
                    BmiRecord(
                        id=int(row["id"]),
                        user_name=str(row["user_name"]),
                        weight_kg=float(row["weight_kg"]),
                        height_m=float(row["height_m"]),
                        bmi=float(row["bmi"]),
                        category=str(row["category"]),
                        recorded_at=str(row["recorded_at"]),
                    )
                    for row in rows
                ]
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Failed to read BMI records for '{cleaned}' from database: {exc}"
            ) from exc

    def delete_record(self, record_id: int) -> bool:
        """Delete a single BMI record by ID. Returns True if a row was deleted."""
        try:
            with self._session() as conn:
                cursor = conn.execute(
                    "DELETE FROM bmi_records WHERE id = ?;", (record_id,)
                )
                return cursor.rowcount > 0
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Failed to delete BMI record {record_id}: {exc}"
            ) from exc

    def delete_user(self, user_name: str) -> bool:
        """Delete a user and all associated BMI records."""
        cleaned = normalize_user_name(user_name)
        try:
            with self._session() as conn:
                cursor = conn.execute(
                    "DELETE FROM users WHERE name = ? COLLATE NOCASE;",
                    (cleaned,),
                )
                return cursor.rowcount > 0
        except DatabaseError:
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Failed to delete user '{cleaned}' from database: {exc}"
            ) from exc
