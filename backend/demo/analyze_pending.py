"""Analyse every application that is not yet complete (resume-safe: re-runnable)."""
import sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from hirex import service
from hirex.store import db

def main(workers: int = 4, all_apps: bool = False, degraded: bool = False):
    if all_apps:
        q = {}
    elif degraded:  # analyses where a model-backed step fell back to rules
        q = {"$or": [{"analysisStatus": {"$ne": "complete"}}, {"aiAnalysis.degraded": True}]}
    else:
        q = {"analysisStatus": {"$ne": "complete"}}
    apps = list(db().applications.find(q, {"fullName": 1, "job": 1}))
    titles = {j["_id"]: j["title"] for j in db().jobs.find({}, {"title": 1})}
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(service.analyze_application, str(a["_id"])): a for a in apps}
        for f in as_completed(futs):
            a = futs[f]
            r = db().applications.find_one({"_id": a["_id"]}, {"analysisStatus": 1, "analysisError": 1, "cosine": 1,
                                                              "aiAnalysis.cumulative_ranking_score": 1,
                                                              "aiAnalysis.quality.reliability.level": 1})
            ai = r.get("aiAnalysis") or {}
            print(f"{a['fullName']:22s} {titles.get(a['job'], '?')[:34]:34s} {r['analysisStatus']:9s} "
                  f"score={ai.get('cumulative_ranking_score')} cos={r.get('cosine')} "
                  f"rel={(ai.get('quality') or {}).get('reliability', {}).get('level')} {r.get('analysisError') or ''}",
                  flush=True)
    print(f"done: {len(apps)} applications in {time.monotonic() - t0:.0f}s", flush=True)

if __name__ == "__main__":
    main(workers=2 if "--degraded" in sys.argv else 4, all_apps="--all" in sys.argv, degraded="--degraded" in sys.argv)
