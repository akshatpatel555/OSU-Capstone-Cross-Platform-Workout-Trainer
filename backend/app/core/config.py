# backend/app/core/config.py

"""
Config module for defining settings class. 
Loads config values or .env 
"""
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Loads and validates config values.
    """
    MONGODB_URI: str
    MONGODB_DB: str = "trainer_app"

    model_config = SettingsConfigDict(
        env_file="backend/.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
