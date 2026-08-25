"""应用配置。

`Settings(BaseSettings)` 从 `backend/.env` 读取配置，并提供全局单例
`settings`。`save_settings()` 将新配置写回 `.env` 并重载单例。

API 层的请求/响应 DTO 是 `app/models/schemas.py` 中的 `Settings`
（普通 BaseModel），与本模块的 `Settings(BaseSettings)` 字段一致。
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录（config.py 的上一级）
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    """运行时配置，从 `.env` 读取，`extra="ignore"` 忽略未知变量。"""

    api_base_url: str = "https://api.openai.com/v1"
    api_key: str = ""
    llm_model: str = "gpt-3.5-turbo"
    embedding_model: str = "text-embedding-3-small"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 4
    temperature: float = 0.3

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


# 全局单例，模块首次导入时加载一次 `.env`
settings = Settings()


def save_settings(new: "Settings") -> "Settings":
    """将当前配置写回 `.env` 并重载全局单例。

    环境变量名与字段名一致（全大写），例如 `api_base_url` → `API_BASE_URL`。
    """
    lines = "\n".join(f"{key.upper()}={value}" for key, value in new.model_dump().items()) + "\n"
    ENV_FILE.write_text(lines, encoding="utf-8")

    global settings
    settings = Settings(_env_file=ENV_FILE)
    return settings
