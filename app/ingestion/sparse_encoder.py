from pathlib import Path
from pinecone_text.sparse import BM25Encoder
from app.core.logger import get_logger
from langchain_core.documents import Document
logger = get_logger(__name__)
ROOT = Path(__file__).resolve().parents[2]
class SparseEncoder:

    def __init__(self):
        self.encoder_path = ROOT / "data" / "models" / "bm25_encoder.json"
        self.encoder = BM25Encoder()

    def is_fitted(self)->bool:
        return self.encoder_path.exists()
    
    def fit(self,documents:list[Document]):

        if not documents:
            logger.exception("No documents provided for BM25 fitting.")
            raise ValueError("Documents cannot be empty.")

        try:
            #create corpus 
            corpus = [doc.page_content for doc in documents]

            #fit bm25 encoder
            self.encoder.fit(corpus)

            #create models/encoder_path
            self.encoder_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )
            self.encoder.dump(str(self.encoder_path))
            logger.info("BM25 encoder fitted and saved successfully!")

        except Exception:
            logger.exception("Failed to fit BM25 encoder.")
            raise

    def load(self):
        if not self.encoder_path.exists():
            raise FileNotFoundError(
                "BM25 encoder not found. fit it before loading"
                )
        try:
            logger.info("loading BM25 encoder...")

            self.encoder.load(str(self.encoder_path))

            logger.info("BM25 encoder loaded successfully!")

            return self.encoder
        except Exception:
            logger.exception("Failed to load BM25 encoder.")
            raise



        
