from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    data_dir: Path = Path("../data")
    max_upload_mb: int = 5
    aws_region: str = "ap-southeast-2"
    bedrock_model_id: str = ""
    ai_provider: str = "bedrock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "resumeforge.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def versions_dir(self) -> Path:
        return self.data_dir / "versions"


settings = Settings()