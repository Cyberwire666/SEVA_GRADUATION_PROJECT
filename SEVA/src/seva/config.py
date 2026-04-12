import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(slots=True)
class Settings:
    serpapi_api_key: str | None = os.getenv("SERPAPI_API_KEY")
    github_token: str | None = os.getenv("GITHUB_TOKEN")
    linkedin_session_file: str = os.getenv("LINKEDIN_SESSION_FILE", "session.pkl")
    tw_username: str | None = os.getenv("TW_USERNAME")
    tw_password: str | None = os.getenv("TW_PASSWORD")
    tw_email: str | None = os.getenv("TW_EMAIL")
    tw_email_password: str | None = os.getenv("TW_EMAIL_PASSWORD")
    output_dir: str = "data/outputs"


settings = Settings()