"""
Queue throughput: how long does a batch of real analyses take with 1 Kafka worker vs 3?

    python -m eval.run_queue_benchmark --n 12 --workers 1 3

Uses TEMPORARY copies of completed demo applications (flag `benchmark: true`), so demo results never change; the copies
and their vectors are deleted afterwards. Workers run with LLM_CACHE=off so every analysis really calls the models.
Writes eval/reports/queue_benchmark_latest.json.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId

from hirex import queue, vectors
from hirex.store import db

OUT = Path(__file__).resolve().parent / "reports"


def make_copies(n: int) -> list[str]:
    src = list(db().applications.find({"analysisStatus": "complete", "benchmark": {"$ne": True}}).limit(n))
    ids = []
    for a in src:
        c = {k: v for k, v in a.items() if k not in ("_id", "aiAnalysis", "cosine", "analysisCompletedAt", "analysisStartedAt")}
        c.update({"_id": ObjectId(), "user": ObjectId(), "benchmark": True, "analysisStatus": "queued", "status": "pending"})
        db().applications.insert_one(c)
        ids.append(str(c["_id"]))
    return ids


def cleanup(ids: list[str]) -> None:
    for i in ids:
        try:
            vectors.delete(vectors.APPS, i)
        except Exception:
            pass
    db().applications.delete_many({"_id": {"$in": [ObjectId(i) for i in ids]}})


def skip_backlog() -> None:
    """Move the worker group's committed offsets to the end, so old requests are not replayed by the benchmark."""
    from confluent_kafka import Consumer, TopicPartition

    c = Consumer(queue._conf(**{"group.id": queue.GROUP, "enable.auto.commit": False}))
    md = c.list_topics(queue.TOPIC_REQUESTS, timeout=5)
    parts = []
    for p in md.topics[queue.TOPIC_REQUESTS].partitions:
        _, high = c.get_watermark_offsets(TopicPartition(queue.TOPIC_REQUESTS, p), timeout=5)
        parts.append(TopicPartition(queue.TOPIC_REQUESTS, p, high))
    c.commit(offsets=parts, asynchronous=False)
    c.close()


def run_batch(n: int, workers: int) -> dict:
    skip_backlog()
    ids = make_copies(n)
    env = {**os.environ, "LLM_CACHE": "off"}
    procs = [subprocess.Popen([sys.executable, "-m", "hirex.worker", "--name", f"bench-w{k + 1}"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for k in range(workers)]
    try:
        time.sleep(25)                                    # workers load the embedding model and join the group
        t0 = time.monotonic()
        for i in ids:
            queue.enqueue_analysis(i, reason="benchmark")
        while True:
            left = db().applications.count_documents({"_id": {"$in": [ObjectId(i) for i in ids]},
                                                      "analysisStatus": {"$in": ["queued", "processing"]}})
            if not left or time.monotonic() - t0 > 900:
                break
            time.sleep(1)
        wall = time.monotonic() - t0
        docs = list(db().applications.find({"_id": {"$in": [ObjectId(i) for i in ids]}},
                                           {"analysisStatus": 1, "aiAnalysis.duration_ms": 1, "aiAnalysis.degraded": 1}))
        durs = sorted((d.get("aiAnalysis") or {}).get("duration_ms", 0) / 1000 for d in docs if d.get("aiAnalysis"))
        return {"workers": workers, "analyses": n, "wall_seconds": round(wall, 1),
                "throughput_per_minute": round(60 * n / wall, 1) if wall else None,
                "completed": sum(d["analysisStatus"] == "complete" for d in docs),
                "failed": sum(d["analysisStatus"] == "failed" for d in docs),
                "degraded": sum(bool((d.get("aiAnalysis") or {}).get("degraded")) for d in docs),
                "per_analysis_median_s": round(durs[len(durs) // 2], 1) if durs else None}
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(timeout=30)
        cleanup(ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--workers", type=int, nargs="+", default=[1, 3])
    args = ap.parse_args()
    if not queue.enabled():
        raise SystemExit("KAFKA_BOOTSTRAP is not set")
    queue.ensure_topics()
    runs = []
    for w in args.workers:
        r = run_batch(args.n, w)
        print(json.dumps(r), flush=True)
        runs.append(r)
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "llm_cache": "off", "runs": runs,
              "note": "Wall time from first enqueue to last completion; real model calls (cache off). Speed-up is "
                      "bounded by provider rate limits as well as by worker count."}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "queue_benchmark_latest.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
