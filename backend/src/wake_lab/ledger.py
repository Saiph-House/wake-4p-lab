"""Append-only SQLite ledger for 4-channel Wake-Mux run telemetry."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_run_id(payload: dict[str, Any], timestamp: str | None = None) -> str:
    """Create a deterministic, collision-resistant run identifier."""
    ts = timestamp or _utc_now()
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(f"{ts}:{canonical}".encode("utf-8")).hexdigest()[:12].upper()
    compact_ts = ts.replace("-", "").replace(":", "").replace(".", "")[:15]
    return f"RUN-{compact_ts}-{digest}"


class RunLedger:
    """Append-only SQLite store for completed or quarantined Wake-Mux runs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    dataset_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    final_loss REAL,
                    generated TEXT,
                    result_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def append(self, result_dict: dict[str, Any], run_id: str | None = None) -> str:
        """Append a single run snapshot; never overwrites existing records."""
        created_at = _utc_now()
        assigned_id = run_id or make_run_id(result_dict, timestamp=created_at)
        dataset_name = str(result_dict.get("config", {}).get("dataset_name", "unknown"))
        status = str(result_dict.get("status", "UNKNOWN"))
        final_loss = result_dict.get("final_loss")
        generated = result_dict.get("generated")
        serialized = json.dumps(result_dict, sort_keys=True)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (run_id, created_at, dataset_name, status, final_loss, generated, result_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (assigned_id, created_at, dataset_name, status, final_loss, generated, serialized),
            )
            conn.commit()
        return assigned_id

    def get(self, run_id: str) -> dict[str, Any] | None:
        """Retrieve a single saved run snapshot by ID."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT run_id, created_at, dataset_name, status, final_loss, generated, result_json FROM runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row["run_id"],
            "created_at": row["created_at"],
            "dataset_name": row["dataset_name"],
            "status": row["status"],
            "final_loss": row["final_loss"],
            "generated": row["generated"],
            "result": json.loads(row["result_json"]),
        }

    def list_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        """List recent run summaries newest first."""
        safe_limit = max(1, min(int(limit), 100))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, created_at, dataset_name, status, final_loss, generated
                FROM runs
                ORDER BY rowid DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [dict(r) for r in rows]
