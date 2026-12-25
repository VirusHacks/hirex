"""
How often do résumés echo their job ad's distinctive phrases? Calibrates the 2.3 "mirrors the job ad" signal.

    python -m eval.run_jd_echo

Per résumé, counts work/summary lines that share a three-content-word phrase distinctive to the job ad
(hirex/evidence.py jd_echo). Distinctiveness is judged against a background of 300 OTHER job ads.
Sets: real résumés vs their real job descriptions (netsol/resume-score-details, aggregates only), the 37 demo
applications, and Jake Ryan's original vs AI-tailored résumé (video-production/tools/tailor_resume.py).
Writes eval/reports/jd_echo_latest.json.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from hirex import evidence as ev
from hirex.parsing import parse_resume
from hirex.store import db

from .run_netsol import load_pairs

OUT = Path(__file__).resolve().parent / "reports"
RES = Path(__file__).resolve().parents[1] / "demo" / "resumes"


def dist(counts: list[int]) -> dict:
    n = len(counts)
    c = Counter(min(x, 4) for x in counts)
    return {"resumes": n, "lines_flagged_per_resume": {("4+" if k == 4 else str(k)): v for k, v in sorted(c.items())},
            "share_with_0": round(c[0] / n, 3) if n else None,
            "share_with_1": round(c[1] / n, 3) if n else None,
            "share_with_2_or_more": round(sum(v for k, v in c.items() if k >= 2) / n, 3) if n else None}


def main():
    rng = random.Random(5)
    pairs = load_pairs()
    jds = list({p["jd"] for p in pairs if p["jd"]})
    real = []
    for p in pairs:
        bg = rng.sample([j for j in jds if j != p["jd"]], min(300, len(jds) - 1))
        real.append(len(ev.jd_echo({"description": p["jd"]}, p["doc"]["chunks"], bg)))

    d = db()
    jobs = {j["_id"]: j for j in d.jobs.find()}
    texts = {k: ev.job_text(j) for k, j in jobs.items()}
    demo = []
    for a in d.applications.find({"benchmark": {"$ne": True}, "fullName": {"$ne": "Dev Malhotra"}}):
        doc, job = d.resumedocs.find_one({"_id": a.get("resumeDoc")}), jobs.get(a["job"])
        if doc and job:
            demo.append(len(ev.jd_echo(job, doc["chunks"], [t for k, t in texts.items() if k != job["_id"]])))

    py = d.jobs.find_one({"title": "Software Engineer — Python Backend"})
    bg = [t for k, t in texts.items() if k != py["_id"]]
    jake = {}
    for name in ("jake", "jake_tailored"):
        r = parse_resume((RES / f"{name}.pdf").read_bytes(), f"{name}.pdf")
        e = ev.jd_echo(py, [vars(c) for c in r.chunks], bg)
        jake[name] = {"lines_flagged": len(e), "phrases": e}

    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "real_resumes_vs_their_job_ad": dist(real), "demo_applications_excluding_hidden_text_case": dist(demo),
              "jake": jake,
              "note": "netsol job ads are free text; demo ads have description, requirements and responsibilities. "
                      "A flag asks the recruiter to verify a line; it does not change the score."}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "jd_echo_latest.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps({k: v for k, v in report.items() if k != "jake"}, indent=1))
    print({k: v["lines_flagged"] for k, v in jake.items()})


if __name__ == "__main__":
    main()
