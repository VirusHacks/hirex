"""
Gemini client.

Adapted from gen-ed/backend/src/config.py (GeminiAPIModel): it keeps round-robin key
rotation, retries with backoff on 429/5xx/timeouts, and the model fallback chain. HireX
changes:
  * a system instruction is sent separately from untrusted user content;
  * `generate_json` validates the output against a Pydantic model, with one bounded
    repair attempt;
  * when no key is configured, `LLMUnavailable` is raised. Callers fall back to
    deterministic logic and record that in the output. Nothing is faked.
"""

from __future__ import annotations

import itertools
import json
import logging
import random
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Type, TypeVar

from pydantic import BaseModel, ValidationError

from .config import settings

log = logging.getLogger("hirex.llm")
API_BASE = "https://generativelanguage.googleapis.com/v1beta"
RETRYABLE = {429, 500, 502, 503, 504}
T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(RuntimeError):
    """No provider configured, or every model/key failed."""


class _KeyPool:
    def __init__(self, keys: list[str]):
        self._keys = list(keys)
        self._counter = itertools.count()
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._keys)

    def next(self) -> tuple[int, str]:
        with self._lock:
            i = next(self._counter) % len(self._keys)
        return i, self._keys[i]


class _APIError(Exception):
    def __init__(self, status: int, message: str, retryable: bool):
        super().__init__(f"HTTP {status}: {message}")
        self.status, self.retryable = status, retryable


def _strip_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    return t.strip()


class GeminiClient:
    def __init__(self) -> None:
        self.pool = _KeyPool(settings.gemini_keys) if settings.gemini_keys else None
        self.chain = list(dict.fromkeys([settings.gemini_model, *settings.gemini_fallback_models]))
        self.stats = {"calls": 0, "failures": 0}
        # Circuit breaker: a model whose quota is exhausted on several keys is skipped for a while,
        # instead of burning retries on every call.
        self._quota_hits: dict[str, set[int]] = {}
        self._cooldown_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def _active_chain(self) -> list[str]:
        now = time.monotonic()
        live = [m for m in self.chain if self._cooldown_until.get(m, 0) <= now]
        return live or self.chain[-1:]

    def _note_quota(self, model: str, key_idx: int) -> None:
        with self._lock:
            hits = self._quota_hits.setdefault(model, set())
            hits.add(key_idx)
            if len(hits) >= min(3, len(self.pool)):
                self._cooldown_until[model] = time.monotonic() + 600
                self._quota_hits[model] = set()
                log.warning("gemini model %s quota exhausted on %d keys; skipping it for 10 min", model, len(hits))

    @property
    def available(self) -> bool:
        return settings.llm_enabled and self.pool is not None

    def _call(self, model: str, key: str, body: dict) -> dict:
        req = urllib.request.Request(
            f"{API_BASE}/models/{model}:generateContent",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=settings.gemini_timeout_s) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                detail = json.loads(e.read()).get("error", {}).get("message", "")
            except Exception:
                detail = str(e.reason)
            # "no longer available to new users" is per key/project: another key may still serve the model.
            key_specific_404 = e.code == 404 and "new users" in detail.lower()
            raise _APIError(e.code, detail[:200],
                            e.code in RETRYABLE or e.code in (401, 403) or key_specific_404) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise _APIError(0, f"network: {e}", True) from None

    @staticmethod
    def _text(data: dict) -> str:
        cands = data.get("candidates") or []
        if not cands:
            raise _APIError(200, f"blocked: {(data.get('promptFeedback') or {}).get('blockReason')}", False)
        parts = (cands[0].get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text.strip():
            raise _APIError(200, f"empty (finishReason={cands[0].get('finishReason')})", True)
        return text

    def generate(self, prompt: str, *, system: str | None = None, json_mode: bool = False,
                 temperature: float = 0.1, max_tokens: int = 4096) -> tuple[str, str]:
        """Return (text, model_used). Raises LLMUnavailable."""
        if not self.available:
            raise LLMUnavailable("LLM provider not configured (set LLM_PROVIDER=gemini and GEMINI_API_KEY)")
        last: Exception | None = None
        attempts = max(3, min(len(self.pool), 5))
        for model in self._active_chain():
            cfg: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": max(max_tokens, 2048)}
            if json_mode:
                cfg["responseMimeType"] = "application/json"
            if model.startswith("gemini-3"):
                cfg["thinkingConfig"] = {"thinkingLevel": "low"}
            body: dict[str, Any] = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                                    "generationConfig": cfg}
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
            overloads = 0
            for attempt in range(attempts):
                idx, key = self.pool.next()
                t0 = time.monotonic()
                self.stats["calls"] += 1
                try:
                    text = self._text(self._call(model, key, body))
                    log.info("gemini ok model=%s key#%d %.1fs", model, idx, time.monotonic() - t0)
                    return (_strip_fences(text) if json_mode else text), model
                except _APIError as e:
                    last = e
                    self.stats["failures"] += 1
                    log.warning("gemini fail model=%s key#%d attempt=%d: %s", model, idx, attempt + 1, e)
                    if e.status in (400, 404) and not e.retryable:
                        break
                    if e.status == 429 and "quota" in str(e).lower():
                        self._note_quota(model, idx)
                        if self._cooldown_until.get(model, 0) > time.monotonic():
                            break
                    if not e.retryable:
                        raise LLMUnavailable(str(e)) from None
                    if e.status == 0 or e.status >= 500:
                        overloads += 1
                        if overloads >= 2:
                            break
                    time.sleep(min(0.5 * 2 ** attempt, 6.0) * (0.5 + random.random()))
        raise LLMUnavailable(f"all models failed: {last}")

    def generate_json(self, prompt: str, model_cls: Type[T], *, system: str | None = None,
                      temperature: float = 0.1, max_tokens: int = 4096) -> tuple[T, str]:
        """Generate and validate against `model_cls`, with one repair attempt on invalid output."""
        text, model = self.generate(prompt, system=system, json_mode=True,
                                    temperature=temperature, max_tokens=max_tokens)
        try:
            return model_cls.model_validate_json(text), model
        except ValidationError as e:
            log.warning("schema validation failed (%s); repairing once", e.error_count())
            repair = (f"{prompt}\n\nYour previous answer did not match the required JSON schema. "
                      f"Errors: {str(e)[:800]}\nReturn ONLY corrected JSON.")
            text, model = self.generate(repair, system=system, json_mode=True,
                                        temperature=0.0, max_tokens=max_tokens)
            return model_cls.model_validate_json(text), model


llm = GeminiClient()
