# Turso setup

Turso is the cloud database for the API. It uses the same SQLite-compatible
schema as local development, so collectors and canonical ingestion remain
unchanged.

## Create the database

Install the [Turso CLI](https://docs.turso.tech/cli/installation), authenticate,
and create a database:

```bash
turso auth login
turso db create monstiez-voting --tursodb
turso db tokens create monstiez-voting
```

Save the returned URL and token. Do not commit the token.

The first workflow run performs the one-time schema and Turso-native FTS
initialization automatically. It can also be run explicitly by GitHub Actions
using the `workflow_dispatch` button; no Windows command is required.

## Upload collected data

In the project virtual environment:

```powershell
$env:TURSO_DATABASE_URL="libsql://your-database.turso.io"
$env:TURSO_AUTH_TOKEN="your-token"
.\.venv\Scripts\python.exe sync_canonical.py `
  --platform mnet `
  --input data\raw\mnet\vote_tab_<timestamp>.json `
  --records-path '$.content'
```

Run the command again for later collection snapshots. Ingestion is idempotent
for the same source campaign and candidate identifiers.

## Configure Vercel

Add these variables to the Vercel project for Preview and Production:

```text
TURSO_DATABASE_URL
TURSO_AUTH_TOKEN
```

The deployed `/api/search` function uses Turso automatically when these values
exist. Without them, it falls back to local SQLite and safely returns
`data_available: false` when no local database is bundled.

