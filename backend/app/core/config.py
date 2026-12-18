from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://jobtrack:jobtrack@localhost:5433/jobtrack"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "dev-only-insecure-key-change-me-32-bytes-min"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:5173"
    cookie_secure: bool = False
    rate_limit_enabled: bool = True
    frontend_url: str = "http://localhost:5173"  # used for links in emails
    # Email. Local dev sends to MailHog (SMTP on 1025, inbox UI on :8025).
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = False
    email_from: str = "JobTrack <noreply@jobtrack.local>"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
