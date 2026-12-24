"""CLI for preparing the read-only database used by /api/search."""

import argparse

from src.collectors.registry import load_platform_config
from src.database.build import build_database


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True)
    parser.add_argument("--input", nargs="+", required=True)
    parser.add_argument("--records-path", default="$")
    parser.add_argument("--output", default="data/processed/canonical.sqlite")
    args = parser.parse_args()
    result = build_database(
        args.input,
        load_platform_config(args.platform),
        args.output,
        args.records_path,
    )
    print(result)


if __name__ == "__main__":
    main()

