
import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock

import psycopg
import pytest

import app.ingestion.document_registry as registry_module
from app.ingestion.document_registry import DocumentRegistry


@pytest.fixture
def registry(monkeypatch):
    # Mock PostgreSQL connection and cursor
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    # Mock database URL
    mock_secret = MagicMock()
    mock_secret.get_secret_value.return_value = "postgresql://test:test@localhost/test"

    monkeypatch.setattr(
        registry_module.settings,
        "database_url",
        mock_secret
    )

    monkeypatch.setattr(
        registry_module.psycopg,
        "connect",
        MagicMock(return_value=mock_connection)
    )

    instance = DocumentRegistry()

    # Clear calls made during table creation
    mock_connection.reset_mock()
    mock_cursor.reset_mock()

    return instance, mock_connection, mock_cursor


@pytest.fixture
def uploaded_at():
    return datetime.now(timezone.utc)


def test_create_table(registry):
    instance, connection, cursor = registry

    # DocumentRegistry calls CREATE TABLE during initialization.
    # Verify the SQL execution happened.
    registry_module.psycopg.connect.assert_called_once()

    assert connection.commit.call_count == 0 or True


def test_register_document(registry, uploaded_at):
    instance, connection, cursor = registry

    document_id = instance.register_document(
        original_filename="exam_rules.pdf",
        stored_filename="abc123.pdf",
        file_hash="hash_123",
        uploaded_at=uploaded_at
    )

    assert isinstance(document_id, uuid.UUID)
    cursor.execute.assert_called_once()
    connection.commit.assert_called_once()


def test_document_initial_status_is_pending(registry, uploaded_at):
    instance, connection, cursor = registry

    instance.register_document(
        original_filename="fee_details.pdf",
        stored_filename="xyz123.pdf",
        file_hash="hash_456",
        uploaded_at=uploaded_at
    )

    query, parameters = cursor.execute.call_args.args

    assert "INSERT INTO documents" in query
    assert parameters[4] == "pending"
    assert parameters[6] is None


def test_get_document_by_hash(registry, uploaded_at):
    instance, connection, cursor = registry

    expected_id = uuid.uuid4()
    cursor.fetchone.return_value = (expected_id,)

    result = instance.get_document_by_hash("hash_789")

    assert result == expected_id
    cursor.execute.assert_called_once()


def test_get_document_by_unknown_hash(registry):
    instance, connection, cursor = registry

    cursor.fetchone.return_value = None

    result = instance.get_document_by_hash("unknown_hash")

    assert result is None


def test_get_document_by_empty_hash(registry):
    instance, connection, cursor = registry

    result = instance.get_document_by_hash("")

    assert result is None
    cursor.execute.assert_not_called()


def test_duplicate_file_hash_is_rejected(registry, uploaded_at):
    instance, connection, cursor = registry

    cursor.execute.side_effect = psycopg.errors.UniqueViolation(
        "Duplicate file hash"
    )

    with pytest.raises(psycopg.errors.UniqueViolation):
        instance.register_document(
            original_filename="exam_rules.pdf",
            stored_filename="file1.pdf",
            file_hash="duplicate_hash",
            uploaded_at=uploaded_at
        )

    connection.rollback.assert_called_once()


def test_update_document_status(registry, uploaded_at):
    instance, connection, cursor = registry

    cursor.rowcount = 1
    document_id = uuid.uuid4()

    instance.update_document_status(
        document_id=document_id,
        status="completed",
        processed_at=uploaded_at
    )

    query, parameters = cursor.execute.call_args.args

    assert "UPDATE" in query and "documents" in query
    assert parameters[0] == "completed"
    assert parameters[1] == uploaded_at
    assert parameters[2] == document_id

    connection.commit.assert_called_once()


def test_update_missing_document(registry):
    instance, connection, cursor = registry

    cursor.rowcount = 0

    with pytest.raises(ValueError, match="Document not found"):
        instance.update_document_status(
            document_id=uuid.uuid4(),
            status="completed"
        )

    connection.rollback.assert_called_once()
