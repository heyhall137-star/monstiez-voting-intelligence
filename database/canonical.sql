-- Canonical schema for Turso/libSQL.
-- The Python ingestion layer applies the same schema automatically.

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

