import json
import sqlite3
import json

from src.collectors.registry import load_platform_config
from src.database.canonical import ingest_records
from src.database.build import build_database


def test_config_driven_ingestion_preserves_source_ids():
    config = load_platform_config("mnet")
    record = {
        "id": "campaign-1", "title": "Music Core", "startAt": "2025-01-01T00:00:00Z",
        "endAt": "2025-02-01T00:00:00Z",
        "items": [{"id": "candidate-1", "title": "BABYMONSTER"}],
    }
    with sqlite3.connect(":memory:") as db:
        counts = ingest_records(db, [record, None], config)
        row = db.execute("SELECT campaign_id, source_campaign_id FROM campaigns").fetchone()
        candidate = db.execute("SELECT source_candidate_id FROM campaign_candidates").fetchone()
    assert counts == {"campaigns": 1, "candidates": 1, "skipped": 1}
    assert row == ("mnet:campaign-1", "campaign-1")
    assert candidate == ("candidate-1",)


def test_duplicate_source_records_are_idempotent():
    config = load_platform_config("mnet")
    record = {"id": "same", "title": "Vote", "items": []}
    with sqlite3.connect(":memory:") as db:
        counts = ingest_records(db, [record, record], config)
        total = db.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
    assert counts["campaigns"] == 2
    assert total == 1


def test_build_database_reads_configured_json_path(tmp_path):
    config = load_platform_config("mnet")
    source = tmp_path / "pages.json"
    source.write_text(json.dumps({"content": [{"id": "c1", "title": "Vote", "items": []}]}), encoding="utf-8")
    output = tmp_path / "canonical.sqlite"
    result = build_database([source], config, output, "$.content")
    assert result["campaigns"] == 1

