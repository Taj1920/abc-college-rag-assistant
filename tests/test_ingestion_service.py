
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, call

import pytest

import app.services.ingestion_service as service_module
from app.services.ingestion_service import IngestionService


@pytest.fixture
def ingestion_setup(monkeypatch):
    """Create IngestionService with mocked dependencies."""

    loader = MagicMock()
    cleaner = MagicMock()
    storage = MagicMock()
    chunker = MagicMock()
    embedder = MagicMock()
    vector_store = MagicMock()
    registry = MagicMock()

    embedder.embedding_model = MagicMock()

    monkeypatch.setattr(
        service_module, "DataLoader", lambda: loader
    )
    monkeypatch.setattr(
        service_module, "DocumentCleaner", lambda: cleaner
    )

    storage_factory = MagicMock(return_value=storage)
    monkeypatch.setattr(
        service_module, "DocumentStorage", storage_factory
    )

    monkeypatch.setattr(
        service_module, "DocumentChunker", lambda: chunker
    )
    monkeypatch.setattr(
        service_module, "TextEmbedder", lambda: embedder
    )
    monkeypatch.setattr(
        service_module, "DocumentRegistry", lambda: registry
    )
    monkeypatch.setattr(
        service_module,
        "VectorStore",
        lambda embedding: vector_store
    )

    service = IngestionService()

    return {
        "service": service,
        "loader": loader,
        "cleaner": cleaner,
        "storage": storage,
        "storage_factory": storage_factory,
        "chunker": chunker,
        "vector_store": vector_store,
        "registry": registry
    }


def test_ingest_file_success(ingestion_setup, tmp_path):
    """Test the complete successful ingestion workflow."""

    components = ingestion_setup

    service = components["service"]
    loader = components["loader"]
    cleaner = components["cleaner"]
    storage = components["storage"]
    storage_factory = components["storage_factory"]
    chunker = components["chunker"]
    vector_store = components["vector_store"]
    registry = components["registry"]

    document_id = uuid.uuid4()
    file_path = tmp_path / "exam_rules.pdf"

    documents = [MagicMock()]
    cleaned_documents = [MagicMock()]
    chunks = [MagicMock(), MagicMock()]

    loader.load_file.return_value = documents
    cleaner.clean_documents.return_value = cleaned_documents
    chunker.chunk_documents.return_value = chunks
    vector_store.add_documents.return_value = [
        "chunk_1", "chunk_2"
    ]

    result = service.ingest_file(
        file_path=file_path,
        document_id=document_id
    )

    # Verify loading
    loader.load_file.assert_called_once_with(file_path)

    # Verify cleaning
    cleaner.clean_documents.assert_called_once_with(documents)

    # Verify processed document storage
    storage.save_documents.assert_called_once_with(
        cleaned_documents
    )

    storage_factory.assert_called_with(
        file_path=Path(
            service_module.__file__
        ).resolve().parents[2]
        / "data"
        / "processed"
        / f"{document_id}.jsonl"
    )

    # Verify chunking
    chunker.chunk_documents.assert_called_once_with(
        cleaned_documents
    )

    # Verify Pinecone indexing
    vector_store.add_documents.assert_called_once_with(chunks)

    # Verify document status updates
    assert registry.update_document_status.call_args_list == [
        call(document_id=document_id, status="processing"),
        call(
            document_id=document_id,
            status="completed",
            processed_at=result["processed_at"]
        )
    ]

    # Verify response
    assert result["document_id"] == document_id
    assert result["documents_loaded"] == 1
    assert result["documents_cleaned"] == 1
    assert result["chunks_created"] == 2
    assert result["chunks_indexed"] == 2
    assert result["status"] == "completed"

    assert isinstance(result["processed_at"], datetime)
    assert result["processed_at"].tzinfo is not None


def test_ingest_file_no_documents(ingestion_setup, tmp_path):
    """Test failure when no content is extracted."""

    components = ingestion_setup

    service = components["service"]
    loader = components["loader"]
    cleaner = components["cleaner"]
    registry = components["registry"]

    document_id = uuid.uuid4()
    file_path = tmp_path / "empty.pdf"

    loader.load_file.return_value = []

    with pytest.raises(
        ValueError,
        match="No content extracted"
    ):
        service.ingest_file(file_path, document_id)

    cleaner.clean_documents.assert_not_called()

    assert registry.update_document_status.call_args_list == [
        call(document_id=document_id, status="processing"),
        call(document_id=document_id, status="failed")
    ]


def test_ingest_file_no_chunks(ingestion_setup, tmp_path):
    """Test failure when chunking produces no chunks."""

    components = ingestion_setup

    service = components["service"]
    loader = components["loader"]
    cleaner = components["cleaner"]
    chunker = components["chunker"]
    vector_store = components["vector_store"]
    registry = components["registry"]

    document_id = uuid.uuid4()
    file_path = tmp_path / "exam_rules.pdf"

    loader.load_file.return_value = [MagicMock()]
    cleaner.clean_documents.return_value = [MagicMock()]
    chunker.chunk_documents.return_value = []

    with pytest.raises(
        ValueError,
        match="No chunks created"
    ):
        service.ingest_file(file_path, document_id)

    vector_store.add_documents.assert_not_called()

    assert registry.update_document_status.call_args_list == [
        call(document_id=document_id, status="processing"),
        call(document_id=document_id, status="failed")
    ]


def test_ingest_file_indexing_failure(ingestion_setup, tmp_path):
    """Test failure handling when vector indexing fails."""

    components = ingestion_setup

    service = components["service"]
    loader = components["loader"]
    cleaner = components["cleaner"]
    chunker = components["chunker"]
    vector_store = components["vector_store"]
    registry = components["registry"]

    document_id = uuid.uuid4()
    file_path = tmp_path / "exam_rules.pdf"

    loader.load_file.return_value = [MagicMock()]
    cleaner.clean_documents.return_value = [MagicMock()]
    chunker.chunk_documents.return_value = [MagicMock()]

    vector_store.add_documents.side_effect = RuntimeError(
        "Pinecone indexing failed"
    )

    with pytest.raises(
        RuntimeError,
        match="Pinecone indexing failed"
    ):
        service.ingest_file(file_path, document_id)

    assert registry.update_document_status.call_args_list == [
        call(document_id=document_id, status="processing"),
        call(document_id=document_id, status="failed")
    ]
