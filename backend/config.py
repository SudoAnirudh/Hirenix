from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Supabase
    supabase_url: str
    supabase_key: str
    supabase_service_key: str

    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"

    # GitHub
    github_token: Optional[str] = None

    # OpenAI
    openai_api_key: Optional[str] = None

    # NVIDIA
    nvidia_api_key: Optional[str] = None

    # Groq
    groq_api_key: Optional[str] = None

    # Gemini / Google
    google_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None

    # LangSmith / LangChain Observability
    langchain_api_key: Optional[str] = None
    langchain_tracing_v2: Optional[str] = "false"
    langchain_project: Optional[str] = "hirenix-v2"

    langsmith_tracing: Optional[str] = "false"
    langsmith_endpoint: Optional[str] = "https://api.smith.langchain.com"
    langsmith_api_key: Optional[str] = None
    langsmith_project: Optional[str] = "Hirenix"


    # Apify
    apify_token: Optional[str] = None

    # Stripe
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None

    # App
    app_env: str = "development"
    allowed_origins: str = (
        "http://localhost:3000,http://localhost:3001,"
        "http://127.0.0.1:3000,http://127.0.0.1:3001,"
        "https://hirenix-h9ij1n4wf-anirudhs-projects-e6a6ef2f.vercel.app,"
        "https://hirenix-frontend-r4dsvvzeb-anirudhs-projects-e6a6ef2f.vercel.app"
    )

    # Twitter Job Aggregator
    twitter_handles: str = "DevByLakshya"
    twitter_rss_override: Optional[str] = None
    jobs_sync_token: Optional[str] = None

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        extra = "ignore"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def twitter_handles_list(self) -> list[str]:
        return [handle.strip() for handle in self.twitter_handles.split(",") if handle.strip()]

    @property
    def twitter_handle(self) -> str:
        return self.twitter_handles_list[0] if self.twitter_handles_list else ""


settings = Settings()

