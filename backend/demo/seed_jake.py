"""
Demo candidate for the film's live candidate journey: Jake Ryan (the fictional sample person of the MIT-licensed
"Jake's Resume" template, see demo/jake_resume.py). The account starts with NO résumé, so upload, check and apply
happen live on screen.

    python -m demo.seed_jake           # create the account if missing (local MongoDB only)
    python -m demo.seed_jake --reset   # back to a clean slate: remove Jake's résumés, checks and applications
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

import bcrypt

from hirex import service
from hirex.store import db

from .dataset import DEMO_PASSWORD
from .seed import _local
from hirex.config import settings

EMAIL, NAME = "jake.ryan@candidates.test", "Jake Ryan"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args(argv)
    if not _local(settings.mongodb_uri):
        raise SystemExit("refusing: MongoDB is not local")
    d = db(); now = datetime.now(timezone.utc)
    u = d.users.find_one({"email": EMAIL})
    if not u:
        pw = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt(10)).decode()
        uid = d.users.insert_one({"name": NAME, "email": EMAIL, "password": pw, "role": "user", "provider": "credentials",
                                  "phoneNumber": "123-456-7890", "profile": {"skills": [], "socialLinks": [], "profilePhoto": ""},
                                  "createdAt": now, "updatedAt": now}).inserted_id
        print("created", EMAIL)
    else:
        uid = u["_id"]
        d.users.update_one({"_id": uid}, {"$set": {"phoneNumber": "123-456-7890"}})
    if args.reset:
        apps = list(d.applications.find({"user": uid}, {"_id": 1}))
        for a in apps:
            service.delete_application_data(str(a["_id"]))
            d.applications.delete_one({"_id": a["_id"]})
        docs = [x["_id"] for x in d.resumedocs.find({"user": uid}, {"_id": 1})]
        d.resumechecks.delete_many({"resume": {"$in": docs}})
        d.resumedocs.delete_many({"user": uid})
        d.users.update_one({"_id": uid}, {"$unset": {"profile.resumeDocId": "", "profile.resumeOriginalName": ""}})
        print(f"reset: removed {len(apps)} applications, {len(docs)} résumé docs")


if __name__ == "__main__":
    main()
