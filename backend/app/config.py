from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PDFwala.ai"
    database_path: str = "./data/pdfwala.db"
    storage_path: str = "./data/uploads"
    max_upload_mb: int = 50
    max_pages: int = 500
    allowed_origins: str = "http://localhost:5173"
    demo_mode: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def database_file(self) -> Path:
        return Path(self.database_path)

    @property
    def storage_dir(self) -> Path:
        return Path(self.storage_path)


settings = Settings()
