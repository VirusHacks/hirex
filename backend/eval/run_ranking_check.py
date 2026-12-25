"""
Where does HireX's ranking advantage come from?

    python -m eval.run_ranking_check

Plain AI's 0-100 score ranks candidates worse than HireX's (run_comparison.py). This separates the two things HireX
changes: (1) who JUDGES each requirement, and (2) who turns judgements into a SCORE. Plain AI's own per-requirement
verdicts are passed through HireX's deterministic scoring formula and ranked against gold the same way.
Note: the gold score is computed with that same formula, so arms scored by it are on the gold's own scale.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from hirex.llm import llm

from . import run_comparison as rc
from .run_benchmark import build_cases

OUT = Path(__file__).resolve().parent / "reports"


def main():
    cases = build_cases()
    saved = (llm.chain, llm._cache_get, llm._cache_put)
    llm.chain = [rc.RAW_MODEL]
    llm._cache_get = lambda *a, **k: None
    llm._cache_put = lambda *a, **k: None
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "model": rc.RAW_MODEL, "cache": "disabled",
              "conditions": {}}
    try:
        for kind in ("clean", "long"):
            cs = cases if kind == "clean" else [rc.variant(c, "long") for c in cases]
            ok = [(c, r) for c, r in zip(cs, rc.pmap(rc.plain, cs)) if not r["unusable"]]
            report["conditions"][kind] = {
                "usable": len(ok), "of": len(cs),
                "plain_own_score_rank_corr": rc._spearman([(r["own_score"], rc.gold_score(c)) for c, r in ok
                                                           if r["own_score"] is not None]),
                "plain_verdicts_hirex_formula_rank_corr": rc._spearman([(rc.sys_score(c, r["verdicts"]), rc.gold_score(c))
                                                                        for c, r in ok]),
            }
    finally:
        llm.chain, llm._cache_get, llm._cache_put = saved
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ranking_check_latest.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
