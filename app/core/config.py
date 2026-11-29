from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application settings
    app_name: str = "SmartCampus Assistant"
    debug: bool = True

    # LLM settings
    llm_model: str = "gpt-4o-mini"
    openai_api_key: SecretStr | None = None

    # Embedding settings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Vector database settings
    pinecone_api_key: SecretStr | None = None
    pinecone_index_name : str = "smartcampus-assistant"

    #supabase-postgre
    database_url: SecretStr | None = None
    #cross- encoder
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L6-v2"

    retriever_k: int = 10
    reranker_k:int=3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
