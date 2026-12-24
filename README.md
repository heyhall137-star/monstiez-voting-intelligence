# monstiez-voting-intelligence
monstiez-voting-intelligence

## Structured search API

The repository now includes a dependency-free Vercel Python function at
`GET /api/search`. It searches the prepared canonical SQLite database; it does
not collect from source platforms during a request.

Examples:

```text
/api/search?q=BABYMONSTER
/api/search?q=BABYMONSTER&status=ongoing
/api/search?q=Music%20Core&limit=20&offset=0
```

Supported status values are `ongoing`, `upcoming`, and `ended`. Status is
calculated from `start_at` and `end_at` in UTC. Naive timestamps are treated as
UTC, and malformed or missing timestamps produce a null computed status.

For cloud deployment, set `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`; the API
uses Turso automatically. For local development, set `VOTE_DATABASE_PATH` or
use the default `data/processed/canonical.sqlite`. If neither database is
available, the endpoint returns an empty result with `data_available: false`.

Canonical records can be created with `src.database.canonical.ingest_records`.
Platform-specific source paths belong in `config/platforms/*.json`, while the
API reads only canonical campaign and candidate tables. Raw source records and
original campaign/candidate identifiers are retained in SQLite.

To build a local snapshot from collected JSON:

```bash
python build_canonical.py --platform mnet \
  --input data/raw/mnet/vote_tab_<timestamp>.json \
  --records-path '$.content' \
  --output data/processed/canonical.sqlite
```

The API is read-only. Turso is the recommended production store because the
existing SQLite schema can be used without converting to a different database.
See [docs/turso-setup.md](docs/turso-setup.md) for database creation, data
sync, and Vercel environment configuration.

### Free Turso setup

Create a Turso account and database, then create a database token. Turso's
Python remote driver uses HTTP and does not require a native SQLite extension:

```bash
turso db create monstiez-voting --tursodb
turso db tokens create monstiez-voting
```

Set `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN` in the terminal, Vercel project
environment, or a local `.env` file. Then upload collected data directly:

```bash
python sync_canonical.py --platform mnet \
  --input data/raw/mnet/vote_tab_<timestamp>.json \
  --records-path '$.content'
```

Never commit the token. The API only needs read access in production; use a
separate write-capable token for the sync command.

### Local development

Install Python 3.11+ and the project requirements, then run the tests with:

```bash
python -m pytest -q
```

The current repository contains several exploratory collector scripts that
require network access or collected files. The API tests use temporary SQLite
databases and do not require network access.

