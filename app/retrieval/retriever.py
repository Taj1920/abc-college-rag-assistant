from app.core.logger import get_logger
from app.ingestion.embeddings import TextEmbedder
from app.ingestion.indexer import VectorStore
from langchain_core.documents import Document
from pinecone_text.sparse import BM25Encoder
from pinecone_text.hybrid import hybrid_convex_scale

#logger
logger = get_logger(__name__)

class Retriever:
    def __init__(self):
        try:
            embedder = TextEmbedder()
            self.vector_store = VectorStore(embedder.embedding_model)
            self.pinecone_store = self.vector_store.pinecone_store
            self.embedding_model = self.vector_store.embedding_model
            self.index =  self.vector_store.index
            logger.info(f"Retriever initialized successfully!")
        except Exception:
            logger.exception(f"Failed to initialize retriever")
            raise

    def retrieve(self,users_query:str,k: int=3)->list[Document]:
        if not users_query or not users_query.strip():
            raise ValueError("Users query should not be empty!")

        if k<=0:
            raise ValueError("k must be greater than zero!")

        try:
            logger.info("Retrieving relevant document...")
            results = self.pinecone_store.similarity_search(
                                            query = users_query,
                                            k = k)
            logger.info(f"Retrieved top-{len(results)} relevant documents")
            return results
        except Exception:
            logger.exception("Failed to retrieve relevant documents!")
            raise

    def hybrid_search(self,query:str,
                      sparse_encoder:BM25Encoder,
                      k: int =5,
                      alpha: float = 0.5,
                      )-> list[Document]:
        try:
            #get sparse and dense query vectors
            dense = self.embedding_model.embed_query(query)
            sparse = sparse_encoder.encode_queries(query)

            #combine dense and sparse vectors
            dense,sparse = hybrid_convex_scale(
                dense,
                sparse,
                alpha=alpha
            )

            #search pinecone
            results = self.index.query(
                vector = dense,
                sparse_vector = sparse,
                top_k = k,
                include_metadata = True
            )

            # Convert results into LangChain Documents
            documents = []

            for match in results.matches:
                metadata = dict(match.metadata or {})
                text = metadata.pop("text","")

                documents.append(
                    Document(
                        id=match.id,
                        page_content=text,
                        metadata=metadata
                    )
                )
            logger.info(f"Hybrid search returned {len(documents)} documents")

            return documents

        except Exception:
            logger.exception("Hybrid search failed.")
            raise





if __name__=="__main__":
    from app.ingestion.sparse_encoder import SparseEncoder
    sparse_encoder = SparseEncoder().load()

    retriever = Retriever()
    query = "what is the examination fee?"
    # results = retriever.retrieve(query,k=-7)
    results = retriever.hybrid_search(query,
                                      sparse_encoder=sparse_encoder)
    for doc in results:
        print("metadata: ",doc.metadata)
        print("content: ",doc.page_content)