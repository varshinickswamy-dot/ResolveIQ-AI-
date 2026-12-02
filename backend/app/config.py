from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "ResolveIQ AI"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./resolveiq.db"
    cors_origins: str = "http://localhost:5173"
    secret_key: str = "development-only-change-this-secret-key-before-deployment"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    admin_email: str = "admin@gmail.com"
    admin_username: str = "admin"
    admin_initial_password: str = ""
    login_max_failed_attempts: int = 5
    login_lockout_minutes: int = 15
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.app_env.lower() == "production":
            if len(self.secret_key) < 32 or self.secret_key.startswith("development-only") or self.secret_key.lower().startswith("replace-with"):
                raise ValueError("Production requires a strong SECRET_KEY of at least 32 characters.")
            if "localhost" in self.cors_origins or "*" in self.cors_origins:
                raise ValueError("Production CORS_ORIGINS must list explicit trusted frontend origins.")
            if self.admin_initial_password and len(self.admin_initial_password) < 16:
                raise ValueError("ADMIN_INITIAL_PASSWORD must contain at least 16 characters.")
        if self.login_max_failed_attempts < 3 or self.login_max_failed_attempts > 20:
            raise ValueError("LOGIN_MAX_FAILED_ATTEMPTS must be between 3 and 20.")
        if self.login_lockout_minutes < 1:
            raise ValueError("Login throttle windows must be positive.")
        if self.refresh_token_expire_days < 1 or self.refresh_token_expire_days > 90:
            raise ValueError("REFRESH_TOKEN_EXPIRE_DAYS must be between 1 and 90.")
        if self.access_token_expire_minutes < 5 or self.access_token_expire_minutes > 1440:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 5 and 1440.")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

settings = Settings()
