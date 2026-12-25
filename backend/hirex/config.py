"""Central configuration. Every value comes from the environment (backend/.env is loaded)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env", override=False)


def _list(name: str, default: str = "") -> list[str]:
    return [v.strip().strip('"').strip("'") for v in os.getenv(name, default).split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017/hirex")
    # "qdrant" (default, local dev and Docker) or "atlas" (MongoDB Atlas Vector Search: one database for everything)
    vector_store: str = os.getenv("VECTOR_STORE", "qdrant").strip().lower()
    qdrant_url: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    # Atlas replica-set discovery from a cold container can take several seconds; local Mongo answers at once.
    mongo_timeout_ms: int = int(os.getenv("MONGO_TIMEOUT_MS", "4000"))
    qdrant_api_key: str | None = os.getenv("QDRANT_API_KEY") or None      # Qdrant Cloud; empty for local
    # Set by AWS Lambda itself. When present, analyses are dispatched as asynchronous self-invocations.
    lambda_function: str | None = os.getenv("AWS_LAMBDA_FUNCTION_NAME") or None
    kafka_bootstrap: str = os.getenv("KAFKA_BOOTSTRAP", "")          # empty → in-process background analyses
    kafka_partitions: int = int(os.getenv("KAFKA_PARTITIONS", "6"))  # max useful analysis workers
    storage_dir: Path = Path(os.getenv("STORAGE_DIR", str(BACKEND_DIR / "data" / "resumes")))
    # Shared secret between the Next.js server and this service. Empty = dev mode (no check).
    service_token: str = os.getenv("HIREX_SERVICE_TOKEN", "")

    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    llm_provider: str = os.getenv("LLM_PROVIDER", "gemini").lower()  # gemini | none
    gemini_keys: list[str] = field(default_factory=lambda: list(dict.fromkeys(
        _list("GEMINI_API_KEYS") + _list("GEMINI_API_KEY"))))
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    gemini_fallback_models: list[str] = field(default_factory=lambda: _list(
        "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite"))
    gemini_timeout_s: float = float(os.getenv("GEMINI_REQUEST_TIMEOUT", "45"))

    # Additional OpenAI-compatible providers, tried in LLM_PROVIDERS order when the previous one fails or
    # runs out of quota. Each is used only if its key is set. Model names are configurable because
    # providers rename models often; check each provider's model list.
    llm_providers: list[str] = field(default_factory=lambda: _list("LLM_PROVIDERS", "gemini,openrouter,xai,groq"))
    openrouter_keys: list[str] = field(default_factory=lambda: list(dict.fromkeys(
        _list("OPENROUTER_API_KEYS") + _list("OPENROUTER_API_KEY"))))
    openrouter_models: list[str] = field(default_factory=lambda: _list(
        "OPENROUTER_MODELS", "google/gemini-2.5-flash,meta-llama/llama-3.3-70b-instruct"))
    xai_keys: list[str] = field(default_factory=lambda: list(dict.fromkeys(
        _list("XAI_API_KEYS") + _list("XAI_API_KEY") + _list("GROK_API_KEY"))))
    xai_models: list[str] = field(default_factory=lambda: _list("XAI_MODELS", "grok-3-mini"))
    groq_keys: list[str] = field(default_factory=lambda: list(dict.fromkeys(
        _list("GROQ_API_KEYS") + _list("GROQ_API_KEY"))))
    groq_models: list[str] = field(default_factory=lambda: _list("GROQ_MODELS", "llama-3.3-70b-versatile"))
    compat_timeout_s: float = float(os.getenv("LLM_REQUEST_TIMEOUT", "60"))
    llm_cache: bool = os.getenv("LLM_CACHE", "on").lower() not in ("off", "0", "false", "no")  # off: always call the model

    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    # Pipeline version is stored with every analysis so stale results can be detected.
    pipeline_version: str = "hirex-analysis/2.3"
    # LLM answers are cached per prompt version, not per pipeline version: deterministic post-processing changes
    # (like 2.3's job-description echo flags) must not invalidate model answers. Bump this when any prompt changes.
    prompt_version: str = "hirex-analysis/2.2"

    @property
    def llm_enabled(self) -> bool:
        """False only when explicitly disabled (LLM_PROVIDER=none) or no provider has a key."""
        if self.llm_provider == "none":
            return False
        return bool(self.gemini_keys or self.openrouter_keys or self.xai_keys or self.groq_keys)


settings = Settings()
