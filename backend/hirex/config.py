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
    qdrant_url: str = os.getenv("QDRANT_URL", "http://localhost:6333")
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

    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    # Pipeline version is stored with every analysis so stale results can be detected.
    pipeline_version: str = "hirex-analysis/2.0"

    @property
    def llm_enabled(self) -> bool:
        return self.llm_provider == "gemini" and bool(self.gemini_keys)


settings = Settings()
