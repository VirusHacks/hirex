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

import hashlib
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


class OpenAICompatProvider:
    """OpenAI-style /chat/completions provider (OpenRouter, xAI Grok, Groq). Rotates keys; tries models in order."""

    def __init__(self, name: str, base_url: str, keys: list[str], models: list[str], extra_headers: dict | None = None):
        self.name, self.base_url, self.models = name, base_url.rstrip("/"), models
        self.pool = _KeyPool(keys)
        self.extra_headers = extra_headers or {}

    def _post(self, key: str, body: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=json.dumps(body).encode(), method="POST",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                     "User-Agent": "hirex-ai-service", **self.extra_headers})
        try:
            with urllib.request.urlopen(req, timeout=settings.compat_timeout_s) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read()).get("error", {})
                detail = err.get("message", "") if isinstance(err, dict) else str(err)
            except Exception:
                detail = str(e.reason)
            raise _APIError(e.code, detail[:200], e.code in RETRYABLE or e.code in (401, 403)) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise _APIError(0, f"network: {e}", True) from None

    def generate(self, prompt: str, *, system: str | None, json_mode: bool, temperature: float,
                 max_tokens: int, stats: dict) -> tuple[str, str]:
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        last: Exception | None = None
        for model in self.models:
            body: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature,
                                    "max_tokens": max(max_tokens, 8192), "seed": 20261224}
            if json_mode:
                body["response_format"] = {"type": "json_object"}
            for attempt in range(max(2, min(len(self.pool), 4))):
                idx, key = self.pool.next()
                stats["calls"] += 1
                try:
                    data = self._post(key, body)
                    choice = (data.get("choices") or [{}])[0]
                    if choice.get("finish_reason") == "length":
                        raise _APIError(200, "truncated (finish_reason=length)", True)
                    text = (choice.get("message") or {}).get("content") or ""
                    if not text.strip():
                        raise _APIError(200, "empty response", True)
                    log.info("%s ok model=%s key#%d", self.name, model, idx)
                    return (_strip_fences(text) if json_mode else text), f"{self.name}:{model}"
                except _APIError as e:
                    last = e
                    stats["failures"] += 1
                    log.warning("%s fail model=%s key#%d attempt=%d: %s", self.name, model, idx, attempt + 1, e)
                    if e.status == 400 and json_mode and "response_format" in body:
                        body.pop("response_format")  # some models reject JSON mode; the schema check still applies
                        continue
                    if e.status in (400, 404) and not e.retryable:
                        break
                    if not e.retryable:
                        break
                    time.sleep(min(0.5 * 2 ** attempt, 4.0) * (0.5 + random.random()))
        raise LLMUnavailable(f"{self.name}: all models failed: {last}")


def _compat_providers() -> dict[str, OpenAICompatProvider]:
    out = {}
    if settings.openrouter_keys:
        out["openrouter"] = OpenAICompatProvider("openrouter", "https://openrouter.ai/api/v1", settings.openrouter_keys,
                                                 settings.openrouter_models, {"X-Title": "HireX"})
    if settings.xai_keys:
        out["xai"] = OpenAICompatProvider("xai", "https://api.x.ai/v1", settings.xai_keys, settings.xai_models)
    if settings.groq_keys:
        out["groq"] = OpenAICompatProvider("groq", "https://api.groq.com/openai/v1", settings.groq_keys,
                                           settings.groq_models)
    return out


