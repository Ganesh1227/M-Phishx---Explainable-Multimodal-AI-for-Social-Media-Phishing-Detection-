from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "M-PhishX"
    api_v1_prefix: str = "/api"

    database_url: str = "sqlite:///C:/Users/gannu/OneDrive/Desktop/M-PhishX/backend/data/mphishx.db"

    models_dir: str = "C:/Users/gannu/OneDrive/Desktop/M-PhishX/backend/models/saved"

    risk_low_max: int = 30
    risk_medium_max: int = 60

    max_message_length: int = 5000
    max_url_length: int = 2048

    cors_origins: list = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000"
    ]

    research_mode_dataset_flag: str = "partial"

    model_config = SettingsConfigDict(
        env_file="../.env",
        extra="ignore"
    )


settings = Settings()