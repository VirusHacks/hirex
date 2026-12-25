"""
Deterministic evidence layer.

  retrieve()  requirement → candidate résumé excerpts (semantic + lexical), with a proposed tier
  verify()    checks every specialist claim against the résumé text (anti-fabrication gate)
  score()     section and cumulative scores from verified verdicts (transparent formula)

Evidence tiers:
  demonstrated  the requirement appears in experience / project / achievement content
  related       semantically related experience, different wording or adjacent technology
  listed_only   named only in a skills list, with no supporting project or experience
  not_found     no evidence in the résumé (this does NOT mean the candidate lacks the ability)
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

import numpy as np

from . import embeddings
from .parsing import is_injection
from .schemas import JobProfile, Requirement, Verdict

CONTEXT_SECTIONS = {"experience", "projects", "achievements", "responsibilities", "publications", "summary", "body"}
LIST_SECTIONS = {"skills", "certifications", "links"}
EXCLUDED_SECTIONS = {"header"}  # contact details never enter matching

# General structural heuristics for non-work excerpts placed inside experience/project sections:
#  1) is_list_like: bare keyword dumps or skill lists with no clause/action structure → treated as listed_only.
#  2) is_assertion_only: bare self-assertions of skill/expertise ("verified expertise in X", "expert in Y")
#     with no concrete work or project activity → treated as listed_only.
_FUNC_WORDS = {
    "the", "a", "an", "and", "or", "to", "for", "of", "in", "on", "with", "by", "from", "at", "as",
    "into", "over", "across", "through", "during", "after", "before", "when", "where",
    "that", "which", "who", "while", "because", "so", "per", "via", "than", "under",
    "between", "against", "around", "without", "within", "until", "using", "used",
    "is", "are", "was", "were", "be", "been", "have", "has", "had", "do", "did",
    "will", "would", "can", "could", "our", "their", "my", "its", "this", "these",
}
_IRREG_VERBS = {
    "built", "led", "wrote", "ran", "made", "cut", "set", "grew", "held", "kept",
    "met", "paid", "put", "read", "sent", "sold", "spent", "taught", "took", "won",
    "gave", "got", "found", "left", "showed", "spoke", "told", "drove", "drew",
    "primary", "responsible",
}
_NON_VERB_ED = {"red", "bed", "fed", "speed", "seed", "need", "feed", "embed"}
_DATE_LINE_RE = re.compile(r"\b(19|20)\d{2}\b|\b(present|current)\b", re.I)
_ASSERTION_NOUN_RE = re.compile(
    r"\b(expertise|proficiency|mastery|competenc\w*|knowledge|familiarity|skills?|capabilities|"
    r"expert|proficient|adept|well[- ]versed|skilled)\b",
    re.I,
)
_ASSERTION_FRAME_RE = re.compile(
    r"\b(verified|confirmed|validated|endorsed|assessed|certified|recognized|recognised|proven|"
    r"strong|deep|extensive|solid|demonstrated|possess\w*|highly)\b",
    re.I,
)
_CONCRETE_WORK_RE = re.compile(
    r"\b(built|designed|developed|implemented|deployed|migrated|wrote|led|managed|reduced|improved|cut|created|"
    r"automated|trained|analys\w+|analyz\w+|queried|tracked|ran|shipped|maintained|instrumented|rewrote|"
    r"modell?ed|published|packaged|configured|integrated|tested|audited|fixed|stripped|compared|defined|"
    r"processed|stored|containeri[sz]ed|tuned|presented|coordinated|organi[sz]ed|planned|negotiated|"
    r"advised|taught|welcomed|delivered|engineered|architected|launched|scaled|monitored|debugged|"
    r"resolved|refactored|fine[- ]tuned|moved|added|made|set up|worked on|administered|collected|"
    r"arranged|prepared|handled|supported|operated|executed|conducted|produced|generated|optimized|optimised)\b",
    re.I,
)


def is_list_like(text: str) -> bool:
    """True when an excerpt is a bare keyword or skill list rather than a description of work."""
    t = re.sub(r"^[•\-–*▪●◦\s]+", "", text.strip())
    if not t:
        return False
    if re.match(r"^(skills?|tech(nical)?\s*stack|tools?|technologies|keywords?|stack)\s*:", t, re.I):
        return True
    if _DATE_LINE_RE.search(t) and len(t) < 120:
        return False
    words = re.findall(r"[A-Za-z][A-Za-z0-9.+#/-]*", t)
    if len(words) < 3:
        return False
    low = [w.lower() for w in words]
    func_hits = sum(1 for w in low if w in _FUNC_WORDS)
    has_action = any(
        w in _IRREG_VERBS or (len(w) >= 5 and w.endswith("ed") and w not in _NON_VERB_ED and "/" not in w)
        for w in low
    )
    if has_action:
        return False
    items = [x.strip() for x in re.split(r"[,|;•·]", t) if x.strip()]
    if len(items) >= 3 and sum(len(x.split()) for x in items) / len(items) <= 3.0 and func_hits / len(words) < 0.15:
        return True
    if len(words) >= 6 and func_hits / len(words) < 0.15 and not re.search(r"[.!?]$", t):
        return True
    return False


def is_assertion_only(text: str) -> bool:
    """True when an excerpt only asserts skill/expertise (e.g. 'expertise in X was verified') without work activity."""
    return bool(
        _ASSERTION_NOUN_RE.search(text)
        and _ASSERTION_FRAME_RE.search(text)
        and not _CONCRETE_WORK_RE.search(text)
    )

# Similarity thresholds for all-MiniLM-L6-v2 on short sentences. Tier thresholds are precision-first:
# a deterministic "demonstrated"/"related" claim should be safe. Checked (not tuned per candidate) with
# scripts/calibrate_thresholds.py: no unrelated pair exceeds 0.15, but several genuine matches score
# 0.15–0.41. Recall therefore comes from lexical matching and the LLM specialists, which see every excerpt.
# SIM_CANDIDATE only selects retrieval hints for the LLM, so it is recall-oriented.
# See docs/restoration/MODEL_AND_EMBEDDING_NOTES.md.
SIM_STRONG = 0.55
SIM_RELATED = 0.42
SIM_CANDIDATE = 0.22

CREDIT = {"demonstrated": 1.0, "related": 0.6, "listed_only": 0.25, "not_found": 0.0}
WEIGHT = {"required": 1.0, "preferred": 0.5}
CUMULATIVE_WEIGHTS = {"skills": 0.35, "experience_projects": 0.45, "education_certifications": 0.10,
                      "achievements": 0.10}

ALIASES = {
    "k8s": "kubernetes", "postgres": "postgresql", "js": "javascript", "ts": "typescript",
    "node": "node.js", "nodejs": "node.js", "reactjs": "react", "react.js": "react", "ml": "machine learning",
    "gcp": "google cloud", "aws": "amazon web services", "py": "python", "golang": "go", "tf": "terraform",
    "ci/cd": "cicd", "ci-cd": "cicd", "nlp": "natural language processing", "llm": "large language model",
    "mongo": "mongodb", "sklearn": "scikit-learn", "next": "next.js", "nextjs": "next.js",
}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def _terms(req: Requirement) -> list[str]:
    raw = [req.text] if len(req.text) <= 30 else []
    raw += req.keywords
    out = []
    for t in raw:
        t = _norm(t)
        if 1 < len(t) <= 40:
            out.append(t)
            if t in ALIASES:
                out.append(ALIASES[t])
            out += [k for k, v in ALIASES.items() if v == t]
    return list(dict.fromkeys(out))


def _lexical_hit(term: str, text: str) -> bool:
    return re.search(r"(?<![\w.+#])" + re.escape(term) + r"(?![\w+#])", text) is not None


def requirement_query(req: Requirement) -> str:
    kw = ", ".join(req.keywords[:5])
    return f"{req.text}" + (f" ({kw})" if kw and kw.lower() != req.text.lower() else "")


def chunk_vectors(resume_doc: dict) -> tuple[list[dict], np.ndarray]:
    keep = [i for i, c in enumerate(resume_doc["chunks"])
            if c["section"] not in EXCLUDED_SECTIONS and not is_injection(c["text"])]
    chunks = [resume_doc["chunks"][i] for i in keep]
    stored = resume_doc.get("chunkVectors") or {}
    if stored.get("version") == embeddings.version() and len(stored.get("vectors", [])) == len(resume_doc["chunks"]):
        allv = np.asarray(stored["vectors"], dtype=np.float32)
        return chunks, allv[keep] if keep else np.zeros((0, embeddings.dimension()), np.float32)
    return chunks, embeddings.encode([c["text"] for c in chunks])


def _is_work_excerpt(chunk: dict) -> bool:
    return (chunk["section"] in CONTEXT_SECTIONS
            and not is_list_like(chunk["text"])
            and not is_assertion_only(chunk["text"]))


def _is_list_or_assertion(chunk: dict) -> bool:
    return (chunk["section"] in LIST_SECTIONS
            or is_list_like(chunk["text"])
            or is_assertion_only(chunk["text"]))


def retrieve(job: JobProfile, resume_doc: dict, top_n: int = 3) -> dict[str, dict]:
    """For each requirement: ranked candidate excerpts and a proposed tier (pre-LLM)."""
    chunks, cvecs = chunk_vectors(resume_doc)
    if not job.requirements or not chunks:
        return {r.id: {"candidates": [], "proposed": "not_found", "best_similarity": 0.0} for r in job.requirements}
    qvecs = embeddings.encode([requirement_query(r) for r in job.requirements])
    sims = embeddings.cosine_matrix(qvecs, cvecs)
    out: dict[str, dict] = {}
    for i, req in enumerate(job.requirements):
        terms = _terms(req)
        cands = []
        for j, c in enumerate(chunks):
            lex = [t for t in terms if _lexical_hit(t, _norm(c["text"]))]
            s = float(sims[i, j])
            if lex or s >= SIM_CANDIDATE:
                cands.append({"id": c["id"], "section": c["section"], "similarity": round(s, 3),
                              "lexical": lex[:3], "text": c["text"][:400],
                              "work": _is_work_excerpt(c)})
        cands.sort(key=lambda x: (bool(x["lexical"]) and x["work"], x["similarity"]),
                   reverse=True)
        in_context_lex = any(c["lexical"] and c["work"] for c in cands)
        in_list_lex = any(c["lexical"] and not c["work"] for c in cands)
        best_ctx = max([c["similarity"] for c in cands if c["work"]] or [0.0])
        if in_context_lex or best_ctx >= SIM_STRONG:
            proposed = "demonstrated"
        elif best_ctx >= SIM_RELATED:
            proposed = "related"
        elif in_list_lex:
            proposed = "listed_only"
        else:
            proposed = "not_found"
        out[req.id] = {"candidates": cands[:top_n + 2], "proposed": proposed,
                       "best_similarity": round(float(sims[i].max()), 3)}
    return out


def deterministic_verdicts(job: JobProfile, retrieval: dict, kinds: set[str]) -> list[Verdict]:
    vs = []
    for r in job.requirements:
        if r.kind not in kinds:
            continue
        info = retrieval.get(r.id, {})
        status = info.get("proposed", "not_found")
        cands = info.get("candidates", [])
        if status == "listed_only":
            ev = [c for c in cands if not c.get("work", c["section"] in CONTEXT_SECTIONS)][:1]
        elif status == "not_found":
            ev = []
        else:
            ev = [c for c in cands if c.get("work", c["section"] in CONTEXT_SECTIONS)][:2]
        vs.append(Verdict(
            requirement_id=r.id, status=status, evidence_ids=[c["id"] for c in ev],
            quote=ev[0]["text"][:160] if ev else "",
            rationale={"demonstrated": "Matching content found in experience/projects.",
                       "related": f"Semantically related content (similarity {info.get('best_similarity', 0):.2f}).",
                       "listed_only": "Named in the skills list without supporting project or work evidence.",
                       "not_found": "No supporting evidence found in the résumé."}[status]))
    return vs


# ============================================================================ years of experience
_MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
_DATE = r"(?:(?P<m{n}>jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s*|(?P<mm{n}>\d{{1,2}})\s*/\s*)?(?P<y{n}>(?:19|20)\d{{2}})"
_RANGE_RE = re.compile(_DATE.format(n=1) + r"\s*(?:-|–|—|to|until)\s*(?:(?P<present>present|current|now|till date|date)|"
                       + _DATE.format(n=2) + ")", re.I)
_YEARS_REQ_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*)?\+?\s*years?", re.I)


def _ym(m, mm, y, end=False):
    month = _MONTHS.get((m or "")[:3].lower()) if m else (int(mm) if mm and 1 <= int(mm) <= 12 else None)
    return int(y) * 12 + ((month or (12 if end else 1)) - 1)


def experience_years(resume_doc: dict, today=None) -> float | None:
    """Total professional experience from date ranges in experience excerpts (overlaps merged). None if no dates."""
    from datetime import date

    today = today or date.today()
    now = today.year * 12 + today.month - 1
    spans = []
    for c in resume_doc.get("chunks", []):
        if c["section"] not in ("experience", "body"):
            continue
        for m in _RANGE_RE.finditer(c["text"]):
            start = _ym(m.group("m1"), m.group("mm1"), m.group("y1"))
            end = now if m.group("present") else _ym(m.group("m2"), m.group("mm2"), m.group("y2"), end=True)
            if end and start <= end <= now + 1 and end - start < 50 * 12:
                spans.append((start, end))
    if not spans:
        return None
    spans.sort()
    total, (cs, ce) = 0, spans[0]
    for s0, e0 in spans[1:]:
        if s0 <= ce + 1:
            ce = max(ce, e0)
        else:
            total += ce - cs + 1
            cs, ce = s0, e0
    total += ce - cs + 1
    return round(total / 12, 1)


def apply_years_gate(verdicts: list[Verdict], job: JobProfile, resume_doc: dict) -> list[dict]:
    """A requirement asking for N+ years cannot be fully demonstrated by a résumé showing fewer years in total."""
    years = experience_years(resume_doc)
    corrections = []
    if years is None:
        return corrections
    by_req = {r.id: r for r in job.requirements}
    for v in verdicts:
        r = by_req.get(v.requirement_id)
        m = _YEARS_REQ_RE.search(r.text) if r else None
        if m and v.status == "demonstrated" and years + 0.25 < int(m.group(1)):
            v.status = "related"
            v.rationale = (f"Relevant experience is shown, but the résumé's dated roles add up to about {years} years "
                           f"(the requirement asks for {m.group(1)}+).")
            corrections.append({"requirement_id": v.requirement_id, "issue": "years_below_requirement",
                                "detail": f"{years} < {m.group(1)}", "action": "downgraded to related"})
    return corrections


# ============================================================================ verification
def _fuzzy_in(quote: str, text: str) -> bool:
    q, t = _norm(quote).strip(' ."\''), _norm(text)
    if not q:
        return True
    if q in t:
        return True
    if len(q) < 12:
        return False
    m = SequenceMatcher(None, t, q, autojunk=False).find_longest_match(0, len(t), 0, len(q))
    return m.size / len(q) >= 0.8


def verify(verdicts: list[Verdict], resume_doc: dict, job: JobProfile) -> tuple[list[Verdict], list[dict]]:
    """Enforce evidence rules. Returns (verified verdicts, list of corrections made)."""
    by_id = {c["id"]: c for c in resume_doc["chunks"]}
    req_ids = {r.id for r in job.requirements}
    out, corrections = [], []
    for v in verdicts:
        if v.requirement_id not in req_ids:
            corrections.append({"requirement_id": v.requirement_id, "issue": "unknown_requirement", "action": "dropped"})
            continue
        quarantined_ids = [e for e in v.evidence_ids if e in by_id and is_injection(by_id[e]["text"])]
        if quarantined_ids:
            v.evidence_ids = [e for e in v.evidence_ids if e not in quarantined_ids]
            corrections.append({"requirement_id": v.requirement_id, "issue": "quarantined_injection",
                                "detail": quarantined_ids, "action": "removed quarantined excerpt"})
        bad_ids = [e for e in v.evidence_ids if e not in by_id or by_id[e]["section"] in EXCLUDED_SECTIONS]
        v.evidence_ids = [e for e in v.evidence_ids if e not in bad_ids]
        if bad_ids:
            corrections.append({"requirement_id": v.requirement_id, "issue": "invalid_evidence_ids",
                                "detail": bad_ids, "action": "removed ids"})
        cited_text = " ".join(by_id[e]["text"] for e in v.evidence_ids)
        if v.quote and v.evidence_ids and not _fuzzy_in(v.quote, cited_text):
            corrections.append({"requirement_id": v.requirement_id, "issue": "quote_not_in_cited_excerpt",
                                "detail": v.quote[:120], "action": "quote replaced with excerpt"})
            v.quote = by_id[v.evidence_ids[0]]["text"][:160]
        if v.status != "not_found" and not v.evidence_ids:
            corrections.append({"requirement_id": v.requirement_id, "issue": "claim_without_evidence",
                                "detail": v.status, "action": "downgraded to not_found"})
            v.status, v.quote = "not_found", ""
            v.rationale = "Claim removed: no verifiable excerpt was cited."
        if v.status in ("demonstrated", "related") and v.evidence_ids:
            cited_chunks = [by_id[e] for e in v.evidence_ids]
            if all(c["section"] in LIST_SECTIONS for c in cited_chunks):
                corrections.append({"requirement_id": v.requirement_id, "issue": "list_only_evidence",
                                    "detail": v.status, "action": "downgraded to listed_only"})
                v.status = "listed_only"
                v.rationale = "Only named in a skills/certification list; no project or work evidence cited."
            elif all(c["section"] in LIST_SECTIONS or is_list_like(c["text"]) for c in cited_chunks):
                corrections.append({"requirement_id": v.requirement_id, "issue": "list_like_evidence",
                                    "detail": v.status, "action": "downgraded to listed_only"})
                v.status = "listed_only"
                v.rationale = "Only named in a keyword or skills list; no project or work evidence cited."
            elif all(_is_list_or_assertion(c) for c in cited_chunks):
                corrections.append({"requirement_id": v.requirement_id, "issue": "assertion_without_work",
                                    "detail": v.status, "action": "downgraded to listed_only"})
                v.status = "listed_only"
                v.rationale = "Self-assertion of skill without concrete project or work activity."
        if not v.quote and v.evidence_ids:
            v.quote = by_id[v.evidence_ids[0]]["text"][:160]
        out.append(v)
    corrections += apply_years_gate(out, job, resume_doc)
    return out, corrections


# ============================================================================ job-description echo (2.3)
# AI "tailoring" tools rewrite résumés with the job ad's own phrases, sometimes inventing work. No text screener can
# prove a claim false, but a work line that repeats a phrase distinctive to THIS job ad is worth asking about. This is a
# recruiter-facing flag (shown with the shared phrase, added to "clarify in interview"); it never changes the score.
_ECHO_STOP = set("""a an and or of the in on for with to from by as at is are be been was were this that these those it its
our your their his her we you they i me my us using use used via into over under across within without about after before
during while than then so such also other another any all each every more most some no not only own same very can will
would should could may might must have has had do does did done make made get got like etc e g eg ie similar plus good
nice have strong experience experienced years year ability skills skill knowledge team teams work working worked""".split())


def _stem(w: str) -> str:
    for suf in ("ations", "ation", "ments", "ment", "ings", "ing", "ies", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def _content_tokens(text: str) -> list[tuple[str, int, int]]:
    """(stem, start, end) for each content word."""
    return [(_stem(m.group(0)), m.start(), m.end()) for m in re.finditer(r"[a-z][a-z0-9+#]*", text.lower())
            if m.group(0) not in _ECHO_STOP and len(m.group(0)) > 1]


def _trigrams(tokens) -> set:
    st = [t[0] for t in tokens]
    return {tuple(st[i:i + 3]) for i in range(len(st) - 2)}


def job_text(job: dict) -> str:
    return " \n".join(str(job.get(k) or "") for k in ("description", "requirements", "responsibilities"))


def jd_echo(job: dict, chunks: list[dict], other_job_texts: list[str]) -> dict[str, list[str]]:
    """{excerpt_id: [phrases]} for work/summary excerpts sharing a three-content-word phrase that is distinctive to
    this job's ad (absent from every other job's ad). Phrases are returned as written in the résumé."""
    distinctive = _trigrams(_content_tokens(job_text(job)))
    for t in other_job_texts:
        distinctive -= _trigrams(_content_tokens(t))
    out: dict[str, list[str]] = {}
    for c in chunks:
        if c["section"] in EXCLUDED_SECTIONS or c["section"] in LIST_SECTIONS:
            continue
        toks = _content_tokens(c["text"])
        spans = [(toks[i][1], toks[i + 2][2]) for i in range(len(toks) - 2)
                 if (toks[i][0], toks[i + 1][0], toks[i + 2][0]) in distinctive]
        merged: list[list[int]] = []
        for a0, a1 in spans:                       # overlapping matches become one phrase
            if merged and a0 <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], a1)
            else:
                merged.append([a0, a1])
        if merged:
            out[c["id"]] = [" ".join(c["text"][a0:a1].split()) for a0, a1 in merged][:3]
    return out


# ============================================================================ scoring
def _section_score(reqs: list[Requirement], verdicts: dict[str, Verdict]) -> float | None:
    num = den = 0.0
    for r in reqs:
        v = verdicts.get(r.id)
        w = WEIGHT[r.importance]
        den += w
        num += w * CREDIT[v.status if v else "not_found"]
    return round(100 * num / den, 1) if den else None


def score(job: JobProfile, verdicts: list[Verdict], achievements_verified: int, links: dict) -> dict:
    vmap = {v.requirement_id: v for v in verdicts}
    by_kind = lambda ks: [r for r in job.requirements if r.kind in ks]
    sections = {
        "skills": _section_score(by_kind({"skill"}), vmap),
        "experience_projects": _section_score(by_kind({"experience", "domain", "other"}), vmap),
        "education_certifications": _section_score(by_kind({"education"}), vmap),
        "achievements": float([0, 50, 75, 100][min(achievements_verified, 3)]),
        "social_validation": float([0, 40, 70, 100][min(sum(1 for k in ("github", "linkedin", "portfolio")
                                                              if links.get(k)), 3)]),
    }
    applicable = {k: w for k, w in CUMULATIVE_WEIGHTS.items() if sections[k] is not None}
    total_w = sum(applicable.values())
    cumulative = round(sum(sections[k] * w for k, w in applicable.items()) / total_w, 1) if total_w else 0.0
    counts = {s: sum(1 for v in verdicts if v.status == s) for s in CREDIT}
    return {
        "cumulative_ranking_score": cumulative,
        "section_scores": sections,
        "evidence_counts": counts,
        "method": {
            "credit_per_status": CREDIT,
            "importance_weights": WEIGHT,
            "cumulative_weights": {k: round(w / total_w, 3) for k, w in applicable.items()} if total_w else {},
            "notes": [
                "Section scores = weighted share of job requirements with verified résumé evidence.",
                "Education is scored only when the job states an education requirement.",
                "Achievements: 0/1/2/3+ verified role-relevant achievements → 0/50/75/100.",
                "Professional links are presence-only (not verified) and excluded from the cumulative score.",
                "This is an evidence-coverage score, not a probability of job success.",
            ],
        },
    }
