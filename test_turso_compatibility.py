import os
import uuid

import pytest

from src.rag.cloud_fts import document_id, initialize_cloud_fts, search_cloud_documents, upsert_documents


@pytest.mark.skipif(
    not os.getenv("TURSO_DATABASE_URL") or not os.getenv("TURSO_AUTH_TOKEN"),
    reason="Turso credentials are required for the remote compatibility test",
)
def test_turso_native_fts_round_trip():
    import turso_serverless

    connection = turso_serverless.connect(
        os.environ["TURSO_DATABASE_URL"],
        auth_token=os.environ["TURSO_AUTH_TOKEN"],
    )
    source_path = f"compatibility-{uuid.uuid4()}"
    try:
        initialize_cloud_fts(connection)
        changed = upsert_documents(connection, [{
            "campaign_id": "compatibility-test",
            "content": "Turso compatibility voting document",
            "context": "automated test",
            "source_file": "test",
            "json_path": source_path,
        }])
        assert changed in (0, 1)
        assert search_cloud_documents(connection, "compatibility", 5)
    finally:
        connection.execute(
            "DELETE FROM search_documents WHERE document_id = ?",
            (document_id({"source_file": "test", "json_path": source_path}),),
        )
        connection.commit()
        connection.close()

