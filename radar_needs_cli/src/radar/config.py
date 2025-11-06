"""Configuration management using pydantic-settings."""
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./radar.db",
        description="Database connection URL",
    )
    postgres_url: Optional[str] = Field(default=None, description="PostgreSQL URL (optional)")

    # Reddit
    reddit_client_id: Optional[str] = None
    reddit_client_secret: Optional[str] = None
    reddit_username: Optional[str] = None
    reddit_password: Optional[str] = None
    reddit_user_agent: str = "radar-needs-cli/0.1"
    reddit_use_scraper_fallback: bool = False

    # Twitter/X
    twitter_bearer_token: Optional[str] = None
    twitter_use_snscrape_fallback: bool = False

    # Product Hunt
    ph_token: Optional[str] = None
    ph_api_url: str = "https://api.producthunt.com/v2/api/graphql"

    # YouTube
    youtube_api_key: Optional[str] = None

    # GitHub
    github_token: Optional[str] = None

    # App Stores
    playstore_enabled: bool = True
    appstore_enabled: bool = True

    # StackOverflow
    stackoverflow_key: Optional[str] = None

    # Quora
    quora_enabled: bool = False
    quora_max_pages: int = 5
    quora_delay_min: float = 2.0
    quora_delay_max: float = 5.0

    # Google Trends
    gtrends_enabled: bool = True
    gtrends_language: str = "es"
    gtrends_timezone: int = 360

    # Rate Limiting & Performance
    max_concurrent_requests: int = 5
    default_rate_limit: float = 1.0
    max_retries: int = 3
    cache_ttl: int = 3600

    # NLP Configuration
    spacy_models: str = "en_core_web_sm,es_core_news_sm"
    use_embeddings: bool = False
    embeddings_model: str = "all-MiniLM-L6-v2"
    use_bertopic: bool = False

    # Thresholds
    need_intent_threshold: float = 0.6
    complaint_threshold: float = 0.5
    min_engagement_score: float = 0.2

    # Compliance
    no_scrape_mode: bool = False
    data_retention_days: int = 0

    # Logging
    log_level: str = "INFO"
    log_file: str = "radar.log"
    log_format: str = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan> - "
        "<level>{message}</level>"
    )

    # Output
    output_dir: Path = Field(default=Path("out"))

    @field_validator("output_dir", mode="before")
    @classmethod
    def parse_output_dir(cls, v):
        """Convert string to Path."""
        if isinstance(v, str):
            return Path(v)
        return v

    @field_validator("spacy_models")
    @classmethod
    def parse_spacy_models(cls, v):
        """Keep as string for now, will split when needed."""
        return v

    def get_spacy_models_list(self) -> List[str]:
        """Get list of spaCy models."""
        return [m.strip() for m in self.spacy_models.split(",") if m.strip()]

    def get_db_url(self) -> str:
        """Get database URL (prefer postgres if set)."""
        return self.postgres_url or self.database_url

    def has_reddit_credentials(self) -> bool:
        """Check if Reddit API credentials are available."""
        return all(
            [
                self.reddit_client_id,
                self.reddit_client_secret,
                self.reddit_username,
                self.reddit_password,
            ]
        )

    def has_twitter_credentials(self) -> bool:
        """Check if Twitter API credentials are available."""
        return bool(self.twitter_bearer_token)

    def has_ph_credentials(self) -> bool:
        """Check if Product Hunt API credentials are available."""
        return bool(self.ph_token)

    def has_youtube_credentials(self) -> bool:
        """Check if YouTube API credentials are available."""
        return bool(self.youtube_api_key)

    def has_github_credentials(self) -> bool:
        """Check if GitHub API credentials are available."""
        return bool(self.github_token)


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
