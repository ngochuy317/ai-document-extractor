from functools import lru_cache
import os

from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

if load_dotenv is not None:
    load_dotenv()


class Settings(BaseModel):
    app_name: str = "AI Document Automation Prototype"
    app_env: str = Field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_model: str = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    llm_mode: str = Field(default_factory=lambda: os.getenv("LLM_MODE", "auto"))
    max_input_chars: int = 12000

    @property
    def use_mock_llm(self) -> bool:
        return self.llm_mode == "mock" or not self.openai_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
