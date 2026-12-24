"""One-time Turso schema and native FTS initialization."""

import os

import turso_serverless

from src.database.canonical import initialize_database
from src.rag.cloud_fts import initialize_cloud_fts


def main() -> None:
    url = os.getenv("TURSO_DATABASE_URL")
    token = os.getenv("TURSO_AUTH_TOKEN")
    if not url or not token:
        raise SystemExit("Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN first")
    connection = turso_serverless.connect(url, auth_token=token)
    try:
        initialize_database(connection)
        initialize_cloud_fts(connection)
        connection.commit()
        print("Turso schema and native FTS initialized")
    finally:
        connection.close()


if __name__ == "__main__":
    main()

