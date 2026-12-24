"""Scheduled collector -> canonical Turso -> native FTS refresh."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import turso_serverless

from src.collectors.http_client import APIClient
from src.collectors.pagination import collect_paginated, get_value
from src.collectors.registry import list_platforms, load_platform_config
from src.collectors.workflow import discover_campaigns
from src.database.canonical import initialize_database, ingest_records, normalize_record
from src.rag.cloud_fts import upsert_documents
from src.rag.documents import flatten_scalars


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("cloud_refresh")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def collect_platform(config: dict) -> tuple[list[dict], int]:
    missing = []
    authentication = config.get("authentication", {})
    if authentication.get("type") == "api_key" and not os.getenv(authentication.get("key_env", "")):
        missing.append(authentication.get("key_env"))
    for value in config.get("defaults", {}).get("headers", {}).values():
        if isinstance(value, str) and value.startswith("{{") and value.endswith("}}"):
            env_name = value[2:-2]
            if not os.getenv(env_name):
                missing.append(env_name)
    if missing:
        raise RuntimeError(f"missing platform credentials: {', '.join(sorted(set(missing)))}")
    workflows = config.get("workflows", {})
    workflow = next(iter(workflows.values()), {})
    endpoint = workflow.get("list_endpoint")
    if not endpoint:
        logger.warning("Skipping %s: no list_endpoint configured", config["platform"].get("id"))
        return [], 0
    client = APIClient(config)
    if workflow.get("identifiers"):
        discovery = discover_campaigns(client, workflow)
        return [item["raw_card"] for item in discovery["discovered"]], len(discovery.get("raw_pages", []))
    collection = collect_paginated(client, endpoint)
    records = [record for record in collection.get("records", []) if isinstance(record, dict)]
    for filter_config in workflow.get("filters", []):
        filtered = []
        for record in records:
            try:
                value = get_value(record, filter_config["field"])
            except (KeyError, TypeError):
                continue
            operator = filter_config.get("operator", "equals")
            expected = filter_config.get("value")
            if operator == "equals" and value == expected:
                filtered.append(record)
            elif operator == "not_equals" and value != expected:
                filtered.append(record)
        records = filtered
    return records, len(collection.get("raw_pages", []))


def matching_evidence_files() -> list[Path]:
    return list(Path("data/processed/candidate_matching").glob("*.json"))


def upsert_matching_evidence(connection) -> int:
    count = 0
    for path in matching_evidence_files():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            logger.warning("Ignoring malformed evidence file: %s", path)
            continue
        items = payload if isinstance(payload, list) else [payload]
        for item in items:
            if not isinstance(item, dict):
                continue
            serialized = json.dumps(item, ensure_ascii=False, sort_keys=True)
            evidence_id = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
            connection.execute(
                """INSERT INTO matching_evidence
                (evidence_id, campaign_id, candidate_id, evidence_type, evidence_json, observed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(evidence_id) DO UPDATE SET evidence_json=excluded.evidence_json""",
                (evidence_id, item.get("campaign_id"), item.get("candidate_id"),
                 item.get("evidence_type", path.stem), serialized, utc_now()),
            )
            count += 1
    connection.commit()
    return count


def run() -> None:
    url = os.getenv("TURSO_DATABASE_URL")
    token = os.getenv("TURSO_AUTH_TOKEN")
    if not url or not token:
        raise RuntimeError("TURSO_DATABASE_URL and TURSO_AUTH_TOKEN are required")
    run_id = str(uuid.uuid4())
    started = utc_now()
    connection = turso_serverless.connect(url, auth_token=token)
    initialize_database(connection)
    connection.execute(
        "INSERT INTO pipeline_runs (run_id, started_at, status) VALUES (?, ?, ?)",
        (run_id, started, "running"),
    )
    connection.commit()
    campaigns = candidates = documents = 0
    failures = []
    try:
        for platform_id in list_platforms():
            config = load_platform_config(platform_id)
            if not config.get("platform", {}).get("enabled", True):
                continue
            try:
                records, pages = collect_platform(config)
                logger.info("%s: %d records across %d pages", platform_id, len(records), pages)
                counts = ingest_records(connection, records, config)
                campaigns += counts["campaigns"]
                candidates += counts["candidates"]
                docs = []
                for record in records:
                    normalized = normalize_record(record, config)
                    if not normalized:
                        continue
                    docs.append({
                        "campaign_id": normalized["campaign_id"],
                        "content": "\n".join(flatten_scalars(record)),
                        "context": platform_id,
                        "source_file": platform_id,
                        "json_path": normalized["source_campaign_id"],
                    })
                documents += upsert_documents(connection, docs)
            except Exception:
                logger.exception("Collection failed for platform %s", platform_id)
                failures.append(platform_id)
        evidence = upsert_matching_evidence(connection)
        status = "partial" if failures else "success"
        error = f"platform refresh failures: {', '.join(failures)}" if failures else None
        connection.execute(
            """UPDATE pipeline_runs SET finished_at=?, status=?, campaigns_seen=?,
               candidates_seen=?, documents_changed=?, error=? WHERE run_id=?""",
            (utc_now(), status, campaigns, candidates, documents, error, run_id),
        )
        connection.commit()
        logger.info("refresh complete: status=%s campaigns=%d candidates=%d documents=%d evidence=%d",
                    status, campaigns, candidates, documents, evidence)
    except Exception as error:
        connection.execute(
            "UPDATE pipeline_runs SET finished_at=?, status=?, error=? WHERE run_id=?",
            (utc_now(), "failed", str(error), run_id),
        )
        connection.commit()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    run()

