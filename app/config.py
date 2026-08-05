import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Datenbank (Docker-Service-Name überschreibt localhost)
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_NAME: str = "supply_chain"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    
    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # SMTP (Ihre echten Daten - PASSWORT UNBEDINGT NEU GENERIEREN!)
    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = "mahmoudor.de@gmail.com"
    SMTP_PASSWORD: str  # <- Hier muss das NEUE 16-stellige Passwort rein!
    SMTP_FROM: str = "mahmoudor.de@gmail.com"
    
    # Business-Logik
    MACHINE_HOURLY_COST: float = 250.0
    SECRET_KEY: str = "supersecretkeyforjwt_or_sessions_12345"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

settings = Settings()