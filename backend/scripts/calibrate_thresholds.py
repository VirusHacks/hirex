"""
Sanity-check the evidence-tier similarity thresholds on a small hand-labelled set.

    python -m scripts.calibrate_thresholds

Labels: direct = the excerpt shows the requirement; related = adjacent or differently worded work;
unrelated = no relation. The thresholds (SIM_STRONG / SIM_RELATED) were set before this check
and are NOT tuned per demo candidate. This prints how they separate the labelled pairs.
"""

import numpy as np

from hirex import embeddings
from hirex.evidence import SIM_RELATED, SIM_STRONG

PAIRS = [
    ("Prevent duplicate payments when clients retry requests", "Implemented idempotency keys so retried checkout calls never charge twice", "direct"),
    ("Prevent duplicate payments when clients retry requests", "Designed exactly-once refund processing that de-duplicates repeated client requests", "direct"),
    ("Prevent duplicate payments when clients retry requests", "Built a payout reconciliation service matching bank statements to ledger entries", "related"),
    ("Prevent duplicate payments when clients retry requests", "Built a React appointment booking app", "unrelated"),
    ("Production observability: metrics, tracing and alerting", "Added Prometheus metrics and OpenTelemetry tracing to the checkout path", "direct"),
    ("Production observability: metrics, tracing and alerting", "Wrote on-call runbooks and data quality checks", "related"),
    ("Production observability: metrics, tracing and alerting", "Managed social media posts for the tech fest", "unrelated"),
    ("Event-driven systems with Kafka", "Published order events to Kafka and built consumers with dead-letter queues", "direct"),
    ("Event-driven systems with Kafka", "Used RabbitMQ to sync stock with distributor systems", "related"),
    ("Event-driven systems with Kafka", "Fixed CSS layout bugs on mobile breakpoints", "unrelated"),
    ("Training deep learning models with PyTorch", "Trained PyTorch DenseNet models on chest X-rays", "direct"),
    ("Training deep learning models with PyTorch", "Logistic regression on a public dataset in a Jupyter notebook", "related"),
    ("Training deep learning models with PyTorch", "Wrote Ansible playbooks to patch EC2 instances", "unrelated"),
    ("React development", "Rebuilt the product listing page in React and TypeScript", "direct"),
    ("React development", "Built seat-selection screens in Vue 3 with the Composition API", "related"),
    ("React development", "Operated Linux fleets and MySQL replication", "unrelated"),
    ("Web performance optimisation", "Improved Largest Contentful Paint from 4.1s to 1.9s on mid-range phones", "direct"),
    ("Web performance optimisation", "Lazy-loaded routes and images, improving page load time", "direct"),
    ("Web performance optimisation", "Tuned PostgreSQL indexes for settlement reports", "related"),
    ("Cohort and retention analysis", "Ran cohort retention analysis showing second-month churn", "direct"),
    ("Cohort and retention analysis", "Built Looker dashboards for weekly store sales", "related"),
    ("Cohort and retention analysis", "Containerised Python services with Docker", "unrelated"),
    ("Infrastructure as code with Terraform", "Manage production clusters with Terraform modules shared across teams", "direct"),
    ("Infrastructure as code with Terraform", "Wrote Ansible playbooks to patch EC2 instances monthly", "related"),
]


def main():
    q = embeddings.encode([p[0] for p in PAIRS])
    e = embeddings.encode([p[1] for p in PAIRS])
    sims = np.sum(q * e, axis=1)
    by = {}
    for (req, ex, lab), s in zip(PAIRS, sims):
        by.setdefault(lab, []).append(float(s))
        tier = "demonstrated" if s >= SIM_STRONG else "related" if s >= SIM_RELATED else "below"
        print(f"{s:.3f} {lab:9s} → {tier:12s} | {req[:40]} ↔ {ex[:55]}")
    print()
    for lab in ("direct", "related", "unrelated"):
        v = np.array(by[lab])
        print(f"{lab:9s} n={len(v):2d} mean={v.mean():.3f} min={v.min():.3f} max={v.max():.3f}")
    print(f"\nthresholds: strong={SIM_STRONG}, related={SIM_RELATED}")


if __name__ == "__main__":
    main()
