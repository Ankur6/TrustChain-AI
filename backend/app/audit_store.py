from __future__ import annotations

from collections import deque
from threading import Lock

from .schemas import AuditRecord


class InMemoryAuditStore:
    """Small local demo store. Records disappear when the API process restarts."""

    def __init__(self, max_records: int = 500) -> None:
        self._records: deque[AuditRecord] = deque(maxlen=max_records)
        self._lock = Lock()

    def add(self, record: AuditRecord) -> None:
        with self._lock:
            self._records.appendleft(record)

    def list(self, limit: int = 50) -> list[AuditRecord]:
        with self._lock:
            return list(self._records)[:limit]
