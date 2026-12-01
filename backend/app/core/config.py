from pydantic import Field
from pydantic_settings import BaseSettings
from typing import Optional
from uuid import UUID
# from functools import lru_cache    


class Settings(BaseSettings):
    # Environment
    ENVIRONMENT: str = "development"

    # Supabase
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    SUPABASE_SERVICE_ROLE_KEY: str
    DATABASE_URL: str

    # AI
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-flash-latest"

    # Groq (primary) — OpenAI-compatible: https://console.groq.com/keys
    GROQ_API_KEY: Optional[str] = None
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    # A full 8-week plan JSON needs ~2000 tokens, but reasoning-oriented
    # fallback models spend output tokens before emitting visible text and
    # silently truncate (finish_reason=length) well below that. 800 cut every
    # response; 4096 was still hit by OpenRouter models. Verified Groq accepts
    # 8192 for GROQ_MODEL.
    GROQ_MAX_OUTPUT_TOKENS: int = Field(default=8192, gt=0)

    # OpenCode Console inference (https://opencode.ai/docs/console/api/inference)
    # base_url must include /openai/v1 — AsyncOpenAI appends /chat/completions
    OPENCODE_API_KEY: Optional[str] = None
    OPENCODE_BASE_URL: str = "https://opencode.ai/inference/openai/v1"
    OPENCODE_MODEL: str = "deepseek-v4.1-flash-free"

    # OpenRouter aggregator — backup when every direct provider is rate-limited.
    # Base URL includes /api/v1 so AsyncOpenAI appends /chat/completions.
    # Comma-separated: each free model has its own per-minute quota, so the
    # client rotates to the next one instead of failing the whole request.
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODELS: str = (
        "baidu/ernie-5.5-flash-preview:free,"
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free,"
        "nvidia/nemotron-3.5-super-vl:free,"
        "recursive/flint-v1.0:free"
    )

    @property
    def openrouter_model_list(self) -> list[str]:
        return [m.strip() for m in self.OPENROUTER_MODELS.split(",") if m.strip()]

    # Web search for live company / interview research
    TAVILY_API_KEY: Optional[str] = None

    # Security
    ADMIN_USER_IDS: set[UUID] = Field(default_factory=set)
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Code execution
    DOCKER_ENABLED: bool = True
    CODE_EXECUTION_TIMEOUT: int = 30
    # Fallback to running code locally when Docker is unavailable (local dev only)
    LOCAL_CODE_EXECUTION_FALLBACK: bool = True

    @property
    def has_ai_provider(self) -> bool:
        """True when at least one AI key is a real (non-placeholder) key."""
        placeholders = {
            "",
            "your-openai-api-key",
            "your-anthropic-api-key",
            "your-opencode-api-key",
            "your-groq-api-key",
            "your-gemini-api-key",
            "your-openrouter-api-key",
            "changeme",
        }

        def usable(value: Optional[str]) -> bool:
            return bool(value) and value.strip().lower() not in placeholders

        return (
            usable(self.GROQ_API_KEY)
            or usable(self.GEMINI_API_KEY)
            or usable(self.OPENROUTER_API_KEY)
            or usable(self.OPENCODE_API_KEY)
            or usable(self.OPENAI_API_KEY)
            or usable(self.ANTHROPIC_API_KEY)
        )

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = 'ignore'


# @lru_cache()
def get_settings() -> Settings:
    return Settings()
