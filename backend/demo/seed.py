"""
Reproducible demo environment. All data is fictional.

    python -m demo.seed --reset          # wipe the LOCAL demo database + vectors, then seed and analyse
    python -m demo.seed --reset --no-analyze

Safety: refuses to run against a non-local MongoDB unless --force is given.
Nothing here stores scores. Every analysis is produced by the real pipeline.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import bcrypt

from hirex import service, vectors
from hirex.config import settings
from hirex.store import db, ensure_indexes

from .dataset import CANDIDATES, COMPANIES, DEMO_PASSWORD, JOBS
from .render_resumes import render_all

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("demo.seed")
NOW = datetime.now(timezone.utc)
SEEDED_STATUSES = ["pending", "pending", "reviewing", "pending", "shortlisted", "pending", "reviewing", "rejected"]


def _local(uri: str) -> bool:
    host = (urlparse(uri).hostname or "")
    return host in ("localhost", "127.0.0.1", "mongo", "::1")


def reset():
    d = db()
    for col in ("users", "companies", "jobs", "applications", "resumedocs"):
        d[col].delete_many({})
    for col in (vectors.JOBS, vectors.APPS):
        try:
            vectors.client().delete_collection(col)
        except Exception:
            pass
    print("reset: local demo collections and vector indexes cleared")


def purge_e2e():
    """Remove fictional users created by the Playwright suite (emails e2e.*@candidates.test) and their data."""
    d = db()
    users = [u["_id"] for u in d.users.find({"email": {"$regex": r"^e2e\."}}, {"_id": 1})]
    apps = list(d.applications.find({"user": {"$in": users}}, {"_id": 1}))
    for a in apps:
        try:
            vectors.delete(vectors.APPS, str(a["_id"]))
        except Exception:
            pass
    d.applications.delete_many({"user": {"$in": users}})
    d.resumedocs.delete_many({"user": {"$in": users}})
    d.users.delete_many({"_id": {"$in": users}})
    print(f"purged {len(users)} E2E users and {len(apps)} applications")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--no-analyze", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="allow a non-local MongoDB (dangerous)")
    ap.add_argument("--purge-e2e", action="store_true", help="only remove data created by the E2E suite")
    args = ap.parse_args(argv)

    if not _local(settings.mongodb_uri) and not args.force:
        sys.exit("Refusing to seed a non-local MongoDB. Use a local URI (see docs/restoration/DEMO_SETUP.md).")
    if args.purge_e2e:
        purge_e2e()
        return
    if args.reset:
        reset()
    ensure_indexes()
    vectors.ensure_collections()
    d = db()
    pw = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt(10)).decode()

    def user(name, email, role):
        doc = {"name": name, "email": email, "password": pw, "role": role, "provider": "credentials",
               "phoneNumber": "", "profile": {"skills": [], "socialLinks": [], "profilePhoto": ""},
               "createdAt": NOW, "updatedAt": NOW}
        existing = d.users.find_one({"email": email})
        if existing:
            return existing["_id"]
        return d.users.insert_one(doc).inserted_id

    companies = {}
    for c in COMPANIES:
        rid = user(c["recruiter"]["name"], c["recruiter"]["email"], "employer")
        fields = {k: v for k, v in c.items() if k not in ("key", "recruiter")}
        doc = {**fields, "userId": rid, "isVerified": False, "benefits": ["Health insurance", "Learning budget"],
               "createdAt": NOW, "updatedAt": NOW}
        companies[c["key"]] = d.companies.find_one_and_update(
            {"name": c["name"]}, {"$setOnInsert": doc}, upsert=True, return_document=True)["_id"]

    jobs = {}
    for i, j in enumerate(JOBS):
        fields = {k: v for k, v in j.items() if k not in ("key", "company")}
        doc = {**fields, "company": companies[j["company"]], "isActive": True,
               "benefits": ["Health insurance", "Flexible hours"],
               "createdAt": NOW - timedelta(days=30 - i), "updatedAt": NOW}
        jobs[j["key"]] = d.jobs.find_one_and_update({"title": j["title"], "company": doc["company"]},
                                                    {"$setOnInsert": doc}, upsert=True, return_document=True)["_id"]
    t0 = time.monotonic()
    for key, jid in jobs.items():
        r = service.index_job(str(jid))
        print(f"indexed job {key}: {r}")
    print(f"job analysis + indexing: {time.monotonic() - t0:.1f}s")

    pdfs = render_all()
    app_ids = []
    n = 0
    for c in CANDIDATES:
        uid = user(c["name"], c["email"], "user")
        data = pdfs[c["key"]].read_bytes()
        prof = service.ingest_resume(data, f"{c['key']}.pdf", str(uid), "profile")
        d.users.update_one({"_id": uid}, {"$set": {"phoneNumber": c["phone"], "profile.resumeDocId": prof["id"],
                                                    "profile.resumeOriginalName": f"{c['name']} - resume.pdf"}})
        for jkey in c["apply"]:
            job = d.jobs.find_one({"_id": jobs[jkey]})
            if d.applications.find_one({"job": job["_id"], "user": uid}):
                continue
            rdoc = service.ingest_resume(data, f"{c['key']}.pdf", str(uid), "application")
            created = NOW - timedelta(days=(n * 3) % 19, hours=n)
            app = {"job": job["_id"], "user": uid, "company": job["company"], "fullName": c["name"],
                   "email": c["email"], "phone": c["phone"], "status": SEEDED_STATUSES[n % len(SEEDED_STATUSES)],
                   "resume": {"filename": f"{c['name']} - resume.pdf", "contentType": "application/pdf",
                              "resumeDocId": rdoc["id"]},
                   "resumeDoc": __import__("bson").ObjectId(rdoc["id"]),
                   "githubUrl": next((f"https://{l}" for l in c.get("links", []) if "github" in l), None),
                   "linkedinUrl": next((f"https://{l}" for l in c.get("links", []) if "linkedin" in l), None),
                   "analysisStatus": "queued", "questions": {}, "createdAt": created, "updatedAt": created}
            app_ids.append((c["key"], jkey, str(d.applications.insert_one(app).inserted_id)))
            n += 1
    print(f"created {len(app_ids)} applications for {len(CANDIDATES)} candidates")

    if args.no_analyze:
        return
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(service.analyze_application, aid): (ck, jk, aid) for ck, jk, aid in app_ids}
        for f in as_completed(futs):
            ck, jk, aid = futs[f]
            a = d.applications.find_one({"_id": __import__("bson").ObjectId(aid)},
                                        {"analysisStatus": 1, "analysisError": 1, "aiAnalysis.cumulative_ranking_score": 1,
                                         "aiAnalysis.modes": 1, "cosine": 1})
            print(f"  {ck:10s} → {jk:16s} {a['analysisStatus']:9s} score={(a.get('aiAnalysis') or {}).get('cumulative_ranking_score')} "
                  f"cos={a.get('cosine')} {a.get('analysisError') or ''}")
    print(f"analysis: {time.monotonic() - t0:.1f}s for {len(app_ids)} applications")


if __name__ == "__main__":
    main()
