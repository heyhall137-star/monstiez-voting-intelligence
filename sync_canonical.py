"""Upload collected JSON records directly into Turso."""

import argparse
import os

import turso_serverless

from src.collectors.registry import load_platform_config
from src.database.build import records_from_json
from src.database.canonical import ingest_records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True)
    parser.add_argument("--input", nargs="+", required=True)
    parser.add_argument("--records-path", default="$")
    args = parser.parse_args()
    url = os.getenv("TURSO_DATABASE_URL")
    token = os.getenv("TURSO_AUTH_TOKEN")
    if not url or not token:
        raise SystemExit("Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN first")
    config = load_platform_config(args.platform)
    connection = turso_serverless.connect(url, auth_token=token)
    try:
        for input_file in args.input:
            result = ingest_records(
                connection,
                records_from_json(input_file, args.records_path),
                config,
            )
            print(input_file, result)
    finally:
        connection.close()


if __name__ == "__main__":
    main()

