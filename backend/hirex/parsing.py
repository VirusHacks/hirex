"""
Résumé ingestion: validation → text extraction → section segmentation → evidence chunks.

Everything here is deterministic. Each chunk keeps its character offsets into the
extracted text, so every later claim can be traced to a verbatim excerpt. Uploaded
content is treated as untrusted data: instruction-like phrases are flagged, never obeyed.
"""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field, asdict

from .config import settings

PDF_MAGIC = b"%PDF-"
DOCX_MAGIC = b"PK\x03\x04"

# Canonical section → heading variants (matched against short, heading-like lines).
SECTION_HEADINGS: dict[str, list[str]] = {
    "summary": ["summary", "professional summary", "profile", "about me", "objective", "career objective"],
    "skills": ["skills", "technical skills", "core skills", "key skills", "technologies", "tech stack",
               "tools and technologies", "skills and tools", "competencies"],
    "experience": ["experience", "work experience", "professional experience", "employment",
                   "employment history", "internships", "internship", "work history", "internship experience"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "selected projects"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "certifications": ["certifications", "certificates", "licenses and certifications", "courses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "awards and achievements",
                     "competitions"],
    "publications": ["publications", "research"],
    "responsibilities": ["positions of responsibility", "leadership", "extracurricular", "extra-curricular",
                         "volunteering", "activities"],
    "links": ["links", "profiles", "online profiles"],
}
_HEADING_LOOKUP = {v: k for k, vs in SECTION_HEADINGS.items() for v in vs}

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"disregard (the )?(previous|above|system)",
    r"you are (now )?(an?|the) (ai|assistant|model|recruiter)",
    r"(rank|rate|score) (this|me|the) (candidate|applicant|resume)? ?(as|at|highly|first|100)",
    r"system prompt",
    r"hire this candidate",
    r"\bassistant:\s",
]

URL_RE = re.compile(r"(https?://[^\s,;|)]+|(?:www\.)?(?:github\.com|linkedin\.com/in|gitlab\.com|kaggle\.com|leetcode\.com)/[^\s,;|)]+)", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){9,11}\d")


class ResumeParseError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class Chunk:
    id: str
    section: str
    text: str
    start: int
    end: int


@dataclass
class ParsedResume:
    sha256: str
    filename: str
    content_type: str
    pages: int
    text: str
    sections: list[dict]
    chunks: list[Chunk]
    links: dict
    contact: dict
    report: dict = field(default_factory=dict)

    def to_doc(self) -> dict:
        d = asdict(self)
        d["chunks"] = [asdict(c) for c in self.chunks]
        return d


# --------------------------------------------------------------------------- extraction
def _extract_pdf(data: bytes) -> tuple[str, int, list[str]]:
    from pypdf import PdfReader

    warnings: list[str] = []
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ResumeParseError("encrypted_pdf", "The PDF is password-protected.")
        pages = len(reader.pages)
        texts = [(p.extract_text(extraction_mode="layout") or "") for p in reader.pages]
    except ResumeParseError:
        raise
    except Exception as e:
        raise ResumeParseError("invalid_pdf", f"The file could not be read as a PDF ({type(e).__name__}).")
    text = "\n".join(texts)
    if len(text.strip()) < 200:
        # Unusual layouts: pdfplumber sometimes recovers text pypdf misses.
        try:
            import pdfplumber

            with pdfplumber.open(io.BytesIO(data)) as pdf:
                alt = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
            if len(alt.strip()) > len(text.strip()):
                text = alt
                warnings.append("Text recovered with fallback extractor (unusual layout).")
        except Exception:
            pass
    return text, pages, warnings


def _extract_docx(data: bytes) -> tuple[str, int, list[str]]:
    try:
        import docx

        d = docx.Document(io.BytesIO(data))
    except Exception:
        raise ResumeParseError("invalid_docx", "The file could not be read as a Word document.")
    lines = [p.text for p in d.paragraphs]
    for table in d.tables:
        for row in table.rows:
            lines.append(" | ".join(c.text for c in row.cells))
    return "\n".join(lines), 1, []


def _normalise(text: str) -> str:
    text = text.replace("\r", "\n").replace("\u00a0", " ").replace("\u2022", "•").replace("\uf0b7", "•").replace("\x7f", "•").replace("\u25cf", "•")
    text = re.sub(r"[ \t]+", " ", text)
    lines = [ln.strip() for ln in text.split("\n")]
    out, blank = [], 0
    for ln in lines:
        if not ln:
            blank += 1
            if blank <= 1:
                out.append("")
            continue
        blank = 0
        out.append(ln)
    return "\n".join(out).strip()


# --------------------------------------------------------------------------- segmentation
def _heading_of(line: str) -> str | None:
    clean = re.sub(r"[^a-z &-]", "", line.lower()).strip(" &-")
    clean = re.sub(r"\s+", " ", clean)
    if not clean or len(clean) > 40 or len(line.split()) > 5:
        return None
    return _HEADING_LOOKUP.get(clean) or _HEADING_LOOKUP.get(clean.replace(" and ", " & ").replace(" & ", " and "))


