from app.ingestion.loader import DataLoader
from app.ingestion.cleaner import DocumentCleaner
from app.ingestion.chunker import DocumentChunker
from app.ingestion.embeddings import TextEmbedder
from app.ingestion.indexer import VectorStore
from app.ingestion.sparse_encoder import SparseEncoder

# 1. Load documents
loader = DataLoader()
documents = loader.load_all_documents()

# 2. Clean documents
cleaner = DocumentCleaner()
cleaned_docs = cleaner.clean_documents(documents)

# 3. Chunk documents
chunker = DocumentChunker()
chunks = chunker.chunk_documents(cleaned_docs)

# 4. Fit BM25 encoder
sparse_encoder = SparseEncoder()
sparse_encoder.fit(chunks)

# 5. Initialize vector store
embedder = TextEmbedder()
vector_store = VectorStore(embedder.embedding_model)

# 6. Index dense + sparse vectors
ids = vector_store.add_documents(
    documents=chunks,
    sparse_encoder=sparse_encoder.encoder
)

print(f"Total chunks indexed: {len(ids)}")