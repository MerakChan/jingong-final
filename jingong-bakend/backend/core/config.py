from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SQLITE_URL = f"sqlite:///{(BASE_DIR / 'data_platform.db').as_posix()}"


class Settings(BaseSettings):
    app_name: str = "Data Middle Platform"
    debug: bool = False

    # Keep the historical field name for compatibility with the existing codebase.
    mysql_url: str = "mysql+pymysql://root:123456@localhost:3306/data_platform?charset=utf8mb4"
    redis_url: str = "redis://127.0.0.1:6379/0"
    cache_ttl_seconds: int = 300

    ai_api_key: str = "sk-f856527c72ba433e9fa26991eac9a907"
    ai_base_url: str = "https://api.deepseek.com"
    ai_model: str = "deepseek-chat"

    xhs_storage_state_path: str = str(BASE_DIR / "backend" / "data" / "xhs_storage_state.json")
    xhs_playwright_headless: bool = False
    xhs_wait_after_load_ms: int = 2500

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()


