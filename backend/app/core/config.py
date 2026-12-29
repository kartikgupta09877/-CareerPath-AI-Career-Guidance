import os
from typing import Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DEVELOPMENT_JWT_SECRET = "careerpath_super_secret_jwt_key_2026_change_in_production"

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
    class Settings(BaseSettings):
        APP_NAME: str = "CareerPath"
        DEBUG: bool = True
        PORT: int = 8000
        
        JWT_SECRET: str = ""
        ALGORITHM: str = "HS256"
        ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
        
        MONGODB_URI: str = "mongodb://localhost:27017"
        MONGODB_DB_NAME: str = "careerpath_db"
        
        QDRANT_URL: Optional[str] = None
        QDRANT_API_KEY: Optional[str] = None
        QDRANT_COLLECTION_NAME: str = "careerpath_chunks"
        
        LLM_PROVIDER: str = "gemini"
        LLM_API_KEY: Optional[str] = ""
        OPENAI_API_KEY: Optional[str] = ""
        LLM_MODEL: str = "gemini-2.5-flash"
        
        EMBEDDING_PROVIDER: str = "sentence-transformers"
        EMBEDDING_API_KEY: Optional[str] = ""
        EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
        ALLOW_MODEL_DOWNLOAD: bool = False
        
        UPLOAD_DIR: str = os.path.join(BASE_DIR, "app", "uploads")
        MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024
        CORS_ORIGINS: str = "http://localhost:5173"
        JOB_FEED_URL: Optional[str] = None
        JOB_FEED_API_KEY: Optional[str] = None
        GENERATED_DOCUMENT_DIR: str = os.path.join(BASE_DIR, "app", "generated_documents")
        ADZUNA_APP_ID: Optional[str] = None
        ADZUNA_APP_KEY: Optional[str] = None
        ADZUNA_COUNTRY: str = "in"
        SMTP_HOST: Optional[str] = None
        SMTP_PORT: int = 587
        SMTP_USERNAME: Optional[str] = None
        SMTP_PASSWORD: Optional[str] = None
        SMTP_FROM_EMAIL: Optional[str] = None
        SMTP_USE_TLS: bool = True
        REMINDER_POLL_SECONDS: int = 60
        
        model_config = SettingsConfigDict(
            env_file=os.path.join(BASE_DIR, ".env"),
            env_file_encoding="utf-8",
            extra="ignore"
        )
except Exception:
    from pydantic import BaseModel
    class Settings(BaseModel):
        APP_NAME: str = os.getenv("APP_NAME", "CareerPath")
        DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
        PORT: int = int(os.getenv("PORT", "8000"))
        
        JWT_SECRET: str = os.getenv("JWT_SECRET", "")
        ALGORITHM: str = "HS256"
        ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
        
        MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "careerpath_db")
        
        QDRANT_URL: Optional[str] = os.getenv("QDRANT_URL", None)
        QDRANT_API_KEY: Optional[str] = os.getenv("QDRANT_API_KEY", None)
        QDRANT_COLLECTION_NAME: str = os.getenv("QDRANT_COLLECTION_NAME", "careerpath_chunks")
        
        LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
        LLM_API_KEY: Optional[str] = os.getenv("LLM_API_KEY", "")
        OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", "")
        LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-2.5-flash")
        
        EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "sentence-transformers")
        EMBEDDING_API_KEY: Optional[str] = os.getenv("EMBEDDING_API_KEY", "")
        EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        ALLOW_MODEL_DOWNLOAD: bool = os.getenv("ALLOW_MODEL_DOWNLOAD", "false").lower() == "true"
        
        UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", os.path.join(BASE_DIR, "app", "uploads"))
        MAX_UPLOAD_SIZE_BYTES: int = int(os.getenv("MAX_UPLOAD_SIZE_BYTES", str(10 * 1024 * 1024)))
        CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")
        JOB_FEED_URL: Optional[str] = os.getenv("JOB_FEED_URL", None)
        JOB_FEED_API_KEY: Optional[str] = os.getenv("JOB_FEED_API_KEY", None)
        GENERATED_DOCUMENT_DIR: str = os.getenv("GENERATED_DOCUMENT_DIR", os.path.join(BASE_DIR, "app", "generated_documents"))
        ADZUNA_APP_ID: Optional[str] = os.getenv("ADZUNA_APP_ID", None)
        ADZUNA_APP_KEY: Optional[str] = os.getenv("ADZUNA_APP_KEY", None)
        ADZUNA_COUNTRY: str = os.getenv("ADZUNA_COUNTRY", "in")
        SMTP_HOST: Optional[str] = os.getenv("SMTP_HOST", None)
        SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
        SMTP_USERNAME: Optional[str] = os.getenv("SMTP_USERNAME", None)
        SMTP_PASSWORD: Optional[str] = os.getenv("SMTP_PASSWORD", None)
        SMTP_FROM_EMAIL: Optional[str] = os.getenv("SMTP_FROM_EMAIL", None)
        SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
        REMINDER_POLL_SECONDS: int = int(os.getenv("REMINDER_POLL_SECONDS", "60"))

settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.GENERATED_DOCUMENT_DIR, exist_ok=True)
