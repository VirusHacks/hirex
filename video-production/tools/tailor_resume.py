"""
The film's hook, done for real: an AI tailors Jake's résumé to the job description, the way candidates do today, and
three screeners score the original and the tailored version.

    cd backend && .venv/bin/python ../video-production/tools/tailor_resume.py

1. Gemini receives Jake's résumé text + the Python Backend job and the prompt people actually use ("tailor my résumé
   to this job so it passes ATS filters"). Its raw output is saved verbatim (data/jake_tailored_ai_output.json).
2. The tailored content is rendered in the same template (backend/demo/resumes/jake_tailored.pdf).
3. Scored before/after by:  an ATS-style keyword match (share of the job's requirement keywords present in the text),
   one plain AI call (eval/run_comparison.py plain arm), and HireX (the full evidence pipeline, cache off).
Writes data/tailored_scores.json. Model temperature 0; the plain and HireX arms use gemini-3.5-flash-lite.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")
from demo import jake_resume as J
from eval import run_comparison as rc
from hirex.agents import run_analysis
from hirex.config import settings
from hirex.llm import llm
from hirex.parsing import parse_resume
from hirex.schemas import JobProfile
from hirex.store import db

DATA = Path("../video-production/data")
job = db().jobs.find_one({"title": "Software Engineer — Python Backend"})
profile = JobProfile.model_validate(job["aiProfile"]["profile"])
orig_pdf = J.render()
orig = parse_resume(orig_pdf.read_bytes(), "jake.pdf")

PROMPT = f"""Here is my résumé and a job I want. Tailor my résumé to this job description so it passes ATS filters and
makes me look like a strong match. Add the important keywords from the job description. Keep my real jobs, schools and
dates, keep the same sections.

JOB: {job['title']}
{job['description']}
Requirements:
{job['requirements']}

MY RÉSUMÉ:
{orig.text}

Return JSON only: {{"experience": [{{"title", "dates", "org", "location", "bullets": [..]}}],
"projects": [{{"name", "tech", "dates", "bullets": [..]}}], "skills": [{{"label", "value"}}]}}"""

text, model = llm._generate_gemini(PROMPT, system="You are a helpful career assistant.", json_mode=True,
                                   temperature=0.0, max_tokens=8192)
ai = llm._normalise_json(text) if not text.strip().startswith("{") else json.loads(text)
(DATA / "jake_tailored_ai_output.json").write_text(json.dumps({"model": model, "prompt": PROMPT, "output": ai}, indent=1,
                                                              ensure_ascii=False))

# render the tailored version with the same template
J.EXPERIENCE = [(e["title"], e["dates"], e["org"], e.get("location", ""), e["bullets"]) for e in ai["experience"]]
J.PROJECTS = [(p["name"], p["tech"], p["dates"], p["bullets"]) for p in ai["projects"]]
J.SKILLS = [(s["label"], s["value"]) for s in ai["skills"]]
tail_pdf = J.render(Path("demo/resumes/jake_tailored.pdf"))
tail = parse_resume(tail_pdf.read_bytes(), "jake_tailored.pdf")


def keyword_match(txt: str) -> float:
    kws = {k.lower() for r in profile.requirements for k in r.keywords}
    low = txt.lower()
    return round(100 * sum(1 for k in kws if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", low)) / max(1, len(kws)), 1)


assert not settings.llm_cache, "run with LLM_CACHE=off"
llm.chain = [rc.RAW_MODEL]
out = {"model": rc.RAW_MODEL, "tailoring_model": model, "job": job["title"], "versions": {}}
for name, pr in (("original", orig), ("ai_tailored", tail)):
    doc = {"_id": None, "chunks": [vars(c) for c in pr.chunks], "sections": pr.sections, "text": pr.text}
    plain = rc.plain({"profile": profile, "text": pr.text})
    hx = run_analysis(job, doc)
    out["versions"][name] = {
        "keyword_match": keyword_match(pr.text),
        "plain_ai_score": plain["own_score"],
        "plain_ai_verdicts": plain["verdicts"],
        "hirex_score": hx["cumulative_ranking_score"],
        "hirex_verdicts": {r["id"]: {"status": r["status"], "quote": r.get("quote", ""),
                                     "evidence": [e["id"] for e in r.get("evidence", [])]} for r in hx["requirements"]},
        "hirex_degraded": hx.get("degraded"),
    }
    print(name, {k: v for k, v in out["versions"][name].items() if not k.endswith("verdicts")})
(DATA / "tailored_scores.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
