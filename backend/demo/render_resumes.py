"""Render the fictional candidates in dataset.py to PDF résumés (three layouts to exercise the parser)."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.colors import white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .dataset import CANDIDATES

OUT = Path(__file__).resolve().parent / "resumes"

HEADINGS = {
    "classic": {"summary": "SUMMARY", "experience": "EXPERIENCE", "projects": "PROJECTS", "skills": "SKILLS",
                "education": "EDUCATION", "certifications": "CERTIFICATIONS", "achievements": "ACHIEVEMENTS"},
    "compact": {"summary": "Profile:", "experience": "Work Experience:", "projects": "Personal Projects:",
                "skills": "Technical Skills:", "education": "Education:", "certifications": "Certifications:",
                "achievements": "Awards:"},
    "modern": {"summary": "About Me", "experience": "Professional Experience", "projects": "Selected Projects",
               "skills": "Tech Stack", "education": "Academics", "certifications": "Certificates",
               "achievements": "Accomplishments"},
}
ORDER = {
    "classic": ["summary", "experience", "projects", "skills", "education", "certifications", "achievements"],
    "compact": ["summary", "skills", "experience", "projects", "education", "certifications", "achievements"],
    "modern": ["summary", "skills", "experience", "projects", "achievements", "certifications", "education"],
}


def _esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(c: dict, path: Path, override: dict | None = None) -> Path:
    c = {**c, **(override or {})}
    layout = c.get("layout", "classic")
    name_s = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=17, leading=21)
    contact_s = ParagraphStyle("contact", fontName="Helvetica", fontSize=9, leading=12)
    head_s = ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=11 if layout != "modern" else 12,
                            leading=15, spaceBefore=8, spaceAfter=2)
    body_s = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=12.5)
    role_s = ParagraphStyle("role", fontName="Helvetica-Bold", fontSize=9.5, leading=12.5, spaceBefore=3)
    bullet = {"classic": "•", "compact": "-", "modern": "•"}[layout]

    story = [Paragraph(_esc(c["name"]), name_s),
             Paragraph(_esc(" | ".join([c["email"], c["phone"], *c.get("links", [])])), contact_s)]
    for sec in ORDER[layout]:
        content = c.get(sec)
        if not content:
            continue
        story.append(Paragraph(HEADINGS[layout][sec], head_s))
        if sec == "summary":
            story.append(Paragraph(_esc(content), body_s))
        elif sec == "skills":
            story.append(Paragraph(_esc(content), body_s))
        elif sec == "education":
            story.append(Paragraph(_esc(content), body_s))
        elif sec == "experience":
            for k, (title, org, dates, bullets) in enumerate(content):
                story.append(Paragraph(_esc(f"{title}, {org} ({dates})"), role_s))
                for b in bullets:
                    story.append(Paragraph(_esc(f"{bullet} {b}"), body_s))
                if k == 0 and c.get("hidden_text"):
                    # Demo of a real "résumé hack": white text, invisible on the page, present in the PDF text layer.
                    story.append(Paragraph(_esc(f"{bullet} {c['hidden_text']}"),
                                           ParagraphStyle("hidden", parent=body_s, textColor=white)))
        elif sec == "projects":
            for title, desc in content:
                story.append(Paragraph(_esc(f"{bullet} {title}: {desc}"), body_s))
        else:  # certifications / achievements
            for item in content:
                story.append(Paragraph(_esc(f"{bullet} {item}"), body_s))
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm,
                      bottomMargin=15 * mm, title=f"Résumé — {c['name']} (fictional)").build(story)
    return path


def render_all() -> dict[str, Path]:
    out = {}
    for c in CANDIDATES:
        out[c["key"]] = render(c, OUT / f"{c['key']}.pdf")
        if c.get("v2"):
            out[c["key"] + "_v2"] = render(c, OUT / f"{c['key']}_v2.pdf", c["v2"])
    return out


if __name__ == "__main__":
    for k, p in render_all().items():
        print(k, p)
