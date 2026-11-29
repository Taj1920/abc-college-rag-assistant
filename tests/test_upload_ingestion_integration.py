
import hashlib
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pinecone import Pinecone

import app.main as main_module
from app.core.config import settings
from app.ingestion.document_registry import DocumentRegistry
from app.services.ingestion_service import IngestionService


# --------------------------------------------------
# Project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SAMPLE_PDF = (
    PROJECT_ROOT
    / "tests"
    / "test_data"
    / "sample_college_document.pdf"
)


@pytest.mark.integration
def test_upload_ingestion_and_retrieval(monkeypatch):
    """
    Integration test:

    Upload API
        -> Supabase registration
        -> Background ingestion
        -> Document loading
        -> Cleaning
        -> Chunking
        -> Embedding
        -> Pinecone indexing
        -> Similarity search
    """

    assert SAMPLE_PDF.exists(), "Sample PDF not found!"

    # Read sample PDF
    file_content = SAMPLE_PDF.read_bytes()
    file_hash = hashlib.sha256(file_content).hexdigest()

    # Create an isolated Pinecone index for this test
    test_index_name = f"smartcampus-it-{uuid.uuid4().hex[:8]}"

    monkeypatch.setattr(
        settings,
        "pinecone_index_name",
        test_index_name
    )

    registry = DocumentRegistry()

    pc = Pinecone(
        api_key=settings.pinecone_api_key.get_secret_value()
    )

    client = TestClient(main_module.app)

    document_id = None
    stored_filename = None

    try:
        # --------------------------------------------------
        # 1. Check for existing document
        # --------------------------------------------------

        existing_document_id = registry.get_document_by_hash(file_hash)

        assert existing_document_id is None, (
            "Sample PDF is already registered in Supabase. "
            "Use a fresh test PDF or remove the previous test record."
        )

        # --------------------------------------------------
        # 2. Initialize real ingestion service
        # --------------------------------------------------

        ingestion_service = IngestionService()

        # Override FastAPI dependencies
        main_module.app.dependency_overrides[
            main_module.get_document_registry
        ] = lambda: registry

        main_module.app.dependency_overrides[
            main_module.get_ingestion_service
        ] = lambda: ingestion_service

        # --------------------------------------------------
        # 3. Upload document through API
        # --------------------------------------------------

        response = client.post(
            "/api/v1/documents/upload",
            files={
                "uploaded_file": (
                    SAMPLE_PDF.name,
                    file_content,
                    "application/pdf"
                )
            }
        )

        assert response.status_code == 202, response.text

        response_data = response.json()

        document_id = uuid.UUID(response_data["document_id"])
        stored_filename = response_data["stored_filename"]

        assert response_data["filename"] == SAMPLE_PDF.name
        assert response_data["status"] == "pending"

        # --------------------------------------------------
        # 4. Verify Supabase document registration
        # --------------------------------------------------

        with registry.get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        original_filename,
                        stored_filename,
                        file_hash,
                        status,
                        uploaded_at,
                        processed_at
                    FROM documents
                    WHERE document_id = %s
                    """,
                    (document_id,)
                )

                record = cursor.fetchone()

        assert record is not None

        assert record[0] == SAMPLE_PDF.name
        assert record[1] == stored_filename
        assert record[2] == file_hash
        assert record[3] == "completed"
        assert record[4] is not None
        assert record[5] is not None

        # --------------------------------------------------
        # 5. Verify uploaded raw file
        # --------------------------------------------------

        uploaded_file = (
            PROJECT_ROOT
            / "data"
            / "raw"
            / stored_filename
        )

        assert uploaded_file.exists()

        # --------------------------------------------------
        # 6. Verify processed document
        # --------------------------------------------------

        processed_file = (
            PROJECT_ROOT
            / "data"
            / "processed"
            / f"{document_id}.jsonl"
        )

        assert processed_file.exists()

        # --------------------------------------------------
        # 7. Verify Pinecone retrieval
        # --------------------------------------------------

        vector_store = ingestion_service.vector_store.pinecone_store

        results = vector_store.similarity_search(
            query="admission fee and confirmation",
            k=10
        )

        assert len(results) > 0, "No documents retrieved from Pinecone."

        retrieved_text = " ".join(
            document.page_content
            for document in results
        ).lower()

        # Verify that relevant admission information was retrieved
        assert "admission fee and confirmation" in retrieved_text, (
            "Admission fee section was not retrieved.\n"
            f"Retrieved chunks:\n{retrieved_text}"
        )

        assert "payment should be made" in retrieved_text, (
            "Payment information was not retrieved.\n"
            f"Retrieved chunks:\n{retrieved_text}"
        )
    finally:

        # --------------------------------------------------
        # 8. Clean up Supabase record
        # --------------------------------------------------

        try:
            with registry.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT document_id, stored_filename
                        FROM documents
                        WHERE file_hash = %s
                        """,
                        (file_hash,)
                    )

                    record = cursor.fetchone()

                    if record:
                        document_id, stored_filename = record

                        cursor.execute(
                            """
                            DELETE FROM documents
                            WHERE document_id = %s
                            """,
                            (document_id,)
                        )

        finally:

            # --------------------------------------------------
            # 9. Clean up uploaded and processed files
            # --------------------------------------------------

            if stored_filename:
                raw_file = (
                    PROJECT_ROOT
                    / "data"
                    / "raw"
                    / stored_filename
                )

                raw_file.unlink(missing_ok=True)

            if document_id:
                processed_file = (
                    PROJECT_ROOT
                    / "data"
                    / "processed"
                    / f"{document_id}.jsonl"
                )

                processed_file.unlink(missing_ok=True)

            # --------------------------------------------------
            # 10. Delete Pinecone test index
            # --------------------------------------------------

            try:
                if pc.has_index(test_index_name):
                    pc.delete_index(test_index_name)

            finally:
                main_module.app.dependency_overrides.clear()
                client.close()
