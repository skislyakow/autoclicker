"""SQLite-backed task queue that survives process and container restarts."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing


class TaskStore:
    """A minimal persistent queue with at-least-once delivery semantics."""

    def __init__(self, path: str = "state/tasks.sqlite3"):
        self.path = path
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status, id)"
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=30)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def add(self, task: dict) -> int:
        payload = json.dumps(task, ensure_ascii=False)
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("INSERT INTO tasks(payload) VALUES (?)", (payload,))
            return int(cursor.lastrowid)

    def lease(self) -> tuple[int, dict] | None:
        """Atomically claim the oldest pending task."""
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT id, payload FROM tasks WHERE status='pending' "
                    "ORDER BY id LIMIT 1"
                ).fetchone()
                if row is None:
                    conn.rollback()
                    return None
                conn.execute("UPDATE tasks SET status='processing' WHERE id=?", (row[0],))
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        return int(row[0]), json.loads(row[1])

    def complete(self, task_id: int) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))

    def fail(self, task_id: int) -> None:
        """Return a failed task to the queue for a later retry."""
        with closing(self._connect()) as conn, conn:
            conn.execute("UPDATE tasks SET status='pending' WHERE id=?", (task_id,))

    def recover(self) -> int:
        """Restore tasks left in 'processing' by a crashed worker."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "UPDATE tasks SET status='pending' WHERE status='processing'"
            )
            return int(cursor.rowcount)

    def count(self, status: str = "pending") -> int:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE status=?", (status,)
            ).fetchone()
            return int(row[0])
