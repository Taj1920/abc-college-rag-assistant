
import pytest
from unittest.mock import MagicMock, patch

from langchain_core.documents import Document

from app.services.retrieval_service import RetrievalService


@pytest.fixture
def sample_documents():
    return [
        Document(
            page_content="Examination fee is Rs. 2000.",
            metadata={"source": "examination.pdf"}
        ),
        Document(
            page_content="ABC College offers B.Tech and MBA.",
            metadata={"source": "courses.pdf"}
        )
    ]


@pytest.fixture
def retrieval_service():
    with (
        patch("app.services.retrieval_service.Retriever") as mock_retriever,
        patch("app.services.retrieval_service.Reranker") as mock_reranker
    ):
        service = RetrievalService()

        yield service, mock_retriever, mock_reranker


def test_retrieve_relevant_documents_success(
    retrieval_service,
    sample_documents
):
    service, mock_retriever, mock_reranker = retrieval_service

    reranked_documents = [
        (sample_documents[0], 0.95),
        (sample_documents[1], 0.80)
    ]

    service.retriever.retrieve.return_value = sample_documents
    service.reranker.re_rank.return_value = reranked_documents

    result = service.retrieve_relevant_documents(
        users_query="What is the examination fee?",
        retrieve_k=10,
        rerank_k=2
    )

    assert result == reranked_documents

    service.retriever.retrieve.assert_called_once_with(
        "What is the examination fee?",
        k=10
    )

    service.reranker.re_rank.assert_called_once_with(
        "What is the examination fee?",
        sample_documents,
        k=2
    )


def test_no_documents_retrieved(retrieval_service):
    service, _, mock_reranker = retrieval_service

    service.retriever.retrieve.return_value = []

    result = service.retrieve_relevant_documents(
        users_query="What is the library fee?"
    )

    assert result == []
    mock_reranker.return_value.re_rank.assert_not_called()


@pytest.mark.parametrize(
    "query",
    ["", " ", None]
)
def test_empty_query_raises_error(retrieval_service, query):
    service, _, _ = retrieval_service

    with pytest.raises(ValueError, match="User query"):
        service.retrieve_relevant_documents(query)


@pytest.mark.parametrize(
    "retrieve_k",
    [0, -1]
)
def test_invalid_retrieve_k(retrieval_service, retrieve_k):
    service, _, _ = retrieval_service

    with pytest.raises(ValueError, match="retrieve_k"):
        service.retrieve_relevant_documents(
            users_query="Test query",
            retrieve_k=retrieve_k
        )


@pytest.mark.parametrize(
    "rerank_k",
    [0, -1]
)
def test_invalid_rerank_k(retrieval_service, rerank_k):
    service, _, _ = retrieval_service

    with pytest.raises(ValueError, match="rerank_k"):
        service.retrieve_relevant_documents(
            users_query="Test query",
            rerank_k=rerank_k
        )


def test_retriever_failure_propagates(retrieval_service):
    service, _, _ = retrieval_service

    service.retriever.retrieve.side_effect = RuntimeError(
        "Retriever failed"
    )

    with pytest.raises(RuntimeError, match="Retriever failed"):
        service.retrieve_relevant_documents("Test query")


def test_reranker_failure_propagates(
    retrieval_service,
    sample_documents
):
    service, _, _ = retrieval_service

    service.retriever.retrieve.return_value = sample_documents

    service.reranker.re_rank.side_effect = RuntimeError(
        "Reranker failed"
    )

    with pytest.raises(RuntimeError, match="Reranker failed"):
        service.retrieve_relevant_documents("Test query")