class GeminiClient:
    def __init__(self) -> None:
        self.pool = _KeyPool(settings.gemini_keys) if settings.gemini_keys else None
        self.chain = list(dict.fromkeys([settings.gemini_model, *settings.gemini_fallback_models]))
        self.providers = _compat_providers()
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
        return settings.llm_enabled and (self.pool is not None or bool(self.providers))

    def provider_order(self) -> list[str]:
        """Configured providers that actually have keys, in LLM_PROVIDERS order."""
        have = {"gemini"} if self.pool is not None else set()
        have |= set(self.providers)
        return [p for p in settings.llm_providers if p in have]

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
        if cands[0].get("finishReason") == "MAX_TOKENS":
            raise _APIError(200, "truncated (finishReason=MAX_TOKENS)", True)
        if not text.strip():
            raise _APIError(200, f"empty (finishReason={cands[0].get('finishReason')})", True)
        return text

    # ------------------------------------------------------------------ determinism harness
    # Every judging call is cached by the exact (system, prompt, mode, pipeline version), so an identical
    # input always yields the identical output, across runs and restarts. Combined with temperature 0 and a
    # fixed seed, re-analysing an unchanged résumé reproduces the same verdicts and the same score.
    @staticmethod
    def _cache_key(system: str | None, prompt: str, json_mode: bool) -> str:
        raw = json.dumps([settings.prompt_version, system or "", prompt, json_mode], ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _cache_get(self, key: str):
        if not settings.llm_cache:
            return None
        try:
            from .store import db

            return db().llmcache.find_one({"_id": key})
        except Exception:
            return None

    def _cache_put(self, key: str, text: str, model: str) -> None:
        if not settings.llm_cache:
            return
        try:
            from datetime import datetime, timezone

            from .store import db

            db().llmcache.update_one({"_id": key}, {"$setOnInsert": {
                "text": text, "model": model, "pipeline_version": settings.pipeline_version,
                "created_at": datetime.now(timezone.utc)}}, upsert=True)
        except Exception as e:
            log.warning("llm cache write failed: %s", e)

    def generate(self, prompt: str, *, system: str | None = None, json_mode: bool = False,
                 temperature: float = 0.0, max_tokens: int = 4096, cache: bool = True) -> tuple[str, str]:
        """Return (text, model_used). Raises LLMUnavailable. Cached and seeded unless cache=False."""
        key = self._cache_key(system, prompt, json_mode) if cache else None
        if key:
            hit = self._cache_get(key)
            if hit:
                self.stats["cache_hits"] = self.stats.get("cache_hits", 0) + 1
                return hit["text"], hit["model"]
        text, model = self._generate_uncached(prompt, system=system, json_mode=json_mode,
                                              temperature=temperature, max_tokens=max_tokens)
        if key:
            self._cache_put(key, text, model)
        return text, model

    def _generate_uncached(self, prompt: str, *, system: str | None, json_mode: bool, temperature: float,
                           max_tokens: int, exclude: frozenset = frozenset()) -> tuple[str, str]:
        if not self.available:
            raise LLMUnavailable("No LLM provider configured (set GEMINI_API_KEY, OPENROUTER_API_KEY, XAI_API_KEY "
                                 "or GROQ_API_KEY)")
        errors = []
        for name in [p for p in self.provider_order() if p not in exclude]:
            try:
                if name == "gemini":
                    return self._generate_gemini(prompt, system=system, json_mode=json_mode,
                                                 temperature=temperature, max_tokens=max_tokens)
                return self.providers[name].generate(prompt, system=system, json_mode=json_mode,
                                                     temperature=temperature, max_tokens=max_tokens, stats=self.stats)
            except LLMUnavailable as e:
                errors.append(f"{name}: {str(e)[:120]}")
                log.warning("provider %s unavailable, trying next: %s", name, str(e)[:120])
        raise LLMUnavailable("all providers failed: " + " | ".join(errors))

    def _generate_gemini(self, prompt: str, *, system: str | None, json_mode: bool, temperature: float,
                         max_tokens: int) -> tuple[str, str]:
        last: Exception | None = None
        attempts = max(3, min(len(self.pool), 5))
        for model in self._active_chain():
            # Gemini 3 "thinking" tokens count toward maxOutputTokens; a low ceiling truncates the JSON answer.
            cfg: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": max(max_tokens, 8192),
                                   "seed": 20261224}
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

    @staticmethod
    def _normalise_json(text: str):
        """Deterministic clean-up of common harmless format slips before schema validation."""
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            import re as _re

            data = json.loads(_re.sub(r",\s*([}\]])", r"\1", text))  # trailing commas
        if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
            data = data[0]  # model wrapped the object in a one-element list
        return data

    def generate_json(self, prompt: str, model_cls: Type[T], *, system: str | None = None,
                      temperature: float = 0.0, max_tokens: int = 4096, cache: bool = True) -> tuple[T, str]:
        """Generate and validate against `model_cls`, with one repair attempt on invalid output.
        Only outputs that pass validation are cached, so a bad response is never replayed."""
        key = self._cache_key(system, prompt, True) if cache else None
        if key:
            hit = self._cache_get(key)
            if hit:
                try:
                    parsed = model_cls.model_validate(self._coerce(self._normalise_json(hit["text"]), model_cls))
                    self.stats["cache_hits"] = self.stats.get("cache_hits", 0) + 1
                    return parsed, hit["model"]
                except (ValidationError, ValueError):
                    self._cache_delete(key)  # stale/invalid entry from an older version
        text, model = self._generate_uncached(prompt, system=system, json_mode=True,
                                              temperature=temperature, max_tokens=max_tokens)
        try:
            parsed = model_cls.model_validate(self._coerce(self._normalise_json(text), model_cls))
        except (ValidationError, ValueError) as e:
            log.warning("invalid LLM output (%s); repairing once", type(e).__name__)
            repair = (f"{prompt}\n\nYour previous answer did not match the required JSON schema. "
                      f"Errors: {str(e)[:800]}\nReturn ONLY corrected JSON.")
            text, model = self._generate_uncached(repair, system=system, json_mode=True,
                                                  temperature=0.0, max_tokens=max_tokens)
            try:
                parsed = model_cls.model_validate(self._coerce(self._normalise_json(text), model_cls))
            except (ValidationError, ValueError):
                # Escalate: a provider that keeps producing invalid output is skipped for this prompt.
                failed = model.split(":", 1)[0] if ":" in model else "gemini"
                log.warning("provider %s produced invalid output twice; escalating to the next provider", failed)
                text, model = self._generate_uncached(prompt, system=system, json_mode=True, temperature=0.0,
                                                      max_tokens=max_tokens, exclude=frozenset({failed}))
                parsed = model_cls.model_validate(self._coerce(self._normalise_json(text), model_cls))  # raises → fallback
        if key:
            self._cache_put(key, text, model)
        return parsed, model

    @staticmethod
    def _coerce(data, model_cls):
        """A bare list where the schema expects {"<list field>": [...]} is wrapped deterministically."""
        if isinstance(data, list):
            list_fields = [n for n, f in model_cls.model_fields.items() if str(f.annotation).startswith("list")]
            if "verdicts" in list_fields and all(isinstance(x, dict) and "requirement_id" in x for x in data):
                return {"verdicts": data}
            if len(list_fields) == 1:
                return {list_fields[0]: data}
        return data

    def _cache_delete(self, key: str) -> None:
        try:
            from .store import db

            db().llmcache.delete_one({"_id": key})
        except Exception:
            pass


llm = GeminiClient()
