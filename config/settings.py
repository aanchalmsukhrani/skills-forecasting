# config/settings.py
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# load .env from project root
BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


class Settings(BaseSettings):
    ENV: str = "dev"

    DATABASE_URL: str

    # external APIs you already have
    GITHUB_TOKEN: str
    ADZUNA_APP_ID: str
    ADZUNA_APP_KEY: str
    NEWSAPI_KEY: str

    # optional (can be empty / later)
    REDDIT_CLIENT_ID: str | None = None
    REDDIT_CLIENT_SECRET: str | None = None
    REDDIT_USERNAME: str | None = None
    REDDIT_PASSWORD: str | None = None
    REDDIT_USER_AGENT: str | None = None

    STACKEXCHANGE_KEY: str | None = None
    OPENAI_API_KEY: str | None = None

    class Config:
        env_file = ".env"
        extra = "ignore"
        case_sensitive = False


settings = Settings()

# convenience exports
DATABASE_URL = settings.DATABASE_URL
GITHUB_TOKEN = settings.GITHUB_TOKEN
ADZUNA_APP_ID = settings.ADZUNA_APP_ID
ADZUNA_APP_KEY = settings.ADZUNA_APP_KEY
NEWSAPI_KEY = settings.NEWSAPI_KEY
STACKEXCHANGE_KEY = settings.STACKEXCHANGE_KEY
OPENAI_API_KEY = settings.OPENAI_API_KEY
