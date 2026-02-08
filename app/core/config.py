from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # Spotify 
    CLIENT_ID: str
    CLIENT_SECRET: str
    REDIRECT_URL: str
    SCOPE: str = "user-top-read user-library-read user-follow-read user-read-recently-played playlist-read-private user-read-private playlist-modify-private playlist-modify-public ugc-image-upload"

    # Pinecone
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: Optional[str] = "us-east-1"
    PINECONE_INDEX_NAME: str = "vibe-taste-zones"

    # Gemini
    GEMINI_API_KEY: str

    # App 
    APP_NAME: str = "Vibe"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
