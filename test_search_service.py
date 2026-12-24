import sqlite3
from datetime import datetime, timezone

from src.api.search import campaign_status, search_campaigns


def make_db(path):
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE campaigns (
                campaign_id TEXT PRIMARY KEY, name TEXT, description TEXT,
                start_at TEXT, end_at TEXT, timezone TEXT,
                platform_id TEXT, source_campaign_id TEXT
            );
            CREATE TABLE campaign_candidates (
                campaign_candidate_id TEXT PRIMARY KEY, campaign_id TEXT,
                original_name TEXT
            );
        """)
        db.execute("INSERT INTO campaigns VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   ("c1", "Music Core Weekly Vote", "", "2020-01-01T00:00:00Z", "2099-01-01T00:00:00Z", "UTC", "p1", "source-1"))
        db.execute("INSERT INTO campaign_candidates VALUES (?, ?, ?)", ("cc1", "c1", "BABYMONSTER"))


def test_status_policy():
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    assert campaign_status("2025-02-01T00:00:00Z", None, now) == "upcoming"
    assert campaign_status("2024-01-01T00:00:00Z", "2024-02-01T00:00:00Z", now) == "ended"
    assert campaign_status("2024-01-01T00:00:00Z", "2026-02-01T00:00:00Z", now) == "ongoing"


def test_searches_campaigns_and_candidates(tmp_path):
    path = tmp_path / "canonical.sqlite"
    make_db(path)
    result = search_campaigns("BABYMONSTER", database_path=path)
    assert result["data_available"] is True
    assert result["results"][0]["source_campaign_id"] == "source-1"
    assert result["results"][0]["candidates"][0]["original_name"] == "BABYMONSTER"


def test_pagination_is_applied_after_status_filter(tmp_path):
    path = tmp_path / "canonical.sqlite"
    make_db(path)
    result = search_campaigns("Music", status="ongoing", limit=1, offset=0, database_path=path,
                             now=datetime(2025, 1, 1, tzinfo=timezone.utc))
    assert result["total"] == 1
    assert len(result["results"]) == 1


def test_empty_and_missing_database_are_safe(tmp_path):
    assert search_campaigns("Music Core", database_path=tmp_path / "missing.sqlite")["results"] == []
    assert search_campaigns("", database_path=tmp_path / "missing.sqlite")["total"] == 0

