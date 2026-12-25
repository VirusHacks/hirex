"""
Jake Ryan: the sample résumé from Jake Gutierrez's open-source "Jake's Resume" LaTeX template
(https://github.com/jakegut/resume, MIT License, Copyright (c) 2020 Jake Gutierrez). Jake Ryan is the template's
fictional sample person; the content below is the template's own text, verbatim, except the contact line: its links
point at real people's profiles and a real university domain, so they are replaced with placeholders.

Rendered with reportlab in the template's style (serif, small-caps name, ruled sections, right-aligned dates), since
no LaTeX toolchain is assumed. Used by the film as a public, recognisable engineer's résumé.

    python -m demo.jake_resume      # writes demo/resumes/jake.pdf
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent / "resumes" / "jake.pdf"

CONTACT = "123-456-7890 | jake.ryan@example.com | linkedin.com/in/jake-ryan-demo | github.com/jake-ryan-demo"
EDUCATION = [("Southwestern University", "Georgetown, TX", "Bachelor of Arts in Computer Science, Minor in Business", "Aug. 2018 – May 2021"),
             ("Blinn College", "Bryan, TX", "Associate's in Liberal Arts", "Aug. 2014 – May 2018")]
EXPERIENCE = [
    ("Undergraduate Research Assistant", "June 2020 – Present", "Texas A&M University", "College Station, TX", [
        "Developed a REST API using FastAPI and PostgreSQL to store data from learning management systems",
        "Developed a full-stack web application using Flask, React, PostgreSQL and Docker to analyze GitHub data",
        "Explored ways to visualize GitHub collaboration in a classroom setting"]),
    ("Information Technology Support Specialist", "Sep. 2018 – Present", "Southwestern University", "Georgetown, TX", [
        "Communicate with managers to set up campus computers used on campus",
        "Assess and troubleshoot computer problems brought by students, faculty and staff",
        "Maintain upkeep of computers, classroom equipment, and 200 printers across campus"]),
    ("Artificial Intelligence Research Assistant", "May 2019 – July 2019", "Southwestern University", "Georgetown, TX", [
        "Explored methods to generate video game dungeons based off of <i>The Legend of Zelda</i>",
        "Developed a game in Java to test the generated dungeons",
        "Contributed 50K+ lines of code to an established codebase via Git",
        "Conducted a human subject study to determine which video game dungeon generation technique is enjoyable",
        "Wrote an 8-page paper and gave multiple presentations on-campus",
        "Presented virtually to the World Conference on Computational Intelligence"]),
]
PROJECTS = [
    ("Gitlytics", "Python, Flask, React, PostgreSQL, Docker", "June 2020 – Present", [
        "Developed a full-stack web application using with Flask serving a REST API with React as the frontend",
        "Implemented GitHub OAuth to get data from user’s repositories",
        "Visualized GitHub data to show collaboration",
        "Used Celery and Redis for asynchronous tasks"]),
    ("Simple Paintball", "Spigot API, Java, Maven, TravisCI, Git", "May 2018 – May 2020", [
        "Developed a Minecraft server plugin to entertain kids during free time for a previous job",
        "Published plugin to websites gaining 2K+ downloads and an average 4.5/5-star review",
        "Implemented continuous delivery using TravisCI to build the plugin upon new a release",
        "Collaborated with Minecraft server administrators to suggest features and get feedback about the plugin"]),
]
SKILLS = [("Languages", "Java, Python, C/C++, SQL (Postgres), JavaScript, HTML/CSS, R"),
          ("Frameworks", "React, Node.js, Flask, JUnit, WordPress, Material-UI, FastAPI"),
          ("Developer Tools", "Git, Docker, TravisCI, Google Cloud Platform, VS Code, Visual Studio, PyCharm, IntelliJ, Eclipse"),
          ("Libraries", "pandas, NumPy, Matplotlib")]

F, FB, FI = "Times-Roman", "Times-Bold", "Times-Italic"
name_s = ParagraphStyle("n", fontName=FB, fontSize=24, leading=28, alignment=TA_CENTER)
contact_s = ParagraphStyle("c", fontName=F, fontSize=10, leading=13, alignment=TA_CENTER)
sec_s = ParagraphStyle("s", fontName=F, fontSize=13.5, leading=16, spaceBefore=6)
b_s = ParagraphStyle("b", fontName=FB, fontSize=11, leading=13)
i_s = ParagraphStyle("i", fontName=FI, fontSize=10, leading=12)
r_s = ParagraphStyle("r", fontName=F, fontSize=11, leading=13, alignment=2)
ri_s = ParagraphStyle("ri", fontName=FI, fontSize=10, leading=12, alignment=2)
item_s = ParagraphStyle("it", fontName=F, fontSize=10, leading=12.5, leftIndent=26, bulletIndent=14)
W = 7.3 * inch


def smallcaps(text, big, small):
    return "".join(f'<font size="{big}">{w[0]}</font><font size="{small}">{w[1:].upper()}</font> ' for w in text.split()).strip()


def row(l1, r1, l2, r2):
    t = Table([[Paragraph(l1, b_s), Paragraph(r1, r_s)], [Paragraph(l2, i_s), Paragraph(r2, ri_s)]], colWidths=[W * 0.68, W * 0.32])
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return t


def section(title):
    return [Paragraph(smallcaps(title, 13.5, 10.5), sec_s), HRFlowable(width="100%", thickness=0.6, color="black", spaceBefore=1, spaceAfter=4)]


def esc(t):
    return t.replace("&", "&amp;").replace("<i>", "\x00").replace("</i>", "\x01").replace("<", "&lt;").replace(">", "&gt;") \
        .replace("\x00", "<i>").replace("\x01", "</i>")


def render(path: Path = OUT) -> Path:
    story = [Paragraph(smallcaps("Jake Ryan", 24, 18), name_s), Spacer(1, 3), Paragraph(esc(CONTACT), contact_s)]
    story += section("Education")
    for a, b, c, d in EDUCATION:
        story += [row(esc(a), esc(b), esc(c), esc(d)), Spacer(1, 3)]
    story += section("Experience")
    for title, dates, org, loc, items in EXPERIENCE:
        story += [row(esc(title), esc(dates), esc(org), esc(loc))]
        story += [Paragraph(esc(x), item_s, bulletText="•") for x in items] + [Spacer(1, 4)]
    story += section("Projects")
    for name, tech, dates, items in PROJECTS:
        t = Table([[Paragraph(f"<b>{esc(name)}</b> | <i>{esc(tech)}</i>", ParagraphStyle("p", fontName=F, fontSize=11, leading=13)),
                    Paragraph(esc(dates), r_s)]], colWidths=[W * 0.72, W * 0.28])
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        story += [t] + [Paragraph(esc(x), item_s, bulletText="•") for x in items] + [Spacer(1, 4)]
    story += section("Technical Skills")
    story += [Paragraph(f"<b>{k}</b>: {esc(v)}", ParagraphStyle("sk", fontName=F, fontSize=10, leading=13, leftIndent=10)) for k, v in SKILLS]
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=LETTER, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.5 * inch,
                      bottomMargin=0.5 * inch, title="Jake Ryan — résumé (Jake's Resume template sample, MIT)").build(story)
    return path


if __name__ == "__main__":
    print(render())
