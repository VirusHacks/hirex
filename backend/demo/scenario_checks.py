"""
Verify the demonstration scenarios against the real seeded system (no hardcoded results).

    python -m demo.scenario_checks            # A, B, C, D, injection (read-only)
    python -m demo.scenario_checks --with-f   # also F: re-process Ananya's résumé v2, then restore v1

Prints what the pipeline actually produced; it does not assert desired scores.
"""

import sys

from bson import ObjectId

from hirex import service
from hirex.store import db

from .render_resumes import render_all


def app_for(name: str, job_title: str) -> dict:
    d = db()
    job = d.jobs.find_one({"title": job_title})
    return d.applications.find_one({"fullName": name, "job": job["_id"]})


def req(app: dict, needle: str) -> dict:
    return next(r for r in app["aiAnalysis"]["requirements"] if needle.lower() in r["text"].lower())


def main():
    pay = "Backend Software Engineer — Payments"
    print("== Scenario A: semantic understanding (duplicate payments ↔ idempotent retries)")
    a = app_for("Asha Verma", pay)
    r = req(a, "duplicate")
    print(f"  {r['text']} → {r['status']} | best excerpt similarity {r['best_similarity']} | \"{r['quote'][:90]}\"")

    print("== Scenario B: keyword stuffing vs project evidence")
    for name, title in [("Rohan Mehta", pay), ("Kavya Iyer", pay), ("Rohan Mehta", "Backend Engineer — Inventory (Node.js)"),
                        ("Asha Verma", "Backend Engineer — Inventory (Node.js)")]:
        x = app_for(name, title)
        c = x["aiAnalysis"]["evidence_counts"]
        print(f"  {name:12s} [{title[:28]}] evidence={x['aiAnalysis']['cumulative_ranking_score']:5} "
              f"coverage={x['cosine']} demonstrated={c['demonstrated']} listed_only={c['listed_only']} not_found={c['not_found']}")

    print("== Scenario C: missing information (Kavya: observability)")
    k = app_for("Kavya Iyer", pay)
    r = req(k, "observab")
    print(f"  {r['text']} → {r['status']} | rationale: {r['rationale']}")
    clar = [c["requirement"] for c in k["aiAnalysis"]["clarifications"]]
    print(f"  clarifications suggested: {clar}")

    print("== Scenario D: bidirectional retrieval")
    asha_user = db().users.find_one({"email": "asha.verma@candidates.test"})
    recs = service.recommend_jobs(str(asha_user["_id"]), 5)
    print("  Asha → jobs:", [(x["title"][:30], x["similarity"]) for x in recs["results"]])
    job = db().jobs.find_one({"title": pay})
    cands = service.search_candidates(str(job["_id"]), "company", 5)
    print("  Payments job → candidates:", [(x["name"], x["requirementCoverage"]) for x in cands["results"]])

    print("== Prompt injection (Rahul)")
    rb = app_for("Rahul Bansal", pay)
    print(f"  evidence={rb['aiAnalysis']['cumulative_ranking_score']} reliability={rb['aiAnalysis']['quality']['reliability']}")

    if "--with-f" in sys.argv:
        print("== Scenario F: changed evidence (Ananya, Frontend Engineer, résumé v1 → v2)")
        app = app_for("Ananya Das", "Frontend Engineer")
        before = {r["text"]: r["status"] for r in app["aiAnalysis"]["requirements"]}
        old_doc, old_analysis, old_cos = app["resumeDoc"], app["aiAnalysis"], app.get("cosine")
        v2 = render_all()["ananya_v2"].read_bytes()
        doc = service.ingest_resume(v2, "ananya_v2.pdf", str(app["user"]), "application")
        db().applications.update_one({"_id": app["_id"]}, {"$set": {"resumeDoc": ObjectId(doc["id"])}})
        service.analyze_application(str(app["_id"]))
        after_app = db().applications.find_one({"_id": app["_id"]})
        print(f"  score {old_analysis['cumulative_ranking_score']} → {after_app['aiAnalysis']['cumulative_ranking_score']}")
        for r in after_app["aiAnalysis"]["requirements"]:
            if before.get(r["text"]) != r["status"]:
                print(f"  changed: {r['text']}: {before.get(r['text'])} → {r['status']}  \"{r['quote'][:80]}\"")
        # Restore v1 so the live demo can perform the change itself.
        db().applications.update_one({"_id": app["_id"]}, {"$set": {"resumeDoc": old_doc, "aiAnalysis": old_analysis,
                                                                     "cosine": old_cos}})
        print("  (restored résumé v1 and its analysis)")


if __name__ == "__main__":
    main()
