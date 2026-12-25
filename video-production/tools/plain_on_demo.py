"""Real 'plain AI' answers on the demo résumés, for the film. Same prompt as backend/eval/run_comparison.py (plain arm),
same model (gemini-3.5-flash-lite, temperature 0, no cache). Writes video-production/data/plain_vs_hirex_demo.json
with the plain answer next to HireX's stored analysis. Run from backend/: .venv/bin/python ../video-production/tools/plain_on_demo.py"""
import json, sys
from pathlib import Path
from bson import ObjectId
from pymongo import MongoClient
from dotenv import dotenv_values
sys.path.insert(0, ".")
from hirex.llm import llm
from hirex.schemas import JobProfile
from eval import run_comparison as rc

db = MongoClient(dotenv_values(".env").get("MONGODB_URI") or "mongodb://localhost:27017/hirex").get_default_database()
job = db.jobs.find_one({"title": {"$regex": "Payments", "$options": "i"}})
profile = JobProfile.model_validate(job["aiProfile"]["profile"])
users = {u["_id"]: u.get("name") for u in db.users.find({}, {"name": 1})}
llm.chain = [rc.RAW_MODEL]; llm._cache_get = lambda *a, **k: None; llm._cache_put = lambda *a, **k: None
out = {"model": rc.RAW_MODEL, "job": job["title"], "requirements": [r.model_dump() for r in profile.requirements], "candidates": []}
for a in db.applications.find({"job": job["_id"]}):
    name = users.get(a["user"])
    doc = db.resumedocs.find_one({"_id": a["resumeDoc"]})
    case = {"profile": profile, "text": doc["text"]}
    p = rc.plain(case)
    ai = a["aiAnalysis"]
    out["candidates"].append({
        "name": name, "application_id": str(a["_id"]),
        "plain": {"score": p["own_score"], "verdicts": p["verdicts"], "unusable": p["unusable"]},
        "hirex": {"score": ai["cumulative_ranking_score"],
                  "verdicts": {r["id"]: r["status"] for r in ai["requirements"]},
                  "evidence": {r["id"]: {"quote": r.get("quote", ""), "ids": [e["id"] for e in r.get("evidence", [])]}
                               for r in ai["requirements"]}},
        "injection_flags": (doc.get("report") or {}).get("injection_flags", []),
    })
    print(f"{name:20s} plain {p['own_score']}  hirex {ai['cumulative_ranking_score']}")
Path("../video-production/data/plain_vs_hirex_demo.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
