import hashlib
from app.core.config import settings
from pinecone import Pinecone,ServerlessSpec
from langchain_pinecone import PineconeVectorStore
from pinecone_text.sparse import BM25Encoder
from pathlib import Path
from app.core.logger import get_logger
from langchain_core.documents import Document

#logger
logger = get_logger(__name__)

#path
ROOT = Path(__file__).parents[2]

class VectorStore:
    def __init__(self,embedding):
        try:
            pc = Pinecone(api_key=settings.pinecone_api_key.get_secret_value())
            if not pc.has_index(settings.pinecone_index_name):
                pc.create_index(
                    name=settings.pinecone_index_name,
                    metric="dotproduct",
                    dimension=384,
                    spec = ServerlessSpec(cloud="aws",region="us-east-1")
                )

            index = pc.Index(settings.pinecone_index_name)

            self.index = index

            self.embedding_model = embedding

            self.pinecone_store = PineconeVectorStore(
                index=index,
                embedding=embedding
            )

            logger.info("Vector store initialized successfully!")
        except Exception:
            logger.exception("Vector store initialization failed!")
            raise
    
    
    @staticmethod
    def generate_document_id(document:Document) ->str:
        source = str(document.metadata.get("source","unknown"))
        content = " ".join(document.page_content.split())
        unique_content = f"{source}|{content}"
        return hashlib.sha256(
            unique_content.encode("utf-8")
        ).hexdigest()
    
    def add_documents(self,documents:list[Document],
                      sparse_encoder: BM25Encoder,
                      namespace:str | None=None)-> list[str]:
        if not documents:
            logger.warning("No documents provided for indexing.")
            return []
        try:
            logger.info(f"Adding {len(documents)} documents to vector store")

            #remove duplicate documents
            unique_documents = {}
            for document in documents:
                doc_id = self.generate_document_id(document)
                unique_documents[doc_id] = document

            ids = list(unique_documents.keys())
            docs = list(unique_documents.values())


            #Extract document content
            texts = [doc.page_content for doc in docs]

            #generate dense embeddings
            dense_vectors = self.embedding_model.embed_documents(texts)

            #generate bm25 sparse vectors
            sparse_vectors = [sparse_encoder.encode_documents(text) for text in texts]

            #prepare pinecone vectors
            vectors = []

            for doc_id,document,dense,sparse in zip(
                ids,docs,dense_vectors,sparse_vectors
                ):
                metadata = {
                    **document.metadata,
                    "text":document.page_content
                }

                vectors.append({
                    "id":doc_id,
                    "values":dense,
                    "sparse_values":sparse,
                    "metadata":metadata
                })

            # upsert vectors in batches
            batch_size = 100
            upsert_kwargs = {}

            if namespace:
                upsert_kwargs["namespace"] = namespace

            for i in range(0,len(vectors),batch_size):
                batch = vectors[i : i+batch_size]
                self.index.upsert(
                    vectors=batch,
                    **upsert_kwargs
                )
                logger.info(
                f"Upserted batch: {i + len(batch)}/{len(vectors)}"
                )
            

            logger.info(f"successfully added {len(vectors)} documents to vector store")
            return ids
        
        except Exception:
            logger.exception("Failed to index hybrid documents")
            raise

if __name__=="__main__":
    from app.ingestion.storage import DocumentStorage
    from app.ingestion.chunker import DocumentChunker
    from app.ingestion.embeddings import TextEmbedder
    store = DocumentStorage()
    cleaned_docs = store.load_documents()
    chunker = DocumentChunker()
    chunks = chunker.chunk_documents(cleaned_docs)
    embedder = TextEmbedder()
    vectorstore = VectorStore(embedder.embedding_model)
    ids = vectorstore.add_documents(chunks)
    print(f"Total records: {vectorstore.chroma_store._collection.count()}")