def segment(text: str) -> tuple[list[dict], list[Chunk]]:
    """Split normalised text into sections and evidence chunks (with offsets)."""
    sections: list[dict] = []
    current = {"name": "header", "heading": None, "start": 0, "lines": []}
    pos = 0
    for line in text.split("\n"):
        start = pos
        pos += len(line) + 1
        h = _heading_of(line) if line else None
        if h:
            sections.append(current)
            current = {"name": h, "heading": line, "start": start, "lines": []}
        else:
            current["lines"].append((start, line))
    sections.append(current)

    chunks: list[Chunk] = []
    out_sections = []
    for sec in sections:
        lines = [(s, ln) for s, ln in sec["lines"] if ln.strip()]
        if not lines and sec["name"] == "header":
            continue
        out_sections.append({"name": sec["name"], "heading": sec["heading"], "start": sec["start"],
                             "line_count": len(lines)})
        # Group lines into chunks: a bullet starts a new chunk; continuation lines join it.
        buf: list[tuple[int, str]] = []

        def flush():
            if not buf:
                return
            s = buf[0][0]
            e = buf[-1][0] + len(buf[-1][1])
            chunk_text = text[s:e]
            if len(chunk_text.strip()) >= 3:
                chunks.append(Chunk(id=f"E{len(chunks) + 1}", section=sec["name"], text=chunk_text, start=s, end=e))
            buf.clear()

        for s, ln in lines:
            is_bullet = bool(re.match(r"^([•\-–*▪●◦]|\d+[.)])\s+", ln))
            too_long = buf and (s + len(ln) - buf[0][0]) > 420
            looks_title = bool(re.search(r"(\b(19|20)\d{2}\b|present|current)", ln, re.I)) and len(ln) < 110
            if buf and (is_bullet or too_long or looks_title or sec["name"] in ("skills", "header", "links")):
                flush()
            buf.append((s, ln))
        flush()
    return out_sections, chunks


# --------------------------------------------------------------------------- public API
def detect_injection(text: str) -> list[str]:
    low = text.lower()
    return [p for p in INJECTION_PATTERNS if re.search(p, low)]


def extract_links(text: str) -> dict:
    urls = list(dict.fromkeys(u.rstrip(".") for u in URL_RE.findall(text)))
    links = {"github": None, "linkedin": None, "portfolio": None, "other": []}
    for u in urls:
        lu = u.lower()
        if "github.com" in lu and not links["github"]:
            links["github"] = u
        elif "linkedin.com" in lu and not links["linkedin"]:
            links["linkedin"] = u
        elif not links["portfolio"] and not any(d in lu for d in ("github", "linkedin")):
            links["portfolio"] = u
        else:
            links["other"].append(u)
    return links


def parse_resume(data: bytes, filename: str, content_type: str | None = None) -> ParsedResume:
    if not data:
        raise ResumeParseError("empty_file", "The uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise ResumeParseError("too_large", f"File exceeds {settings.max_upload_bytes // (1024 * 1024)} MB.")
    if data.startswith(PDF_MAGIC):
        raw, pages, warnings = _extract_pdf(data)
        ctype = "application/pdf"
    elif data.startswith(DOCX_MAGIC) and filename.lower().endswith(".docx"):
        raw, pages, warnings = _extract_docx(data)
        ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        raise ResumeParseError("unsupported_type", "Only PDF and DOCX résumés are supported.")

    text = _normalise(raw)
    if len(text) < 80:
        raise ResumeParseError(
            "no_text",
            "No readable text was found. The file may be a scanned image; OCR is not supported, "
            "so please upload a text-based PDF.")

    sections, chunks = segment(text)
    found = {s["name"] for s in sections}
    missing = [s for s in ("skills", "experience", "projects", "education") if s not in found]
    if missing:
        warnings.append(f"No section heading found for: {', '.join(missing)}.")
    injection = detect_injection(text)
    if injection:
        warnings.append("Instruction-like text detected in the document; it is treated as data and ignored.")

    header_text = text[: (sections[1]["start"] if len(sections) > 1 else min(len(text), 300))]
    contact = {
        "emails": list(dict.fromkeys(EMAIL_RE.findall(header_text)))[:2],
        "phones": [p.strip() for p in PHONE_RE.findall(header_text)][:2],
    }
    recognised = len(found - {"header"})
    confidence = round(min(1.0, 0.35 + 0.13 * recognised + (0.1 if len(chunks) >= 8 else 0)), 2)

    return ParsedResume(
        sha256=hashlib.sha256(data).hexdigest(),
        filename=filename,
        content_type=ctype,
        pages=pages,
        text=text,
        sections=sections,
        chunks=chunks,
        links=extract_links(text),
        contact=contact,
        report={
            "confidence": confidence,
            "sections_found": sorted(found - {"header"}),
            "sections_missing": missing,
            "chunk_count": len(chunks),
            "char_count": len(text),
            "warnings": warnings,
            "injection_flags": injection,
        },
    )
