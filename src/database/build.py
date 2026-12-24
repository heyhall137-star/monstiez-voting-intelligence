"""Build a canonical SQLite snapshot from collected JSON records."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from src.collectors.pagination import get_value
from src.database.canonical import ingest_records


def records_from_json(file_path: str | Path, records_path: str = "$") -> list[Any]:
    """Read records using a caller-supplied JSON path; never assumes a platform."""
    with Path(file_path).open("r", encoding="utf-8") as source:
        payload = json.load(source)
    if isinstance(payload, list):
        if records_path == "$":
            return payload
        records = []
        for page in payload:
            if isinstance(page, dict):
                try:
                    value = get_value(page, records_path)
                except (KeyError, TypeError):
                    continue
                if isinstance(value, list):
                    records.extend(value)
        return records
    value = get_value(payload, records_path)
    return value if isinstance(value, list) else []


def build_database(
    input_files: Iterable[str | Path],
    platform_config: dict[str, Any],
    output_path: str | Path,
    records_path: str = "$",
) -> dict[str, int]:
    totals = {"campaigns": 0, "candidates": 0, "skipped": 0}
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(output) as connection:
        for input_file in input_files:
            try:
                records = records_from_json(input_file, records_path)
            except (OSError, ValueError, json.JSONDecodeError):
                totals["skipped"] += 1
                continue
            counts = ingest_records(connection, records, platform_config)
            for key, value in counts.items():
                totals[key] += value
    return totals

