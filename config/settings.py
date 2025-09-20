import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:123@localhost:5432/email_agent")
    SECRET_KEY = os.getenv("SECRET_KEY", "secret_key")
    # Google
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI")
    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


settings = Settings()
