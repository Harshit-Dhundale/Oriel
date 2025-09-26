from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # DB
    DATABASE_URL: str = "postgresql+psycopg2://oriel:oriel@postgres:5432/oriel"

    # Redis/Celery
    REDIS_URL: str = "redis://redis:6379/0"

    # Qdrant
    QDRANT_URL: str = "http://qdrant:6333"
    QDRANT_API_KEY: str = ""

    # Storage
    STORAGE_DIR: str = "/data"

    # OCR / Tesseract
    TESSERACT_LANG: str = "eng"

    # Transcription
    WHISPER_MODEL: str = "small"

    # Embeddings
    EMBEDDING_PROVIDER: str = "openai"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # LLM
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o-mini"

    # Keys
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    
    YTDLP_COOKIEFILE: str = ""
    YTDLP_PLAYER_CLIENT: str = "android"
    YTDLP_UA: str = ""

    # Misc
    ALLOWED_HOSTS: str = "*"
    WHISPER_LANGUAGE_HINT: str = ""
    # Whisper / VAD tuning
    WHISPER_LANGUAGE_HINT: str = ""        # e.g., "en"; leave empty to auto-detect
    WHISPER_VAD_THRESHOLD: float = 0.3     # lower = less aggressive VAD (default ~0.5)
    WHISPER_VAD_MIN_SIL_MS: int = 500      # tolerate shorter quiet gaps


    class Config:
        env_file = ".env"

settings = Settings()
