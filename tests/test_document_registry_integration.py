
import uuid
from datetime import datetime, timezone

import pytest

from app.ingestion.document_registry import DocumentRegistry


@pytest.mark.integration
def test_document_registry_workflow():
    registry = DocumentRegistry()

    # Generate unique test data
    unique_id = uuid.uuid4().hex
    file_hash = unique_id + "a" * (64 - len(unique_id))

    uploaded_at = datetime.now(timezone.utc)

    document_id = None

    try:
        # 1. Register document
        document_id = registry.register_document(
            original_filename="integration_test.pdf",
            stored_filename=f"{unique_id}.pdf",
            file_hash=file_hash,
            uploaded_at=uploaded_at
        )

        assert isinstance(document_id, uuid.UUID)

        # 2. Retrieve document using file hash
        existing_id = registry.get_document_by_hash(file_hash)

        assert existing_id == document_id

        # 3. Update status to processing
        registry.update_document_status(
            document_id=document_id,
            status="processing"
        )

        # 4. Update status to completed
        processed_at = datetime.now(timezone.utc)

        registry.update_document_status(
            document_id=document_id,
            status="completed",
            processed_at=processed_at
        )

        # 5. Verify values directly from PostgreSQL
        conn = registry.get_db_connection()

        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT status, uploaded_at, processed_at
                    FROM documents
                    WHERE document_id = %s
                    """,
                    (document_id,)
                )

                result = cursor.fetchone()

            assert result is not None
            assert result[0] == "completed"
            assert result[1] is not None
            assert result[2] is not None

        finally:
            conn.close()

    finally:
        # 6. Clean up test record
        if document_id is not None:
            conn = registry.get_db_connection()

            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM documents WHERE document_id = %s",
                        (document_id,)
                    )
                conn.commit()

            finally:
                conn.close()
