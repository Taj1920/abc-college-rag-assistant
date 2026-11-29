
import pytest
from unittest.mock import patch

from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from app.services.rag_service import RAGService


@pytest.fixture
def sample_documents():
    return [
        Document(
            page_content=(
                "The examination fee for academic year 2026-2027 "
                "is Rs. 2000."
            ),
            metadata={"source": "examination.pdf"}
        ),
        Document(
            page_content=(
                "Students must pay the examination fee "
                "before the examination."
            ),
            metadata={"source": "examination.pdf"}
        ),
        Document(
            page_content="ABC College offers B.Tech and MBA courses.",
            metadata={"source": "courses.pdf"}
        )
    ]


@pytest.fixture
def rag_service():
    with (
        patch("app.services.rag_service.RetrievalService") as mock_retrieval,
        patch("app.services.rag_service.ChatOpenAI") as mock_llm
    ):
        service = RAGService()

        yield service, mock_retrieval, mock_llm


def test_build_prompt_success(rag_service, sample_documents):
    service, _, _ = rag_service

    question = "What is the examination fee?"

    prompt = service.build_prompt(
        documents=sample_documents,
        question=question
    )

    prompt_text = prompt.to_string()

    assert question in prompt_text
    assert "Rs. 2000" in prompt_text
    assert "examination.pdf" not in prompt_text or "Rs. 2000" in prompt_text


@pytest.mark.parametrize(
    "question",
    ["", " ", None]
)
def test_build_prompt_empty_question(
    rag_service,
    sample_documents,
    question
):
    service, _, _ = rag_service

    with pytest.raises(ValueError, match="Question cannot be empty"):
        service.build_prompt(sample_documents, question)


def test_build_prompt_without_documents(rag_service):
    service, _, _ = rag_service

    with pytest.raises(ValueError, match="Documents cannot be empty"):
        service.build_prompt([], "Test question")


def test_generate_response_success(
    rag_service,
    sample_documents
):
    service, mock_retrieval, mock_llm = rag_service

    query = "What is the examination fee?"

    reranked_documents = [
        (sample_documents[0], 0.95),
        (sample_documents[1], 0.90),
        (sample_documents[2], 0.70)
    ]

    service.retrieval_service.retrieve_relevant_documents.return_value = (
        reranked_documents
    )

    service.llm.invoke.return_value = AIMessage(
        content="The examination fee is Rs. 2000."
    )

    answer = service.generate_response(
        users_query=query,
        retrieve_k=10,
        rerank_k=3
    )

    assert isinstance(answer, dict)
    assert answer["answer"] == "The examination fee is Rs. 2000."

    assert len(answer["sources"]) == 2

    source_names = [
        source["source"]
        for source in answer["sources"]
    ]

    assert "examination.pdf" in source_names
    assert "courses.pdf" in source_names

    service.retrieval_service.retrieve_relevant_documents.assert_called_once_with(
        query,
        10,
        3
    )

    service.llm.invoke.assert_called_once()


@pytest.mark.parametrize(
    "query",
    ["", " ", None]
)
def test_generate_response_empty_query(rag_service, query):
    service, _, _ = rag_service

    with pytest.raises(ValueError, match="Users query"):
        service.generate_response(query)


def test_generate_response_no_documents(rag_service):
    service, _, _ = rag_service

    service.retrieval_service.retrieve_relevant_documents.return_value = []

    answer = service.generate_response(
        users_query="What is the library fee?"
    )

    assert answer == {
        "answer": "I don't have enough information to answer your question.",
        "sources": []
    }

    service.llm.invoke.assert_not_called()


def test_generate_response_llm_failure(
    rag_service,
    sample_documents
):
    service, _, _ = rag_service

    service.retrieval_service.retrieve_relevant_documents.return_value = [
        (sample_documents[0], 0.95)
    ]

    service.llm.invoke.side_effect = RuntimeError("LLM unavailable")

    with pytest.raises(RuntimeError, match="LLM unavailable"):
        service.generate_response(
            users_query="What is the examination fee?"
        )
