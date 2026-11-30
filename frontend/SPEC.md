# Frontend Specification

## Purpose
The React frontend provides a student-facing chat experience and an administrator document-upload screen for SmartCampus Assistant.

## Implemented screens
- **Student assistant:** sends a question to `POST /api/v1/chat`, displays the generated answer, and lists returned source filenames and relevance scores.
- **Knowledge upload:** submits one selected file as multipart form data to `POST /api/v1/documents/upload`. Displays API validation errors and the accepted upload response.
- **API availability:** checks `GET /health` and displays the connection state.

## API integration
- Chat request body: `{"question": "..."}`.
- Chat query parameters: `retrieve_k=10` and `rerank_k=3`.
- Upload form field: `uploaded_file`.
- API base URL: `VITE_API_BASE_URL`. When empty, Vite proxies `/api` and `/health` to `http://127.0.0.1:8000` during development.

## Runtime configuration
- Local development: start the FastAPI backend on port 8000 and the Vite frontend on its development port.
- Production: set `VITE_API_BASE_URL` to the deployed backend URL and configure backend `CORS_ORIGINS` with the exact frontend origin(s), comma-separated.

## Current limitations
- Upload is single-file, matching the current backend endpoint.
- The backend returns an accepted/pending response and does not expose document listing or ingestion-status endpoints. The UI therefore does not claim to show upload progress or document history.
- Authentication and role-based access control are not currently implemented. The upload screen is an admin-oriented UI, not a security boundary.
