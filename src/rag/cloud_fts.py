"""Turso-native FTS document storage.

Turso does not support SQLite FTS5. This module uses its Tantivy-backed
``USING fts`` index while keeping document records queryable as ordinary rows.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Iterable


DOCUMENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS search_documents (
    document_id TEXT PRIMARY KEY,
    campaign_id TEXT,
    content TEXT NOT NULL,
    context TEXT NOT NULL DEFAULT '',
    source_file TEXT,
    json_path TEXT,
    content_hash TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS search_documents_fts
    ON search_documents USING fts(content, context)
    WITH (tokenizer = 'simple');
"""


def initialize_cloud_fts(connection: Any) -> None:
    connection.executescript(DOCUMENT_SCHEMA)


def document_id(document: dict[str, Any]) -> str:
    value = f"{document.get('source_file', '')}:{document.get('json_path', '')}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def upsert_documents(connection: Any, documents: Iterable[dict[str, Any]]) -> int:
    initialize_cloud_fts(connection)
    changed = 0
    now = datetime.now(timezone.utc).isoformat()
    for document in documents:
        content = str(document.get("content") or "").strip()
        if not content:
            continue
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        key = document_id(document)
        current = connection.execute(
            "SELECT content_hash FROM search_documents WHERE document_id = ?", (key,)
        ).fetchone()
        if current and current[0] == content_hash:
            continue
        connection.execute(
            """INSERT INTO search_documents
            (document_id, campaign_id, content, context, source_file, json_path,
             content_hash, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_id) DO UPDATE SET
              campaign_id=excluded.campaign_id, content=excluded.content,
              context=excluded.context, source_file=excluded.source_file,
              json_path=excluded.json_path, content_hash=excluded.content_hash,
              updated_at=excluded.updated_at""",
            (key, document.get("campaign_id"), content, str(document.get("context") or ""),
             document.get("source_file"), document.get("json_path"), content_hash, now),
        )
        changed += 1
    connection.commit()
    return changed


def search_cloud_documents(connection: Any, query: str, limit: int = 5) -> list[dict[str, Any]]:
    if not query.strip():
        return []
    cursor = connection.execute(
        """SELECT document_id, campaign_id, content, context, source_file, json_path,
                  fts_score(content, context, ?) AS relevance
           FROM search_documents
           WHERE fts_match(content, context, ?)
           ORDER BY relevance DESC LIMIT ?""",
        (query, query, limit),
    )
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

