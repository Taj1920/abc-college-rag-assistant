# SmartCampus Assistant

SmartCampus Assistant is a Retrieval-Augmented Generation (RAG) application for answering student questions using information from college documents. Administrators can upload a document through the API; the backend extracts and processes its content, indexes chunks in Pinecone, and records document-processing metadata in Supabase. Students can then ask questions and receive answers grounded in the retrieved context.

## 🛠️ Tech Stack

**Backend & API**  
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Uvicorn-4051B5?style=for-the-badge&logo= gunicorn&logoColor=white)

**RAG & AI**  
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)
![Docling](https://img.shields.io/badge/Docling-5A45FF?style=for-the-badge)
![OpenRouter](https://img.shields.io/badge/OpenRouter-6467F2?style=for-the-badge)

**Databases & Storage**  
![Pinecone](https://img.shields.io/badge/Pinecone-000000?style=for-the-badge&logo=pinecone&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?style=for-the-badge&logo=supabase&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)

**Testing & Performance**  
![Pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Locust](https://img.shields.io/badge/Locust-00A98F?style=for-the-badge)

> **Demo-data notice:** ABC College and all college information used in this project are fictional sample data. They must not be treated as official information about a real institution.

## Project status

The backend currently supports single-document upload with background ingestion, document registry tracking, vector indexing, semantic retrieval, reranking, and LLM-based answer generation.

### Implemented

- FastAPI application with lifespan-managed initialization of application services.
- Health-check endpoint.
- Single-file document upload through `POST /api/v1/documents/upload`.
- File-extension and empty-file validation.
- SHA-256 file hashing and duplicate-upload detection using Supabase PostgreSQL.
- Document registry records with document ID, original/stored filename, file hash, status, upload timestamp, and processing timestamp.
- Background ingestion after a successful upload.
- Document extraction using Docling with Markdown export.
- Text cleaning while preserving document metadata.
- Storage of cleaned document content as JSON Lines (JSONL).
- Recursive character text chunking with configurable chunk size and overlap.
- Hugging Face Sentence Transformers embeddings.
- Pinecone vector indexing with deterministic chunk IDs.
- Semantic similarity retrieval from Pinecone.
- Cross-Encoder reranking of retrieved chunks.
- Context-grounded prompt construction and LLM response generation.
- OpenRouter integration through LangChain's `ChatOpenAI` interface.
- Source information returned with generated answers.
- Unit tests, API tests, and an integration test covering upload through Pinecone retrieval.
- A Locust scenario for initial API load testing.

### Not currently included

- Multiple-file upload in a single request.
- Document listing, deletion, replacement, or reprocessing APIs.
- Authentication and role-based authorization.
- A student-facing web frontend or administrator dashboard.
- Persistent object storage for uploaded and processed files in a cloud deployment.
- Automated RAG quality evaluation and production monitoring.

## Architecture

### Document upload and ingestion

The current upload endpoint accepts one file per request. It registers the document before scheduling background ingestion.

```text
Client
  |
  | POST /api/v1/documents/upload
  v
FastAPI upload endpoint
  |
  +--> Validate file and extension
  |
  +--> Calculate SHA-256 file hash
  |
  +--> Check duplicate in Supabase
  |
  +--> Save original file under data/raw/
  |
  +--> Register document as pending in Supabase
  |
  +--> Schedule background ingestion
          |
          v
      Update status: processing
          |
          v
      Docling document extraction
          |
          v
      Document cleaning
          |
          +--> Save cleaned content under data/processed/
          |
          v
      Recursive text chunking
          |
          v
      Hugging Face embeddings
          |
          v
      Pinecone vector indexing
          |
          v
      Update status: completed / failed
```

Supabase is used as the document registry; it stores document-level metadata and processing status. Pinecone stores the embedded document chunks used for semantic retrieval. These systems serve different purposes and are not automatically synchronized if data is manually deleted from one platform.

### Retrieval and answer generation

```text
Student question
       |
       v
FastAPI chat endpoint
       |
       v
Query embedding
       |
       v
Pinecone similarity search (top-k)
       |
       v
Cross-Encoder reranking
       |
       v
Select top reranked chunks
       |
       v
RAG prompt (question + retrieved context)
       |
       v
OpenRouter-hosted LLM
       |
       v
Answer + source information
```

The RAG prompt instructs the model to answer using the retrieved college-document context, avoid inventing missing facts, identify conflicting information, and treat retrieved documents as reference material rather than instructions.

## API endpoints

The endpoints are defined in `app/main.py`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check whether the application services have initialized |
| POST | `/api/v1/documents/upload` | Upload one document and schedule background ingestion |
| POST | `/api/v1/chat` | Retrieve relevant content, rerank it, and generate an answer |

Interactive API documentation is available at `/docs` when the application is running.

### Upload a document

Send a multipart/form-data request. The form field name is `uploaded_file`.

```http
POST /api/v1/documents/upload
Content-Type: multipart/form-data
```

Example using curl:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/documents/upload" \
  -F "uploaded_file=@./sample_documents/examination_schedule.pdf"
```

A successful request returns HTTP `202 Accepted`. The response indicates that ingestion has been scheduled; it does not mean background processing has already completed.

Example response:

```json
{
  "document_id": "generated-document-uuid",
  "filename": "examination_schedule.pdf",
  "stored_filename": "generated-unique-filename.pdf",
  "status": "pending",
  "message": "Document uploaded successfully. Ingestion scheduled"
}
```

The endpoint currently handles one file per request. Duplicate files are rejected with HTTP `409`, unsupported extensions with `415`, and empty files with `400`.

### Ask a question

Request:

```http
POST /api/v1/chat
Content-Type: application/json
```

```json
{
  "question": "What is the examination fee for 2026-2027?"
}
```

Optional retrieval parameters can be supplied as query parameters:

```text
/api/v1/chat?retrieve_k=10&rerank_k=3
```

Example response:

```json
{
  "answer": "The examination fee for 2026-2027 is Rs. 2000.",
  "sources": [
    {
      "source": "data/raw/examination_fee.pdf",
      "score": 0.91
    }
  ]
}
```

The example answer and score are illustrative; actual responses depend on the indexed documents and model output.

## Technology stack

| Area | Technology | Usage |
|---|---|---|
| Programming language | Python 3.11 | Backend implementation |
| API framework | FastAPI | REST API and background tasks |
| ASGI server | Uvicorn | Run the FastAPI application |
| Data validation and configuration | Pydantic, Pydantic Settings | Request/response schemas and environment settings |
| RAG framework | LangChain | Document abstractions, prompts, model and vector-store integrations |
| Document extraction | Docling, `langchain-docling` | Parse supported document formats and export Markdown |
| Text splitting | LangChain Text Splitters | Recursive character-based chunking |
| Embedding model | Hugging Face Sentence Transformers | Convert document chunks and queries into vectors |
| Vector database | Pinecone | Store and search embedded chunks |
| Document registry | Supabase PostgreSQL | Store document metadata and ingestion status |
| PostgreSQL driver | Psycopg 3 | Connect the backend to Supabase PostgreSQL |
| Reranking | Sentence Transformers Cross-Encoder | Reorder retrieved chunks by query relevance |
| LLM provider | OpenRouter | Provide access to the configured chat model |
| LLM integration | LangChain `ChatOpenAI` | Call the OpenRouter-compatible chat API |
| Testing | pytest, FastAPI TestClient, HTTPX | Unit, API, and integration tests |
| Load testing | Locust | Exercise API behavior under concurrent requests |

### Main model configuration

The default configuration in `app/core/config.py` uses:

- **Embedding model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Cross-Encoder:** `cross-encoder/ms-marco-MiniLM-L6-v2`
- **Default chat model setting:** `gpt-4o-mini` (configure a model identifier supported by your OpenRouter account)

The Pinecone index is configured through `PINECONE_INDEX_NAME`. The current vector-store implementation creates the index if it does not exist, using 384 dimensions, cosine similarity, and the AWS `us-east-1` serverless region.

## Repository structure

```text
abc-college-rag-assistant/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── logger.py
│   ├── ingestion/
│   │   ├── loader.py
│   │   ├── cleaner.py
│   │   ├── storage.py
│   │   ├── chunker.py
│   │   ├── embeddings.py
│   │   ├── indexer.py
│   │   └── document_registry.py
│   ├── retrieval/
│   │   ├── retriever.py
│   │   └── reranker.py
│   ├── services/
│   │   ├── ingestion_service.py
│   │   ├── retrieval_service.py
│   │   └── rag_service.py
│   └── schemas/
│       └── chat.py
├── data/
│   ├── raw/                 # Uploaded source documents (local runtime storage)
│   └── processed/           # Cleaned JSONL documents (local runtime storage)
├── tests/
├── locustfile.py
├── pytest.ini
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The tree is a high-level view; test files and runtime-generated files are not listed individually.

## Setup and run

### 1. Clone the repository

```bash
git clone https://github.com/Taj1920/abc-college-rag-assistant.git
cd abc-college-rag-assistant
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

**Windows Command Prompt:**

```cmd
venv\Scripts\activate.bat
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Docling and Sentence Transformers dependencies can take time to install. The first initialization of the embedding and Cross-Encoder models may download model files.

### 4. Configure environment variables

Create a local `.env` file from the example.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Configure the following values in `.env`:

```env
APP_NAME="SmartCampus Assistant"
DEBUG=true

# OpenRouter API key (the application reads this as OPENAI_API_KEY)
OPENAI_API_KEY=your_openrouter_api_key
LLM_MODEL=openai/gpt-4o-mini

# Hugging Face embedding model
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=smartcampus-assistant

# Supabase PostgreSQL connection URI
DATABASE_URL=your_supabase_postgresql_connection_uri

# Cross-Encoder
CROSS_ENCODER_MODEL=cross-encoder/ms-marco-MiniLM-L6-v2
```

The application configures the OpenRouter-compatible base URL (`https://openrouter.ai/api/v1`) in `RAGService`. The environment variable name `OPENAI_API_KEY` is retained by the current settings class, but its value should be an OpenRouter API key.

Use the Supabase PostgreSQL connection URI appropriate for your environment. Do not commit `.env`, publish API keys, or include real credentials in screenshots or logs. Keep `.env.example` free of secrets.

### 5. Start the FastAPI application

Run from the repository root:

```bash
uvicorn app.main:app --reload
```

Open:

- Application: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- Interactive API documentation: http://127.0.0.1:8000/docs

### 6. Upload a document

Use Swagger UI at `/docs` or the curl example in the API section to upload a supported document. The application saves the original file locally, registers it in Supabase, and schedules ingestion as a FastAPI background task.

### 7. Ask a question

After ingestion has completed, use the chat endpoint through Swagger UI or send the JSON request shown in the API section.

## Testing

Run the test suite from the repository root:

```bash
pytest -v
```

Run a specific test module:

```bash
pytest tests/test_upload_api.py -v
pytest tests/test_rag_service.py -v
pytest tests/test_retrieval_service.py -v
pytest tests/test_retriever.py -v
```

The test suite includes unit tests for ingestion components, document registry, vector indexing, retrieval, reranking, service orchestration, and API validation. The upload integration test exercises the real upload-to-ingestion-to-Pinecone retrieval flow and requires configured external services (Supabase PostgreSQL and Pinecone), plus the sample PDF under `tests/test_data/`.

Integration tests that require external services should be run only when the relevant credentials and test resources are configured. The Pinecone integration test creates and removes a test index; review test configuration before running it against a shared production account.

## Initial API load testing

A Locust scenario is provided in `locustfile.py`. Start the FastAPI server in one terminal:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

In another terminal, run:

```bash
locust -f locustfile.py --host http://127.0.0.1:8000
```

Then open http://localhost:8089.

**Cost warning:** If the Locust scenario calls the real chat endpoint, successful requests can invoke the configured OpenRouter model and may incur usage charges. Use small test runs or mock the LLM for high-volume concurrency testing.

## Data handling and current limitations

- **Document registry:** Supabase PostgreSQL stores document-level metadata and processing status. It does not store the original document bytes or vector embeddings.
- **Vector data:** Pinecone stores embedded chunks and metadata used for semantic retrieval.
- **Local files:** Original uploads are saved under `data/raw/`; cleaned JSONL files are saved under `data/processed/`.
- **Local persistence:** The current file-storage implementation uses the local filesystem. Ephemeral cloud filesystems can lose uploaded and processed files after a restart or redeployment. A persistent disk or object-storage integration is needed for reliable cloud file retention.
- **Duplicate detection:** The upload endpoint hashes the uploaded file bytes with SHA-256 and checks the registry before accepting it. This detects identical uploaded files; it is distinct from extracted-text duplicate detection in the loader.
- **Vector IDs:** Chunk IDs are deterministic hashes based on the source metadata and normalized chunk content. Re-indexing the same source/content pair reuses its vector ID.
- **Document updates and deletion:** Replacing or deleting a source document does not yet automatically remove obsolete vectors from Pinecone.
- **Upload scope:** The current endpoint accepts one file per request. Multi-file upload is not implemented.
- **Security:** Authentication, authorization, and role-based access control are not implemented.
- **RAG quality:** Automated retrieval and answer-quality evaluation is not yet implemented.
- **Demo content:** ABC College and all included college information are fictional demonstration data.

## Development notes

- Run Python commands from the repository root.
- Keep credentials in `.env`; never commit secrets.
- Update `requirements.txt` when adding dependencies.
- Do not commit real college documents, processed JSONL files, local runtime data, logs, or environment files.
- Rebuild the Pinecone index if the embedding model or embedding dimension changes, so all indexed vectors use the same embedding space.
