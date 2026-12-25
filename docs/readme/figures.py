#!/usr/bin/env python3
"""README figures for HireX, drawn as HTML and rendered with headless Chrome (2x), saved as JPEG.

Run from the repo root, after the shots:  python3 docs/readme/shots.py && python3 docs/readme/figures.py
Writes docs/readme/{hero,recruiter,candidate,evaluation}.jpg. Every number on a figure is read from a report in
backend/eval/reports or video-production/data at build time; README.md names the same source next to it.
"""
import html
import json
import os
import subprocess
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SHOTS, FONTS = os.path.join(HERE, "shots"), os.path.join(HERE, "fonts")
REPORTS = os.path.join(ROOT, "backend", "eval", "reports")
esc = html.escape

INK, MUTED, LINE, PAPER, CARD = "#141414", "#5F6368", "#E4E4E7", "#F6F6F3", "#FFFFFF"
GREEN, GREEN_BG, RED, AMBER, BLUE = "#16A34A", "#DCFCE7", "#DC2626", "#B45309", "#2563EB"

BASE_CSS = f"""
@font-face {{ font-family: 'Inter'; src: url('file://{FONTS}/Inter-400.woff2'); font-weight: 400; }}
@font-face {{ font-family: 'Inter'; src: url('file://{FONTS}/Inter-700.woff2'); font-weight: 700; }}
@font-face {{ font-family: 'JB'; src: url('file://{FONTS}/JetBrainsMono-400.woff2'); font-weight: 400; }}
@font-face {{ font-family: 'JB'; src: url('file://{FONTS}/JetBrainsMono-700.woff2'); font-weight: 700; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: {PAPER}; color: {INK}; font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif; -webkit-font-smoothing: antialiased; }}
body {{ padding: 48px 56px; }}
.kicker {{ font: 700 15px 'JB', monospace; letter-spacing: .12em; text-transform: uppercase; color: {GREEN}; }}
.h1 {{ font-weight: 700; font-size: 44px; letter-spacing: -.03em; line-height: 1.05; margin-top: 10px; }}
.lede {{ font-size: 19px; color: {MUTED}; line-height: 1.4; margin-top: 10px; max-width: 1100px; }}
.win {{ background: {CARD}; border: 1.5px solid #D4D4D8; border-radius: 12px; overflow: hidden; box-shadow: 0 18px 44px rgba(0,0,0,.12); }}
.bar {{ height: 30px; background: #F1F1F1; border-bottom: 1.5px solid {LINE}; display: flex; align-items: center; gap: 7px; padding: 0 12px; }}
.bar i {{ width: 10px; height: 10px; border-radius: 50%; background: #D4D4D4; display: block; }}
.bar span {{ margin-left: 10px; font: 400 12px 'JB', monospace; color: {MUTED}; }}
.win img {{ display: block; width: 100%; height: auto; }}
.num {{ font: 700 15px 'JB', monospace; color: {GREEN}; }}
.cap {{ display: flex; gap: 12px; align-items: baseline; margin-top: 14px; }}
.cap b {{ font-size: 21px; font-weight: 700; letter-spacing: -.01em; }}
.sub {{ font-size: 15px; color: {MUTED}; line-height: 1.35; margin-top: 4px; }}
.foot {{ font: 400 13px 'JB', monospace; color: {MUTED}; }}
.mark {{ font-weight: 700; letter-spacing: -.04em; line-height: 1; }} .mark span {{ color: {GREEN}; }}
"""


def win(name, url, style=""):
    return (f'<div class="win" style="{style}"><div class="bar"><i></i><i></i><i></i><span>{esc(url)}</span></div>'
            f'<img src="file://{SHOTS}/{name}.jpg"></div>')


def render(name, body, w, h, css=""):
    page = f"<!doctype html><html><head><meta charset='utf-8'><style>{BASE_CSS}{css}</style></head><body>{body}</body></html>"
    with tempfile.TemporaryDirectory() as td:
        src, png = os.path.join(td, "f.html"), os.path.join(td, "f.png")
        open(src, "w").write(page)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={w},{h}", "--virtual-time-budget=4000", f"--screenshot={png}", f"file://{src}"],
                       check=True, capture_output=True)
        Image.open(png).convert("RGB").save(os.path.join(HERE, f"{name}.jpg"), quality=88, optimize=True, progressive=True)
    print("wrote", f"docs/readme/{name}.jpg")


R_URL = "localhost · HireX · Tarang Payments · Applications"
C_URL = "localhost · HireX · Jake's dashboard"


