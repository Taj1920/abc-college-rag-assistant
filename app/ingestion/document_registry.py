import psycopg
import uuid
from datetime import datetime
from app.core.config import settings
from app.core.logger import get_logger


#logger
logger = get_logger(__name__)

class DocumentRegistry:
    def __init__(self):
        if not settings.database_url:
            raise ValueError("DATABASE_URL is not confifured.")
        self.connection_str  = settings.database_url.get_secret_value()
        self.create_table()


    def get_db_connection(self):
        try:
            conn=psycopg.connect(self.connection_str)
            return conn
        except Exception:
            logger.exception("Failed to connect to supabase postgresql.")
            raise

    def create_table(self):
        query = """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id UUID PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    stored_filename TEXT NOT NULL,
                    file_hash VARCHAR(64) NOT NULL UNIQUE,
                    status VARCHAR(20) NOT NULL,
                    uploaded_at TIMESTAMPTZ NOT NULL,
                    processed_at TIMESTAMPTZ
                );
                """
        conn = None
        try:
            conn=self.get_db_connection()
            with conn.cursor() as cursor:  
                cursor.execute(query)
                conn.commit()
            logger.info("Document registry initialized successfully!")
        except Exception:
            logger.exception("Failed to initialize Document registry.")
            raise
        finally:
            if conn is not None:
                conn.close()

    def get_document_by_hash(self,file_hash:str):
        if not file_hash or not file_hash.strip():
            logger.warning("File hash should not be empty")
            return None

        query = "SELECT document_id FROM documents WHERE file_hash=%s"
        conn = None
        try:
            conn = self.get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute(query,(file_hash,))
                result =  cursor.fetchone()

            return result[0] if result else None
        
        except Exception:
            logger.exception("Failed to retrieve document from registry.")
            raise

        finally:
            if conn is not None:
                conn.close()

    
    def register_document(self,original_filename:str,
                          stored_filename:str,file_hash:str,
                          uploaded_at:datetime,processed_at:datetime | None=None):
        document_id = uuid.uuid4()
        status = "pending"
        query = """
                INSERT INTO documents(document_id,original_filename,
                          stored_filename,file_hash,status,
                          uploaded_at,processed_at) VALUES(%s,%s,%s,%s,%s,%s,%s)
                """
        conn = None
        try:
            conn = self.get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute(query,(document_id,original_filename,
                            stored_filename,file_hash,status,
                            uploaded_at,processed_at))
                conn.commit()
            logger.info(f"Document inserted successfully!: {document_id}")
            return document_id
        except Exception:
            if conn is not None:
                conn.rollback()
            logger.exception("Document insertion failed")
            raise
        finally:
            if conn is not None:
                conn.close()

    def update_document_status(self,document_id:uuid.UUID,status:str,processed_at:datetime | None=None):
        query="""
            UPDATE  documents
            SET status = %s,processed_at=%s 
            WHERE document_id=%s 
            """
        
        conn = None
        try:
            conn = self.get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute(query,(status,processed_at,document_id))
            
                #check document exists
                if cursor.rowcount==0:
                    raise ValueError(f"Document not found: {document_id}")
            
            conn.commit()
            logger.info(f"Document :{document_id}. status updated")
        except Exception:
            if conn is not None:
                conn.rollback()
            logger.exception("Failed to update document status.")
            raise

        finally:
            if conn is not None:
                conn.close()