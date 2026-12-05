from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import Lock

from .schemas import AuditRecord


class SQLiteAuditStore:
    """SQLite-backed audit store that survives API process restarts."""

    def __init__(
        self,
        max_records: int = 500,
        db_path: str | Path | None = None,
    ) -> None:
        if max_records < 1:
            raise ValueError("max_records must be at least 1")

        self.max_records = max_records
        self.db_path = (
            Path(db_path).expanduser().resolve()
            if db_path is not None
            else Path(__file__).resolve().parents[1] / "trustchain_audit.db"
        )
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._initialize()

    def _initialize(self) -> None:
        with self._lock:
            connection = sqlite3.connect(self.db_path, timeout=10)
            try:
                with connection:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS audit_records (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            trace_id TEXT NOT NULL UNIQUE,
                            created_at TEXT NOT NULL,
                            record_json TEXT NOT NULL
                        )
                        """
                    )
                    connection.execute(
                        "CREATE INDEX IF NOT EXISTS idx_audit_records_created_at "
                        "ON audit_records(created_at)"
                    )
            finally:
                connection.close()

    def add(self, record: AuditRecord) -> None:
        record_json = record.model_dump_json()
        with self._lock:
            connection = sqlite3.connect(self.db_path, timeout=10)
            try:
                with connection:
                    connection.execute(
                        """
                        INSERT INTO audit_records (trace_id, created_at, record_json)
                        VALUES (?, ?, ?)
                        ON CONFLICT(trace_id) DO UPDATE SET
                            created_at = excluded.created_at,
                            record_json = excluded.record_json
                        """,
                        (
                            record.trace_id,
                            record.created_at.isoformat(),
                            record_json,
                        ),
                    )
                    connection.execute(
                        """
                        DELETE FROM audit_records
                        WHERE id NOT IN (
                            SELECT id FROM audit_records
                            ORDER BY id DESC
                            LIMIT ?
                        )
                        """,
                        (self.max_records,),
                    )
            finally:
                connection.close()

    def list(self, limit: int = 50) -> list[AuditRecord]:
        if limit <= 0:
            return []

        with self._lock:
            connection = sqlite3.connect(self.db_path, timeout=10)
            try:
                rows = connection.execute(
                    """
                    SELECT record_json
                    FROM audit_records
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            finally:
                connection.close()

        return [AuditRecord.model_validate_json(row[0]) for row in rows]
