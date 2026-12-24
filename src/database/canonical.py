"""Canonical SQLite schema and configuration-driven ingestion."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Iterable

from src.collectors.pagination import get_value


SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id TEXT PRIMARY KEY,
    name TEXT,
    description TEXT,
    start_at TEXT,
    end_at TEXT,
    timezone TEXT,
    source_status TEXT,
    platform_id TEXT,
    source_campaign_id TEXT,
    raw_record TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS campaign_sources (
    campaign_source_id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    platform_id TEXT,
    source_name TEXT,
    source_url TEXT,
    source_status TEXT,
    raw_record TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS campaign_candidates (
    campaign_candidate_id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    original_name TEXT,
    candidate_type TEXT,
    source_candidate_id TEXT,
    raw_record TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_campaign_candidates_campaign
    ON campaign_candidates(campaign_id);
CREATE TABLE IF NOT EXISTS matching_evidence (
    evidence_id TEXT PRIMARY KEY,
    campaign_id TEXT,
    candidate_id TEXT,
    evidence_type TEXT,
    evidence_json TEXT NOT NULL,
    observed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    campaigns_seen INTEGER NOT NULL DEFAULT 0,
    candidates_seen INTEGER NOT NULL DEFAULT 0,
    documents_changed INTEGER NOT NULL DEFAULT 0,
    error TEXT
);
"""


def initialize_database(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA)


def _value(record: dict[str, Any], specification: Any) -> Any:
    specifications = specification if isinstance(specification, list) else [specification]
    for path in specifications:
        if not isinstance(path, str):
            continue
        try:
            value = get_value(record, path)
        except (KeyError, TypeError):
            continue
        if value not in (None, ""):
            return value
    return None


def _mapping_value(record: dict[str, Any], mapping: dict[str, Any], name: str) -> Any:
    specification = mapping.get(name)
    if isinstance(specification, dict):
        specification = specification.get("source")
    return _value(record, specification)


def normalize_record(record: dict[str, Any], platform_config: dict[str, Any]) -> dict[str, Any] | None:
    """Normalize one source record; unknown/malformed records are skipped."""
    if not isinstance(record, dict):
        return None
    platform = platform_config.get("platform", {})
    mappings = platform_config.get("mappings", {})
    campaign_mapping = mappings.get("campaign", {})
    source_id = _mapping_value(record, campaign_mapping, "source_id")
    name = _mapping_value(record, campaign_mapping, "name")
    if source_id in (None, "") or name in (None, ""):
        return None
    platform_id = str(platform.get("id", "unknown"))
    source_id = str(source_id)
    campaign_id = f"{platform_id}:{source_id}"
    candidates = []
    candidate_mapping = mappings.get("candidate", {})
    candidate_records = _value(record, candidate_mapping.get("records")) or []
    if isinstance(candidate_records, list):
        for candidate in candidate_records:
            if not isinstance(candidate, dict):
                continue
            candidate_id = _mapping_value(candidate, candidate_mapping, "source_id")
            candidate_name = _mapping_value(candidate, candidate_mapping, "name")
            if candidate_id is None and candidate_name is None:
                continue
            candidate_id = str(candidate_id or candidate_name)
            candidates.append({
                "campaign_candidate_id": f"{campaign_id}:{candidate_id}",
                "campaign_id": campaign_id,
                "original_name": str(candidate_name or candidate_id),
                "candidate_type": _mapping_value(candidate, candidate_mapping, "type"),
                "source_candidate_id": candidate_id,
                "raw_record": candidate,
            })
    return {
        "campaign_id": campaign_id,
        "name": str(name),
        "description": _mapping_value(record, campaign_mapping, "description"),
        "start_at": _mapping_value(record, campaign_mapping, "start_at"),
        "end_at": _mapping_value(record, campaign_mapping, "end_at"),
        "timezone": _mapping_value(record, campaign_mapping, "timezone") or "UTC",
        "source_status": _mapping_value(record, campaign_mapping, "status"),
        "platform_id": platform_id,
        "source_campaign_id": source_id,
        "source_name": platform.get("name"),
        "raw_record": record,
        "candidates": candidates,
    }


def ingest_records(connection: sqlite3.Connection, records: Iterable[Any], platform_config: dict[str, Any]) -> dict[str, int]:
    initialize_database(connection)
    counts = {"campaigns": 0, "candidates": 0, "skipped": 0}
    for record in records:
        normalized = normalize_record(record, platform_config)
        if not normalized:
            counts["skipped"] += 1
            continue
        connection.execute(
            """INSERT OR REPLACE INTO campaigns
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (normalized["campaign_id"], normalized["name"], normalized["description"],
             normalized["start_at"], normalized["end_at"], normalized["timezone"],
             normalized["source_status"], normalized["platform_id"],
             normalized["source_campaign_id"], json.dumps(normalized["raw_record"], ensure_ascii=False)),
        )
        connection.execute(
            """INSERT OR REPLACE INTO campaign_sources
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (f"{normalized['platform_id']}:{normalized['source_campaign_id']}",
             normalized["campaign_id"], normalized["platform_id"], normalized["source_name"],
             None, normalized["source_status"], json.dumps(normalized["raw_record"], ensure_ascii=False)),
        )
        counts["campaigns"] += 1
        for candidate in normalized["candidates"]:
            connection.execute(
                """INSERT OR REPLACE INTO campaign_candidates
                VALUES (?, ?, ?, ?, ?, ?)""",
                (candidate["campaign_candidate_id"], candidate["campaign_id"],
                 candidate["original_name"], candidate["candidate_type"],
                 candidate["source_candidate_id"], json.dumps(candidate["raw_record"], ensure_ascii=False)),
            )
            counts["candidates"] += 1
    connection.commit()
    return counts

