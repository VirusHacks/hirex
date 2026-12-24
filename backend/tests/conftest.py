import io
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_pdf(lines: list[str]) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for ln in lines:
        c.drawString(50, y, ln)
        y -= 16
        if y < 60:
            c.showPage()
            y = 800
    c.save()
    return buf.getvalue()


SAMPLE = [
    "Test Person", "test.person@example.test | +91 90000 99999 | github.com/test-person",
    "SUMMARY", "Backend engineer working on payment systems.",
    "EXPERIENCE", "Software Engineer, Example Pay (2022 - Present)",
    "• Implemented idempotent checkout retries using request keys, eliminating double charges",
    "• Published settlement events to Kafka with an outbox table",
    "PROJECTS", "• LedgerLite: double-entry ledger in Go with PostgreSQL transactions",
    "SKILLS", "Go, PostgreSQL, Kafka, Kubernetes, Terraform",
    "EDUCATION", "B.Tech, Computer Science (2022)",
]


@pytest.fixture(scope="session")
def sample_pdf() -> bytes:
    return make_pdf(SAMPLE)


@pytest.fixture
def no_llm(monkeypatch):
    """Force the deterministic path, as when no provider is configured or the provider is down."""
    from hirex import llm as llm_mod
    from hirex.llm import LLMUnavailable

    def fail(*a, **k):
        raise LLMUnavailable("test: provider disabled")

    monkeypatch.setattr(llm_mod.llm, "generate", fail)
    monkeypatch.setattr(llm_mod.llm, "_generate_uncached", fail)
    monkeypatch.setattr(llm_mod.llm, "_cache_get", lambda key: None)   # never replay cached model output
    return True


def services_up() -> bool:
    try:
        from hirex import vectors
        from hirex.store import db

        db().command("ping")
        return vectors.healthy()
    except Exception:
        return False


requires_services = pytest.mark.skipif(not services_up() or os.getenv("HIREX_SKIP_INTEGRATION"),
                                       reason="MongoDB/Qdrant not running")
