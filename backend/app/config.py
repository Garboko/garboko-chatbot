from pydantic_settings import BaseSettings
from typing import Optional
import os
from urllib.parse import quote_plus

class Settings(BaseSettings):
    DB_NAME: str = os.getenv("DB_NAME", "chatbot_db")
    DB_USER: str = os.getenv("DB_USER", "chatbot_user")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "Chatbot2024Secure")
    DB_HOST: str = os.getenv("DB_HOST", "postgres")
    DB_PORT: str = os.getenv("DB_PORT", "5432")
    
    @property
    def DATABASE_URL(self) -> str:
        encoded_password = quote_plus(self.DB_PASSWORD)
        return f"postgresql://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    
    @property
    def ALLOWED_ORIGINS(self):
        origins = os.getenv("ALLOWED_ORIGINS", "http://localhost,http://127.0.0.1,http://localhost:3000")
        return origins.split(",") if origins else ["*"]
    
    MAX_QUERY_RESULTS: int = 100
    QUERY_TIMEOUT: int = 30
    
    class Config:
        env_file = ".env"

settings = Settings()