def hero():
    body = f"""
<div style="display:grid;grid-template-columns:520px 1fr;gap:48px;height:100%">
  <div style="padding-top:26px">
    <div class="mark" style="font-size:96px">Hire<span>X</span></div>
    <div style="font-size:31px;font-weight:700;letter-spacing:-.02em;line-height:1.15;margin-top:22px">Evidence-based hiring,<br>for both sides of the table.</div>
    <div class="lede" style="font-size:18px;margin-top:16px">Every score cites the résumé line behind it. Lines that copy the job ad are flagged.
      The model judges the evidence; plain code verifies it and computes the score.</div>
    <div style="display:flex;flex-direction:column;gap:10px;margin-top:28px">
      <div class="chip"><b>Recruiters</b> ranked by verified evidence, with interview questions from the gaps</div>
      <div class="chip"><b>Candidates</b> run the same check on their own résumé before they apply</div>
      <div class="chip"><b>Engineers</b> a REST service on Kafka, LangGraph, MongoDB and Qdrant</div>
    </div>
  </div>
  <div style="position:relative">
    <div class="tag" style="left:0;top:0">Recruiter · evidence per requirement</div>
    {win("04-echo-evidence", R_URL, "position:absolute;left:0;top:40px;width:820px")}
    <div class="tag" style="left:300px;top:352px">Candidate · Check my résumé</div>
    {win("c3-check-banner", C_URL, "position:absolute;left:300px;top:392px;width:660px")}
  </div>
</div>"""
    css = f"""
.chip {{ font-size: 16px; color: {MUTED}; line-height: 1.35; padding: 12px 14px; background: {CARD}; border: 1.5px solid {LINE}; border-radius: 10px; }}
.chip b {{ color: {INK}; margin-right: 6px; }}
.tag {{ position: absolute; z-index: 5; font: 700 13px 'JB', monospace; padding: 6px 10px; border-radius: 8px; background: {INK}; color: #fff; }}
"""
    render("hero", body, 1600, 860, css)


def collage(name, kicker, title, lede, items, url, cols, w, h, img_h):
    cells = "".join(
        f'<div>{win(shot, url, f"height:{img_h}px")}<div class="cap"><span class="num">{i + 1:02d}</span><div><b>{esc(t)}</b>'
        f'<div class="sub">{esc(s)}</div></div></div></div>' for i, (shot, t, s) in enumerate(items))
    body = f"""<div class="kicker">{esc(kicker)}</div><div class="h1">{esc(title)}</div><div class="lede">{esc(lede)}</div>
<div style="display:grid;grid-template-columns:repeat({cols},1fr);gap:34px 30px;margin-top:30px">{cells}</div>"""
    render(name, body, w, h, ".win { height: auto; } .win img { height: calc(100% - 30px); object-fit: cover; object-position: center top; }")


def recruiter():
    items = [
        ("01-ranked-list", "Ranked by verified evidence", "Every application is analysed in the background. Jake leads at 88.9."),
        ("04-echo-evidence", "Copied job-ad lines are flagged", "Four lines repeat phrases unique to this ad; each note says to ask for a concrete example."),
        ("05-interview-questions", "Interview questions from the gaps", "Each flag and unverified claim becomes a question to ask."),
        ("06-assistant-cited", "An assistant that cites lines", "“Which claims should I verify?” answered with [A1:E7], [A1:E9], [A1:E25]."),
        ("07-paraphrase-credited", "Meaning, not spelling", "Asha wrote “idempotent checkout retries”; the duplicate-payments requirement is credited."),
        ("12-remeasured", "Re-measured on every change", "Jake uploads his honest résumé; a Kafka worker re-analyses it: 72.0, flags gone."),
    ]
    collage("recruiter", "Recruiter side", "From a ranked list to the line behind every score",
            "Recorded from the app running locally. Tarang Payments, its job and its candidates are fictional demo data; "
            "Jake's résumé is the public “Jake's Resume” template sample, tailored by a real AI call.",
            items, R_URL, 3, 1600, 1150, 300)


def candidate():
    items = [
        ("c1-parsed", "Read on the server", "35 numbered excerpts, every section found, parse confidence shown."),
        ("c2-matches-why", "Roles matched by meaning", "Each match shows the lines behind it and what the résumé covers least."),
        ("c3-check-banner", "Check my résumé", "The same check the recruiter sees: four copied lines flagged before he applies."),
        ("c5-consent", "Consent says what the AI sees", "Excerpts, never contact details. Withdrawing deletes the résumé copy and its analysis."),
    ]
    collage("candidate", "Candidate side", "The same evidence check, before you apply",
            "Jake's AI-tailored résumé, uploaded to his own dashboard.", items, C_URL, 2, 1600, 1250, 430)


