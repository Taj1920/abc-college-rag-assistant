
import uuid
from unittest.mock import MagicMock

import app.main as main_module
from fastapi.testclient import TestClient


def setup_upload_test(monkeypatch, tmp_path, existing_document_id=None):
    """Configure mocked dependencies for upload API tests."""

    document_id = uuid.uuid4()

    mock_registry = MagicMock()
    mock_registry.get_document_by_hash.return_value = existing_document_id
    mock_registry.register_document.return_value = document_id

    mock_ingestion_service = MagicMock()

    main_module.app.dependency_overrides[
        main_module.get_document_registry
    ] = lambda: mock_registry

    main_module.app.dependency_overrides[
        main_module.get_ingestion_service
    ] = lambda: mock_ingestion_service

    monkeypatch.setattr(main_module, "ROOT", tmp_path)

    return document_id, mock_registry, mock_ingestion_service


def test_upload_document_success(monkeypatch, tmp_path):
    """Test successful PDF upload and ingestion scheduling."""

    document_id, mock_registry, mock_ingestion_service = (
        setup_upload_test(monkeypatch, tmp_path)
    )

    try:
        client = TestClient(main_module.app)

        response = client.post(
            "/api/v1/documents/upload",
            files={
                "uploaded_file": (
                    "exam_rules.pdf",
                    b"Sample examination rules for ABC College",
                    "application/pdf"
                )
            }
        )

        assert response.status_code == 202

        response_data = response.json()

        assert response_data["document_id"] == str(document_id)
        assert response_data["filename"] == "exam_rules.pdf"
        assert response_data["status"] == "pending"

        mock_registry.get_document_by_hash.assert_called_once()
        mock_registry.register_document.assert_called_once()
        mock_ingestion_service.ingest_file.assert_called_once()

        uploaded_path, registered_id = (
            mock_ingestion_service.ingest_file.call_args.args
        )

        assert uploaded_path.exists()
        assert registered_id == document_id

    finally:
        main_module.app.dependency_overrides.clear()


def test_upload_duplicate_document(monkeypatch, tmp_path):
    """Test that duplicate documents are rejected."""

    existing_document_id = uuid.uuid4()

    _, mock_registry, mock_ingestion_service = (
        setup_upload_test(
            monkeypatch,
            tmp_path,
            existing_document_id=existing_document_id
        )
    )

    try:
        client = TestClient(main_module.app)

        response = client.post(
            "/api/v1/documents/upload",
            files={
                "uploaded_file": (
                    "exam_rules.pdf",
                    b"Sample examination rules for ABC College",
                    "application/pdf"
                )
            }
        )

        assert response.status_code == 409

        response_data = response.json()

        assert response_data["detail"]["document_id"] == str(
            existing_document_id
        )

        mock_registry.get_document_by_hash.assert_called_once()
        mock_registry.register_document.assert_not_called()
        mock_ingestion_service.ingest_file.assert_not_called()

    finally:
        main_module.app.dependency_overrides.clear()


def test_upload_unsupported_file(monkeypatch, tmp_path):
    """Test that unsupported file extensions are rejected."""

    _, mock_registry, mock_ingestion_service = (
        setup_upload_test(monkeypatch, tmp_path)
    )

    try:
        client = TestClient(main_module.app)

        response = client.post(
            "/api/v1/documents/upload",
            files={
                "uploaded_file": (
                    "malicious.exe",
                    b"Sample executable content",
                    "application/octet-stream"
                )
            }
        )

        assert response.status_code == 415

        mock_registry.get_document_by_hash.assert_not_called()
        mock_registry.register_document.assert_not_called()
        mock_ingestion_service.ingest_file.assert_not_called()

    finally:
        main_module.app.dependency_overrides.clear()


def test_upload_empty_file(monkeypatch, tmp_path):
    """Test that empty files are rejected."""

    _, mock_registry, mock_ingestion_service = (
        setup_upload_test(monkeypatch, tmp_path)
    )

    try:
        client = TestClient(main_module.app)

        response = client.post(
            "/api/v1/documents/upload",
            files={
                "uploaded_file": (
                    "empty.pdf",
                    b"",
                    "application/pdf"
                )
            }
        )

        assert response.status_code == 400

        mock_registry.get_document_by_hash.assert_not_called()
        mock_registry.register_document.assert_not_called()
        mock_ingestion_service.ingest_file.assert_not_called()

    finally:
        main_module.app.dependency_overrides.clear()
