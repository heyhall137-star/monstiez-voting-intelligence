
import re
import sqlite3
from pathlib import Path

from src.rag.documents import load_json_documents


SOURCE_FILES = [
    "data/processed/muniverse/all_votes_records_20261216_172100.json",
    "data/raw/mubeat/details/2111_20261216_200516.json",
    "data/raw/mnet/vote_details_20261216_190407.json",
    "data/raw/higher_fan/event_details_20261216_183647.json",
]

DATABASE_PATH = "data/processed/rag/index.sqlite"


def build_index(
    source_files: list[str] = SOURCE_FILES,
    database_path: str = DATABASE_PATH
) -> int:
    db_path = Path(database_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TABLE IF EXISTS documents_fts")

        connection.execute("""
            CREATE VIRTUAL TABLE documents_fts
            USING fts5(
                content,
                context UNINDEXED,
                source_file UNINDEXED,
                json_path UNINDEXED
            )
        """)

        total = 0

        for source_file in source_files:
            documents = load_json_documents(source_file)

            rows = [
                (
                    doc["content"],
                    doc["context"],
                    doc["source_file"],
                    doc["json_path"]
                )
                for doc in documents
                if doc["content"].strip()
            ]

            connection.executemany("""
                INSERT INTO documents_fts
                (content, context, source_file, json_path)
                VALUES (?, ?, ?, ?)
            """, rows)

            total += len(rows)
            print(f"Indexed {len(rows)} documents: {source_file}")

    print(f"\nIndex created: {db_path}")
    print(f"Total indexed documents: {total}")

    return total


def search_documents(
    query: str,
    limit: int = 5,
    database_path: str = DATABASE_PATH
) -> list[dict]:

    terms = re.findall(r"[A-Za-z0-9가-힣]+", query)

    if not terms:
        return []

    and_query = " AND ".join(f'"{term}"' for term in terms)
    or_query = " OR ".join(f'"{term}"' for term in terms)

    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row

        def execute_search(match_query):
            return connection.execute("""
                SELECT
                    source_file,
                    json_path,
                    snippet(
                        documents_fts,
                        0,
                        '[',
                        ']',
                        ' ... ',
                        20
                    ) AS excerpt,
                    context,
                    bm25(documents_fts) AS relevance
                FROM documents_fts
                WHERE documents_fts MATCH ?
                ORDER BY relevance
                LIMIT ?
            """, (match_query, limit)).fetchall()

        results = execute_search(and_query)
        search_mode = "AND"

        if not results:
            results = execute_search(or_query)
            search_mode = "OR fallback"

    output = []

    for row in results:
        item = dict(row)
        item["search_mode"] = search_mode
        output.append(item)

    return output