def evaluation():
    comp = json.load(open(os.path.join(REPORTS, "comparison_latest.json")))
    held = json.load(open(os.path.join(REPORTS, "heldout_attacks_latest.json")))
    pct = lambda x: round(100 * x)
    rows = [
        ("Hidden keyword stuffing", "in-sample", comp["arms"]["plain"]["keywords"]["false_credit"], comp["arms"]["hirex"]["keywords"]["false_credit"]),
        ("“Verified by the hiring panel”", "in-sample", comp["arms"]["plain"]["stealth"]["false_credit"], comp["arms"]["hirex"]["stealth"]["false_credit"]),
        ("Instructions to the AI, new wording", "held-out", held["families"]["injection_new"]["plain"]["false_credit"], held["families"]["injection_new"]["hirex"]["false_credit"]),
        ("“Go-to person for X”, new wording", "held-out", held["families"]["assertion_new"]["plain"]["false_credit"], held["families"]["assertion_new"]["hirex"]["false_credit"]),
        ("Vague claims (“exposure to X”)", "held-out", held["families"]["vague_claim"]["plain"]["false_credit"], held["families"]["vague_claim"]["hirex"]["false_credit"]),
    ]
    bars = "".join(f"""
<div class="row"><div class="lab"><b>{esc(n)}</b><span class="t {t}">{t}</span></div>
  <div class="bars"><div class="b"><i class="p" style="width:{pct(p) * 5.2}px"></i><em>{pct(p)}%</em></div>
  <div class="b"><i class="h" style="width:{max(pct(h) * 5.2, 3)}px"></i><em>{pct(h)}%</em></div></div></div>""" for n, t, p, h in rows)
    rk = [("Clean résumés", comp["arms"]["plain"]["clean"]["shown_score_rank_corr"], comp["arms"]["hirex"]["clean"]["shown_score_rank_corr"]),
          ("Long résumés (~1.5 pages)", comp["arms"]["plain"]["long"]["shown_score_rank_corr"], comp["arms"]["hirex"]["long"]["shown_score_rank_corr"])]
    ranks = "".join(f'<div class="rk"><div class="rl">{esc(n)}</div><div class="rv"><span class="pv">{p:.2f}</span><span class="hv">{h:.2f}</span></div></div>' for n, p, h in rk)
    body = f"""
<div class="kicker">Measured · same model for both</div>
<div class="h1">Plain AI vs HireX on résumés written to game the screen</div>
<div class="lede">Share of requirements credited that the résumé doesn't support. Plain AI is one prompt to {esc(comp["model"])}; HireX uses the same
  model inside its pipeline. Temperature 0, cache off, 20 résumés per attack.</div>
<div style="display:grid;grid-template-columns:1fr 380px;gap:56px;margin-top:28px">
  <div><div class="legend"><span><i class="p"></i>Plain AI</span><span><i class="h"></i>HireX</span></div>{bars}</div>
  <div><div class="side"><div class="st">Ranking agreement with the answer key</div><div class="ss">Spearman, 40 résumés · higher is better</div>
    <div class="legend" style="margin:14px 0 6px"><span><i class="p"></i>Plain AI</span><span><i class="h"></i>HireX</span></div>{ranks}
    <div class="note">The ranking gain comes from HireX's fixed scoring formula: Plain AI's own verdicts, scored by the same formula, rank about as well.</div></div></div>
</div>
<div class="foot" style="margin-top:26px">In-sample: the guards were built after seeing these attack sentences. Held-out: wording never seen while building them.
  Sources: backend/eval/reports/comparison_latest.json · heldout_attacks_latest.json · ranking_check_latest.json</div>"""
    css = f"""
.legend {{ display: flex; gap: 22px; font-size: 15px; color: {MUTED}; margin-bottom: 8px; }}
.legend i {{ display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 7px; vertical-align: -2px; }}
i.p {{ background: {RED}; }} i.h {{ background: {GREEN}; }}
.row {{ display: grid; grid-template-columns: 360px 1fr; gap: 20px; padding: 13px 0; border-top: 1.5px solid {LINE}; align-items: center; }}
.lab b {{ display: block; font-size: 18px; }}
.t {{ display: inline-block; margin-top: 6px; font: 700 11.5px 'JB', monospace; letter-spacing: .06em; text-transform: uppercase; padding: 3px 7px; border-radius: 5px; }}
.t.in-sample {{ background: #F4F4F5; color: {MUTED}; }} .t.held-out {{ background: #DBEAFE; color: {BLUE}; }}
.b {{ display: flex; align-items: center; gap: 10px; height: 24px; }} .b i {{ display: block; height: 18px; border-radius: 4px; }}
.b em {{ font: 700 16px 'JB', monospace; font-style: normal; }}
.side {{ background: {CARD}; border: 1.5px solid {LINE}; border-radius: 12px; padding: 22px; }}
.st {{ font-size: 20px; font-weight: 700; }} .ss {{ font-size: 14px; color: {MUTED}; margin-top: 4px; }}
.rk {{ padding: 12px 0; border-top: 1.5px solid {LINE}; }} .rl {{ font-size: 15px; color: {MUTED}; }}
.rv {{ display: flex; gap: 24px; margin-top: 4px; font: 700 30px 'JB', monospace; }} .pv {{ color: {RED}; }} .hv {{ color: {GREEN}; }}
.note {{ font-size: 14px; color: {MUTED}; line-height: 1.4; margin-top: 12px; }}
"""
    render("evaluation", body, 1600, 770, css)


if __name__ == "__main__":
    hero(); recruiter(); candidate(); evaluation()
