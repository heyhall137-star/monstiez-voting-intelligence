"""Structured campaign search over the canonical SQLite store."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VALID_STATUSES = {"ongoing", "upcoming", "ended"}
DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def _database_path(path: str | Path | None) -> Path:
    if path:
        return Path(path)
    return Path(os.getenv("VOTE_DATABASE_PATH", "data/processed/canonical.sqlite"))


def _connect(database_path: str | Path | None):
    """Use Turso in deployment and local SQLite for development/tests."""
    if database_path is None and os.getenv("TURSO_DATABASE_URL"):
        try:
            import turso_serverless
        except ImportError as error:
            raise RuntimeError("Turso support requires turso_serverless") from error
        return turso_serverless.connect(
            os.environ["TURSO_DATABASE_URL"],
            auth_token=os.getenv("TURSO_AUTH_TOKEN"),
        )
    path = _database_path(database_path)
    return sqlite3.connect(path) if path.is_file() else None


def _row_dict(row: Any, columns: list[str]) -> dict[str, Any]:
    return dict(row) if isinstance(row, sqlite3.Row) else dict(zip(columns, row))


def _freshness(connection: Any) -> dict[str, Any] | None:
    if not _has_table(connection, "pipeline_runs"):
        return None
    cursor = connection.execute(
        """SELECT run_id, finished_at, status, campaigns_seen, candidates_seen,
                  documents_changed, error FROM pipeline_runs
           WHERE status IN ('success', 'partial') ORDER BY finished_at DESC LIMIT 1"""
    )
    row = cursor.fetchone()
    if not row:
        return None
    columns = [column[0] for column in cursor.description]
    return _row_dict(row, columns)


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def campaign_status(start_at: Any, end_at: Any, now: datetime | None = None) -> str | None:
    """Classify timestamps in UTC; missing or malformed times remain unknown."""
    start = _parse_time(start_at)
    end = _parse_time(end_at)
    if not start and not end:
        return None
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    if start and current < start:
        return "upcoming"
    if end and current > end:
        return "ended"
    return "ongoing"


def _has_table(connection: sqlite3.Connection, name: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def search_campaigns(
    query: str,
    *,
    status: str | None = None,
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    database_path: str | Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Search campaigns and candidates without generating prose."""
    query = (query or "").strip()
    if status and status not in VALID_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(sorted(VALID_STATUSES))}")
    if not query:
        return {"query": query, "status": status, "total": 0, "limit": limit, "offset": offset, "results": []}

    limit = max(1, min(int(limit), MAX_LIMIT))
    offset = max(0, int(offset))
    base = {"query": query, "status": status, "limit": limit, "offset": offset, "results": []}
    connection = _connect(database_path)
    if connection is None:
        return {**base, "total": 0, "data_available": False}

    like = f"%{query}%"
    try:
        try:
            freshness = _freshness(connection)
            if not _has_table(connection, "campaigns"):
                return {**base, "total": 0, "data_available": False}
            has_candidates = _has_table(connection, "campaign_candidates")
            candidate_join = "LEFT JOIN campaign_candidates cc ON cc.campaign_id = c.campaign_id" if has_candidates else ""
            candidate_match = " OR cc.original_name LIKE :q" if has_candidates else ""
            cursor = connection.execute(
                f"""SELECT DISTINCT c.* FROM campaigns c {candidate_join}
                    WHERE (c.name LIKE :q OR COALESCE(c.description, '') LIKE :q{candidate_match})
                    ORDER BY COALESCE(c.start_at, c.campaign_id) DESC""",
                {"q": like},
            )
            rows = cursor.fetchall()
            columns = [column[0] for column in cursor.description]
            results = []
            for row in rows:
                item = _row_dict(row, columns)
                item["status"] = campaign_status(item.get("start_at"), item.get("end_at"), now)
                if status and item["status"] != status:
                    continue
                if has_candidates:
                    candidate_cursor = connection.execute(
                        "SELECT * FROM campaign_candidates WHERE campaign_id = ?",
                        (item.get("campaign_id"),),
                    )
                    candidate_columns = [column[0] for column in candidate_cursor.description]
                    item["candidates"] = [_row_dict(candidate, candidate_columns)
                                          for candidate in candidate_cursor.fetchall()]
                results.append(item)
            total = len(results)
            return {**base, "total": total, "data_available": True, "freshness": freshness,
                    "results": results[offset:offset + limit]}
        finally:
            connection.close()
    except (sqlite3.Error, OSError, ValueError):
        return {**base, "total": 0, "data_available": False}

