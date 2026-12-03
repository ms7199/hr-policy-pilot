"""Settings loaded from environment variables.

This is the only module that reads the environment. Everything else receives a
`Settings` object (via `get_settings()` or FastAPI dependencies).
"""

import re
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

AppEnv = Literal["local", "test", "prod"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

_PLACEHOLDER_SECRETS = {"generate-with-openssl-rand-hex-32", "change-me"}
_COMMIT_HASH = re.compile(r"[0-9a-f]{40}")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---------- App ----------
    app_env: AppEnv = "local"
    app_name: str = "policypilot"
    log_level: LogLevel = "INFO"
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # ---------- Database ----------
    database_url: SecretStr
    database_migration_url: SecretStr | None = None
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_connect_timeout_seconds: float = Field(default=5.0, gt=0)

    # ---------- Auth ----------
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=60, ge=1)
    invite_expire_hours: int = Field(default=168, ge=1)
    # Frontend page that accepts invites; the token is appended as ?token=...
    invite_url_base: str = "http://localhost:5173/accept-invite"
    # Password given to seeded demo accounts. Only used when APP_ENV=local.
    demo_password: SecretStr | None = None
    # One-click "Try as employee / as HR" logins into the seeded demo accounts, no password.
    # Off by default, and refused in prod until demo accounts are made read-only.
    demo_login_enabled: bool = False
    demo_employee_email: str = "aditya.nair@zentrova.example"
    demo_hr_email: str = "hr.admin@zentrova.example"

    # ---------- LLM ----------
    llm_provider: Literal["groq", "fake"] = "groq"
    groq_api_key: SecretStr | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    llm_max_retries: int = Field(default=3, ge=0)
    llm_retry_backoff_seconds: float = Field(default=1.0, ge=0)
    llm_max_backoff_seconds: float = Field(default=8.0, ge=0)
    llm_temperature: float = Field(default=0.0, ge=0, le=2)
    llm_max_output_tokens: int = Field(default=700, ge=50)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    # /health/llm makes a real call; reuse its result for this long
    llm_health_cache_seconds: float = Field(default=60.0, ge=0)

    # ---------- Local models ----------
    embedding_model: str = "BAAI/bge-m3"
    # Hugging Face commit hashes: a moving branch like "main" would silently change the
    # vectors, so prod refuses anything that is not a full 40-character hash.
    embedding_model_revision: str = "5617a9f61b028005a4858fdac845db406aefb181"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_model_revision: str = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    model_device: Literal["cpu", "cuda", "mps"] = "cpu"
    # "fake" = deterministic hash vectors for tests/CI (no model download)
    embedder_backend: Literal["bge", "fake"] = "bge"
    embedding_batch_size: int = Field(default=16, ge=1)
    reranker_backend: Literal["bge", "fake"] = "bge"
    reranker_batch_size: int = Field(default=8, ge=1)
    # question + passage are cut to this many tokens before scoring
    reranker_max_tokens: int = Field(default=512, ge=64)
    # Load models at startup (prod) instead of on first use (dev: fast reloads)
    preload_models: bool = False

    # ---------- Retrieval ----------
    keyword_top_k: int = Field(default=30, ge=1)
    vector_top_k: int = Field(default=30, ge=1)
    rrf_k: int = Field(default=60, ge=1)
    # Eval (docs/eval-history.md): fused hit@5 is 98%, so 10 candidates lose nothing and
    # cut reranker CPU time 4x versus 40
    rerank_candidates: int = Field(default=10, ge=1)
    rerank_top_n: int = Field(default=6, ge=1)
    # 0.2: keeps 61/65 answerable, rejects 5/5 unanswerable (0.3 kept only 57/65)
    rerank_threshold: float = Field(default=0.2, ge=0, le=1)
    # HNSW candidate list size per vector search (pgvector default 40); higher = better recall
    hnsw_ef_search: int = Field(default=100, ge=1, le=1000)
    max_query_chars: int = Field(default=500, ge=10)

    # ---------- Ingestion ----------
    max_upload_mb: int = Field(default=20, ge=1)
    allowed_extensions: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["pdf", "docx"]
    )
    chunker_version: str = "v1"
    max_chunk_words: int = Field(default=300, ge=50)
    ocr_enabled: bool = True

    # ---------- Storage ----------
    storage_backend: Literal["local", "supabase"] = "local"
    local_storage_path: str = "/app/storage"
    supabase_url: str | None = None
    supabase_service_key: SecretStr | None = None
    supabase_bucket: str = "policies"

    # ---------- Rate limiting ----------
    rate_limit_enabled: bool = True
    rate_limit_auth: str = "10/minute"
    rate_limit_chat: str = "20/minute"
    rate_limit_upload: str = "10/minute"

    # ---------- Observability ----------
    sentry_dsn: SecretStr | None = None
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"

    # ------------------------------------------------------------------ validators
    @field_validator("cors_origins", "allowed_extensions", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("allowed_extensions")
    @classmethod
    def _normalise_extensions(cls, value: list[str]) -> list[str]:
        return [ext.lower().lstrip(".") for ext in value]

    @field_validator(
        "groq_api_key",
        "sentry_dsn",
        "langfuse_secret_key",
        "supabase_service_key",
        "demo_password",
        mode="before",
    )
    @classmethod
    def _empty_secret_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def _check_production_safety(self) -> "Settings":
        if self.app_env != "prod":
            return self
        secret = self.jwt_secret.get_secret_value()
        if len(secret) < 32 or secret in _PLACEHOLDER_SECRETS:
            raise ValueError("JWT_SECRET must be a random value of at least 32 characters in prod")
        if self.demo_login_enabled:
            raise ValueError(
                "DEMO_LOGIN_ENABLED is not allowed in prod yet: demo accounts are not read-only"
            )
        for name in ("embedding_model_revision", "reranker_model_revision"):
            if not _COMMIT_HASH.fullmatch(getattr(self, name)):
                raise ValueError(f"{name.upper()} must be a full commit hash in prod")
        if self.llm_provider == "groq" and self.groq_api_key is None:
            raise ValueError("GROQ_API_KEY is required in prod when LLM_PROVIDER=groq")
        if self.storage_backend == "supabase" and not (
            self.supabase_url and self.supabase_service_key
        ):
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY are required for supabase")
        return self

    # ------------------------------------------------------------------ helpers
    @property
    def is_prod(self) -> bool:
        return self.app_env == "prod"

    @property
    def json_logs(self) -> bool:
        """JSON logs everywhere except local development (readable console output)."""
        return self.app_env != "local"


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process."""
    return Settings()  # required values (DATABASE_URL, JWT_SECRET) come from the environment
