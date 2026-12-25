"""HireX film v3: startup pitch. Hook (AI-tailored résumé, real run) → recruiter deep dive (real footage) → candidate side
(real footage) → bias (AIF360) → architecture & scale (Kafka, measured) → close. Every number is loaded from a data
file or report and asserted against what the voice says."""
import json
import os

from common import *
from common import warp

REP = os.path.join(VP, "..", "backend", "eval", "reports")
FAIR = json.load(open(os.path.join(VP, "..", "backend", "fairness", "reports", "latest.json")))
TAIL = json.load(open(os.path.join(DATA, "tailored_scores.json")))["versions"]
TBOX = json.load(open(os.path.join(DATA, "jake_tailored_boxes.json")))
QB = {r["workers"]: r for r in json.load(open(os.path.join(REP, "queue_benchmark_latest.json")))["runs"]}
ECHO = json.load(open(os.path.join(REP, "jd_echo_latest.json")))
LOG = [l.strip() for l in open(os.path.join(DATA, "worker_log_excerpt.txt")) if l.strip()]
AI_PROMPT = json.load(open(os.path.join(DATA, "jake_tailored_ai_output.json")))["prompt"]
URL_R = "localhost · HireX · Tarang Payments · Applications"
URL_C = "localhost · HireX · Jake's dashboard"

# what the voice says, checked against the data
assert round(TAIL["original"]["keyword_match"]) == 29 and round(TAIL["ai_tailored"]["keyword_match"]) == 53
assert TAIL["original"]["plain_ai_score"] == 75.0 and TAIL["ai_tailored"]["plain_ai_score"] == 95.0
assert QB[1]["analyses"] == 12 and round(QB[1]["wall_seconds"]) == 150 and round(QB[3]["wall_seconds"]) == 38
assert ECHO["real_resumes_vs_their_job_ad"]["share_with_2_or_more"] <= 0.025 and ECHO["jake"]["jake_tailored"]["lines_flagged"] == 4

CAP_CSS = f"""
.cap {{ position: absolute; left: 160px; top: 1022px; height: 46px; display: flex; align-items: center; gap: 12px;
        font-size: 30px; font-weight: 600; color: {INK}; opacity: 0; white-space: nowrap; }}
.cap b {{ font-weight: 800; }} .cap .dot {{ width: 12px; height: 12px; border-radius: 50%; background: {DEM}; }}
.cap .dot.amb {{ background: {LST}; }}
.stage {{ position: absolute; inset: 0; background: {DESK}; }}
"""


def caps(prefix, items):
    return "".join(f'<div class="cap" id="{prefix}-{i}"><span class="dot{" amb" if amb else ""}"></span>{h}</div>' for i, h, amb in items)


def cap_js(prefix, i, t_in, t_out):
    return f"inFade(tl, '#{prefix}-{i}', {t_in:.3f}, 0.3); out(tl, '#{prefix}-{i}', {t_out:.3f}, 0.25);"


class Cut:
    """Lays footage segments end to end as planned, then warps them onto the voiced timeline (common.warp): each segment
    starts where its planned moment now falls and its playback rate stretches to fill the slot. Remembers named marks."""
    def __init__(self, scene=None):
        self.k, self.nt, self.items = scene, 0.0, []

    def add(self, clip, m_in, m_out, rate=1.0, label=None):
        mk, _ = marks(clip)
        a = mk.get(m_in, m_in) if isinstance(m_in, str) else m_in
        b = mk.get(m_out, m_out) if isinstance(m_out, str) else m_out
        self.items.append(dict(clip=clip, a=a, b=b, ns=self.nt, ne=round(self.nt + (b - a) / rate, 3), label=label, mk=mk))
        self.nt = self.items[-1]["ne"]
        return self.items[-1]["ns"]

    def _w(self, t):
        if not self.k:
            return t
        w, end_, d = warp(self.k, t), warp(self.k, self.nt), SC[self.k][1] - SC[self.k][0]
        if end_ > d:                       # footage longer than the scene: compress what follows the last line's start
            i = [p[0] for p in PLAN].index(self.k)
            last = max(VO[j] for j in PLAN[i][2]) - SC[self.k][0]
            if w > last:
                w = last + (w - last) * (d - last) / (end_ - last)
        return round(w, 3)

    @property
    def t(self):
        return self._w(self.nt)

    @property
    def segs(self):
        out = []
        for it in self.items:
            s0, s1 = self._w(it["ns"]), self._w(it["ne"])
            out.append(seg(it["clip"], s0, it["a"], it["b"], rate=round((it["b"] - it["a"]) / (s1 - s0), 3)))
        return out

    @property
    def at(self):
        out = {}
        for it in self.items:
            s0, s1 = self._w(it["ns"]), self._w(it["ne"]); r_ = (it["b"] - it["a"]) / (s1 - s0)
            for name, t in it["mk"].items():
                if it["a"] <= t <= it["b"]:
                    out.setdefault(f"{it['clip']}.{name}", round(s0 + (t - it["a"]) / r_, 3))
            if it["label"]:
                out[it["label"]] = s0
        return out


# ------------------------------------------------------------------------------------------ s1 hook
def s1():
    k = "s1"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    S = 0.5; W, H = 1530 * S, 1980 * S
    hl = "".join(f'<div class="hl" style="left:{b["x"]*S-6:.0f}px;top:{b["y"]*S-4:.0f}px;width:{b["w"]*S+12:.0f}px;height:{b["h"]*S+8:.0f}px"></div>'
                 for b in TBOX["boxes"])
    prompt_line = "Tailor my résumé to this job description so it passes ATS filters and makes me look like a strong match."
    assert prompt_line[:60] in " ".join(AI_PROMPT.split())
    o, t = TAIL["original"], TAIL["ai_tailored"]
    body = f"""
    <div class="stage"></div>
    <div id="s1-a" class="pg" style="width:{W:.0f}px;height:{H:.0f}px"><img src="assets/img/jake_page.png" style="width:{W:.0f}px" alt="Jake Ryan's résumé"></div>
    <div id="s1-b" class="pg" style="width:{W:.0f}px;height:{H:.0f}px"><img src="assets/img/jake_tailored_page.png" style="width:{W:.0f}px" alt="AI-tailored version">{hl}</div>
    <div id="s1-tagA" class="tg">Jake's Resume · open-source template, used as-is</div>
    <div id="s1-tagB" class="tg amber">AI-tailored version · real output, invented lines highlighted</div>
    <div id="s1-chat" class="card"><div class="ck">the prompt candidates type</div><div class="cq">“{esc(prompt_line)}”</div>
      <div class="cm"><span class="dotm"></span>an AI model rewrites the résumé</div></div>
    <div id="s1-meters" class="card">
      <div class="mt">Same résumé, before → after AI tailoring</div>
      <div class="mr" id="s1-m1"><div class="ml">ATS-style keyword match</div><div class="mv"><span class="b">{o['keyword_match']:.0f}%</span> → <span class="a red">{t['keyword_match']:.0f}%</span></div></div>
      <div class="mr" id="s1-m2"><div class="ml">one plain AI call</div><div class="mv"><span class="b">{o['plain_ai_score']:.0f}</span> → <span class="a red">{t['plain_ai_score']:.0f}</span></div></div>
    </div>
    <div id="s1-ava" class="big">AI versus AI.</div>
    <div id="s1-title"><div class="tw">Hire<span>X</span></div><div class="ts">evidence-based hiring, for both sides of the table</div></div>
    """
    css = CAP_CSS + f"""
    .pg {{ position: absolute; top: 40px; left: {(1920 - W) / 2:.0f}px; background: #fff; box-shadow: 0 18px 50px rgba(0,0,0,0.13); overflow: hidden; }}
    .pg img {{ position: absolute; left: 0; top: 0; }}
    #s1-b {{ opacity: 0; }}
    .hl {{ position: absolute; background: rgba(245,158,11,0.32); border-bottom: 3px solid {LST}; opacity: 0; }}
    .tg {{ position: absolute; left: 50%; top: 990px; transform: translateX(-50%); padding: 12px 22px; border-radius: 10px; background: {INK}; color: #fff;
           font-size: 28px; font-weight: 600; white-space: nowrap; opacity: 0; }}
    .tg.amber {{ background: {LST}; }}
    #s1-chat {{ left: 1080px; top: 300px; width: 700px; padding: 28px 32px; opacity: 0; }}
    .ck {{ font-size: 28px; font-weight: 600; color: {INK2}; }} .cq {{ font-size: 34px; font-weight: 700; margin-top: 12px; line-height: 1.3; }}
    .cm {{ display: flex; align-items: center; gap: 12px; font-size: 28px; font-weight: 600; margin-top: 18px; color: {INK2}; }}
    .dotm {{ width: 16px; height: 16px; border-radius: 50%; background: {INK}; }}
    #s1-meters {{ left: 1080px; top: 330px; width: 720px; padding: 30px 34px; opacity: 0; }}
    .mt {{ font-size: 30px; font-weight: 700; }} .mr {{ margin-top: 26px; opacity: 0; }}
    .ml {{ font-size: 30px; font-weight: 600; color: {INK2}; }} .mv {{ font-size: 64px; font-weight: 800; letter-spacing: -0.03em; margin-top: 4px; }}
    .mv {{ white-space: nowrap; }} .mv .b {{ color: {INK2}; }} .mv .a.red {{ color: {RED}; }}
    #s1-ava {{ position: absolute; left: 1080px; top: 760px; font-size: 76px; font-weight: 800; letter-spacing: -0.03em; opacity: 0; }}
    .big {{ white-space: nowrap; }}
    #s1-title {{ position: absolute; inset: 0; background: {BLACK}; opacity: 0; }}
    #s1-title .tw {{ position: absolute; left: 160px; top: 390px; color: #fff; font-size: 150px; font-weight: 800; letter-spacing: -0.05em; }}
    #s1-title .tw span {{ color: #4ADE80; }}
    #s1-title .ts {{ position: absolute; left: 166px; top: 590px; color: #D4D4D4; font-size: 44px; font-weight: 600; }}
    """
    t_tail = r(at("h2", "tailor"))
    js = f"""
      tl.fromTo('#s1-a', {{ scale: 1.0 }}, {{ scale: 1.06, duration: {r(at('h2')) - 0.2:.2f}, ease: 'power1.inOut' }}, 0);
      inUp(tl, '#s1-tagA', 0.6, 0.5); out(tl, '#s1-tagA', {t_tail - 0.3:.3f}, 0.25);
      tl.to('#s1-a', {{ x: -420, scale: 0.9, duration: 0.8, ease: 'power2.inOut' }}, {r(at('h2')) - 0.1:.3f});
      inUp(tl, '#s1-chat', {r(at('h2', 'AI')):.3f});
      tl.set('#s1-b', {{ x: -420, scale: 0.9 }}, 0);
      tl.to('#s1-b', {{ opacity: 1, duration: 0.5 }}, {r(at('h3')) - 0.2:.3f});
      tl.to('#s1-a', {{ opacity: 0, duration: 0.4 }}, {r(at('h3')) - 0.1:.3f});
      out(tl, '#s1-chat', {r(at('h3', 'pytest')) - 0.3:.3f}, 0.3);
      inUp(tl, '#s1-tagB', {r(at('h3', 'invented')):.3f}, 0.4);
      tl.to('#s1-b .hl', {{ opacity: 1, duration: 0.25, stagger: 0.35 }}, {r(at('h3', 'pytest')) - 0.2:.3f});
      out(tl, '#s1-tagB', {r(at('h4')) - 0.3:.3f}, 0.25);
      inUp(tl, '#s1-meters', {r(at('h4')) - 0.2:.3f});
      tl.to('#s1-m1', {{ opacity: 1, duration: 0.3 }}, {r(at('h4', 'keyword')):.3f});
      tl.to('#s1-m2', {{ opacity: 1, duration: 0.3 }}, {r(at('h4', 'plain')):.3f});
      inBlur(tl, '#s1-ava', {r(at('h5')):.3f}, 0.25);
      tl.to('#s1-meters', {{ opacity: 0.35, duration: 0.4 }}, {r(at('h5', 'stopped')):.3f});
      tl.to('#s1-meters, #s1-ava, #s1-b', {{ opacity: 0, duration: 0.25, ease: 'power3.in' }}, {r(end('h5')) + 0.05:.3f});
      tl.to('#s1-title', {{ opacity: 1, duration: 0.35, ease: 'power2.inOut' }}, {r(end('h5')) + 0.25:.3f});
      tl.fromTo('#s1-title .tw', {{ opacity: 0, filter: 'blur(10px)' }}, {{ opacity: 1, filter: 'blur(0px)', duration: 0.4 }}, {r(end('h5')) + 0.45:.3f});
      tl.fromTo('#s1-title .ts', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, {r(end('h5')) + 0.9:.3f});
      tl.to('#root > *', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s2 recruiter
def s2():
    k = "s2"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    c = Cut(k)
    c.add("r1", 0.0, "row", rate=1.2)                                  # list (r1, r2)
    c.add("r1", "row", "reliability", rate=1.0)                        # open Jake, score (r3)
    c.add("r1", "reliability", "evidence", rate=1.0)                   # reliability note (r4, r5)
    c.add("r1", "evidence", "clarify", rate=1.15)                      # echo pills (r6)
    c.add("r1", "clarify", "notes", rate=1.4)                          # clarify in interview (r6)
    c.add("r4", "open", "asked", rate=1.5)                             # assistant: type the question (r7)
    c.add("r4", "asked", "answered", rate=3.5)                         # model thinking, fast-forwarded
    c.add("r4", "answered", 21.5, rate=1.0)                            # cited answer
    c.add("asha", "tab", 12.5, rate=1.0)                               # paraphrase (r8, r9)
    c.add("rec", "ev_writing", 33.5, rate=1.0)                         # listed only, original Jake (r9)
    c.add("r2", "search_card", "compare_card", rate=1.5)               # talent search (r10)
    c.add("r2", "compare_card", 26.0, rate=2.0)                        # compare (r11)
    c.add("r1", "notes", 56.0, rate=2.0, label="notes2")               # notes + status history (r11)
    c.add("remeasure", 1.5, 10.6, rate=1.2)                            # candidate replaces résumé (r12)
    c.add("remeasure_r", 0.0, 13.0, rate=1.25)                         # recruiter sees 72 (r13)
    A = c.at
    assert c.t <= d + 0.5, (c.t, d)
    body = f"""
    <div class="stage"></div>
    {window(k, URL_R, c.segs)}
    {caps(k, [("a", "ranked by <b>verified evidence</b> · analysed in the background", False),
              ("b", "4 lines echo the job ad · <b>about 2%</b> of 799 real résumés echo it twice or more", True),
              ("c", "flag + interview question · <b>the score is not secretly cut</b>", True),
              ("d", "every answer cites its excerpt · A1:E9 = Jake, line 9", False),
              ("e", "“prevent duplicate payments” ← “idempotent checkout retries”", False),
              ("f", "semantic search across <b>every résumé</b> the company has seen", False),
              ("g", "notes and status history · every decision is a person's", False),
              ("h", "résumé replaced → re-analysed by a Kafka worker → <b>72.0</b>, flags gone", False)])}
    """
    js = f"""
      const C = '#{k}-cam';
      cam(tl, C, 0, 1, 0.5, 0.5);
      cam(tl, C, {A['r1.row'] - 1.2:.3f}, 1.35, 0.7, 0.55, 0.9);
      cam(tl, C, {A['r1.overview'] - 0.1:.3f}, 1.0, 0.5, 0.5);  cam(tl, C, {A['r1.overview'] + 0.3:.3f}, 1.15, 0.5, 0.4, 0.8);
      cam(tl, C, {A['r1.reliability'] + 0.6:.3f}, 1.15, 0.45, 0.55, 0.9);
      cam(tl, C, {A['r1.evidence']:.3f}, 1.0, 0.5, 0.5);         cam(tl, C, {A['r1.ev_writing'] + 0.3:.3f}, 1.12, 0.5, 0.55, 0.9);
      cam(tl, C, {A['r1.clarify'] + 0.2:.3f}, 1.15, 0.6, 0.45, 0.9);
      cam(tl, C, {A['r4.open']:.3f}, 1.0, 0.5, 0.5);             cam(tl, C, {A['r4.answered'] - 0.2:.3f}, 1.15, 0.55, 0.3, 0.8);
      cam(tl, C, {A['asha.tab']:.3f}, 1.0, 0.5, 0.5);            cam(tl, C, {A['asha.r2'] + 0.3:.3f}, 1.2, 0.47, 0.55, 0.9);
      cam(tl, C, {A['rec.ev_writing']:.3f}, 1.15, 0.5, 0.55);
      cam(tl, C, {A['r2.search_card']:.3f}, 1.0, 0.5, 0.5);
      cam(tl, C, {A['r2.compare_card']:.3f}, 1.0, 0.5, 0.5);
      cam(tl, C, {A['notes2']:.3f}, 1.0, 0.5, 0.5);            cam(tl, C, {A['r1.status'] - 0.3:.3f}, 1.15, 0.45, 0.55, 0.8);
      cam(tl, C, {A['remeasure.uploaded']:.3f}, 1.35, 0.5, 0.22, 0.6);
      cam(tl, C, {A['remeasure_r.recruiter']:.3f}, 1.0, 0.5, 0.5); cam(tl, C, {A['remeasure_r.recruiter'] + 0.6:.3f}, 1.15, 0.5, 0.4, 0.8);
      {cap_js(k, 'a', r(at('r2')), A['r1.row'] - 0.2)}
      {cap_js(k, 'b', r(at('r4', 'Four')), r(end('r5')) + 0.3)}
      {cap_js(k, 'c', r(at('r6')), A['r4.open'] - 0.2)}
      {cap_js(k, 'd', A['r4.answered'], A['asha.tab'] - 0.2)}
      {cap_js(k, 'e', r(at('r8', 'idempotent')) - 0.2, A['rec.ev_writing'] - 0.1)}
      {cap_js(k, 'f', r(at('r10')), A['r2.compare_card'] - 0.2)}
      {cap_js(k, 'g', A['notes2'] + 0.3, A['remeasure.uploaded'] - 1.4)}
      {cap_js(k, 'h', r(at('r13')), d - 0.35)}
    """
    return scene_file(k, d, body, js, CAP_CSS)


# ------------------------------------------------------------------------------------------ s3 candidate
def s3():
    k = "s3"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    c = Cut(k)
    c.add("cand1t", "dashboard", "recs", rate=1.3)                     # upload → parsed (c1, c2)
    c.add("cand1t", "recs", "check", rate=1.25)                        # matches + why (c2)
    c.add("cand1t", "check", "result", rate=7.0)                       # the live check (fast-forward the wait)
    c.add("cand1t", "result", "end", rate=1.6)                        # banner + verdicts (c3, c4)
    c.add("cand2t", 0.3, "submitted", rate=1.9, label="apply")                        # apply (c5)
    c.add("cand2t", "applications", 26.0, rate=1.0)                    # track
    A = c.at
    assert c.t <= d + 0.5, (c.t, d)
    body = f"""
    <div class="stage"></div>
    {window(k, URL_C, c.segs)}
    {caps(k, [("a", "parsed on the server · numbered excerpts · every section found", False),
              ("b", "matched by meaning, with the lines behind each match", False),
              ("c", "Check my résumé · <b>the same check the recruiter sees</b>", False),
              ("d", "copied job-ad lines flagged <b>before</b> he applies", True),
              ("e", "consent first · form prefilled · track, update or withdraw", False)])}
    """
    js = f"""
      const C = '#{k}-cam';
      cam(tl, C, 0, 1, 0.5, 0.5);
      cam(tl, C, {A['cand1t.parsed'] - 0.2:.3f}, 1.3, 0.42, 0.55, 0.8);
      cam(tl, C, {A['cand1t.recs']:.3f}, 1.0, 0.5, 0.5);         cam(tl, C, {A['cand1t.why'] + 0.3:.3f}, 1.3, 0.45, 0.6, 0.8);
      cam(tl, C, {A['cand1t.check']:.3f}, 1.0, 0.5, 0.5);
      cam(tl, C, {A['cand1t.result'] + 0.1:.3f}, 1.3, 0.5, 0.32, 0.8);
      cam(tl, C, {A['cand1t.result'] + 3.6:.3f}, 1.25, 0.5, 0.5, 0.9);
      cam(tl, C, {A['apply']:.3f}, 1.0, 0.5, 0.5);         cam(tl, C, {A['cand2t.consent'] - 0.3:.3f}, 1.45, 0.5, 0.72, 0.7);
      cam(tl, C, {A['cand2t.applications']:.3f}, 1.6, 0.32, 0.22);
      {cap_js(k, 'a', A['cand1t.parsed'] + 0.2, A['cand1t.recs'] - 0.2)}
      {cap_js(k, 'b', A['cand1t.recs'] + 0.3, r(at('c3', 'Check')) - 0.35)}
      {cap_js(k, 'c', r(at('c3', 'Check')), A['cand1t.result'] + 1.0)}
      {cap_js(k, 'd', A['cand1t.result'] + 1.2, A['apply'] - 0.2)}
      {cap_js(k, 'e', A['apply'] + 0.5, d - 0.35)}
    """
    return scene_file(k, d, body, js, CAP_CSS)


# ------------------------------------------------------------------------------------------ s4 bias
def s4():
    k = "s4"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    hx, nv = FAIR["scorers"]["hirex_evidence"], FAIR["scorers"]["naive_fulltext"]
    f_hx, f_nv = round(hx["counterfactual"]["decision_flip_rate"] * 100), round(nv["counterfactual"]["decision_flip_rate"] * 100)
    assert (f_hx, f_nv) == (0, 13)
    n = FAIR["population"]["per_group"] * 2
    body = f"""
    <div id="s4-h"><div class="t4">Does the shortlist change if only the name changes?</div>
      <div class="s4">IBM AIF360 audit · {n} fictional candidates · counterfactual twins · shortlist = top 30%</div></div>
    <div class="row4" id="s4-r1"><div class="l4">naive text-matching scorer</div><div class="tr"><div class="bf red" style="width:{f_nv * 70}px"></div><span class="v4">{f_nv}%</span></div></div>
    <div class="row4" id="s4-r2"><div class="l4">HireX evidence score</div><div class="tr"><div class="bf grn" style="width:6px"></div><span class="v4 g">{f_hx}%</span></div></div>
    <div class="ft">decisions that flipped when name &amp; background were swapped</div>
    """
    css = f"""
    #s4-h {{ position: absolute; left: 140px; top: 150px; }} .t4 {{ font-size: 64px; font-weight: 700; letter-spacing: -0.03em; }}
    .s4 {{ font-size: 30px; color: {INK2}; margin-top: 14px; font-weight: 500; opacity: 0; }}
    .row4 {{ position: absolute; left: 140px; width: 1640px; opacity: 0; }} #s4-r1 {{ top: 430px; }} #s4-r2 {{ top: 620px; }}
    .l4 {{ font-size: 38px; font-weight: 700; margin-bottom: 14px; }} .tr {{ display: flex; align-items: center; height: 70px; }}
    .bf {{ height: 64px; border-radius: 8px; transform-origin: 0 50%; }} .bf.red {{ background: {RED}; }} .bf.grn {{ background: {DEM}; }}
    .v4 {{ font-size: 60px; font-weight: 800; margin-left: 22px; }} .v4.g {{ color: {DEM}; }}
    .ft {{ position: absolute; left: 140px; top: 860px; font-size: 32px; color: {INK2}; font-weight: 600; opacity: 0; }}
    """
    js = f"""
      words(tl, '#s4-h .t4', 0.2);
      inFade(tl, '#s4-h .s4', {r(at('b1', 'IBM')):.3f});
      inFade(tl, '.ft', {r(at('b2')):.3f});
      tl.to('#s4-r2', {{ opacity: 1, duration: 0.3 }}, {r(at('b2', 'zero')) - 0.3:.3f});
      tl.to('#s4-r1', {{ opacity: 1, duration: 0.3 }}, {r(at('b2', 'naive')) - 0.3:.3f});
      tl.fromTo('#s4-r1 .bf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: 'expo.out' }}, {r(at('b2', '13')) - 0.4:.3f});
      tl.to('#s4-h, .row4, .ft', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s5 architecture & scale
def s5():
    """Architecture in real 3D (gen-ed's Arch3D engine, time-pure render(t)). Four tiers; one request travels the real
    call paths; labels appear as the narration names each part. Every block exists in this repo."""
    k = "s5"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    T = lambda line, word=None, dt=0.0: round(r(at(line, word)) + dt, 2)
    INKc, BL, GR, YL, PU, OR = "#141414", "#2563EB", "#16A34A", "#F59E0B", "#7C3AED", "#F97316"
    L = lambda name, sub=None, **kw: dict({"name": name, **({"sub": sub} if sub else {})}, **kw)
    t_api, t_kafka, t_graph, t_scale, t_models = T("ar2"), T("ar3"), T("ar4"), T("a4"), T("a5")
    objs = [
        # ① apps
        {"id": "l1", "kind": "plate", "p": [0, -0.2, -7.5], "w": 34, "d": 7.5, "hh": 0.3, "c": "#ffffff", "edge": INKc, "t0": 0.1,
         "label": L("① Apps", "Next.js 15 · candidates and recruiters", plain=True, t0=0.5, t1=t_kafka, dx=-12.5, dz=3.2, dy=0.1)},
        {"id": "sc1", "kind": "screen", "img": "assets/img/scr_dash.jpg", "p": [-13.5, 0, -8], "t0": 0.4, "c": GR},
        {"id": "sc2", "kind": "screen", "img": "assets/img/scr_check.jpg", "p": [-8.1, 0, -8], "t0": 0.55, "c": GR},
        {"id": "sc3", "kind": "screen", "img": "assets/img/scr_list.jpg", "p": [-2.7, 0, -8], "t0": 0.7, "c": BL},
        {"id": "sc4", "kind": "screen", "img": "assets/img/scr_evid.jpg", "p": [2.7, 0, -8], "t0": 0.85, "c": BL},
        {"id": "sc5", "kind": "screen", "img": "assets/img/scr_asst.jpg", "p": [8.1, 0, -8], "t0": 1.0, "c": BL},
        {"id": "sc6", "kind": "screen", "img": "assets/img/scr_search.jpg", "p": [13.5, 0, -8], "t0": 1.15, "c": BL},
        # ② service & data
        {"id": "l2", "kind": "plate", "p": [0, -0.2, 0.5], "w": 34, "d": 6.5, "hh": 0.3, "c": "#F3F4F6", "edge": INKc, "t0": T("ar1", "every request", -0.6),
         "label": L("② Service & data", "FastAPI · MongoDB · Qdrant", plain=True, t0=t_api, t1=t_graph, dx=-12.5, dz=2.7, dy=0.1)},
        {"id": "next", "kind": "block", "text": "Next.js", "p": [-12.6, 0, 0.5], "w": 3.4, "t0": T("ar1", "Next"), "flash": [T("ar1", "Next")]},
        {"id": "ten", "kind": "block", "text": "tenant check", "c": "#FEF3C7", "p": [-7.4, 0, 0.5], "w": 4.4, "t0": T("ar1", "checked"), "flash": [T("ar1", "checked")],
         "label": L("Every request checked", "against the company that owns the data", dot=YL, t0=T("ar1", "checked", 0.3), t1=t_api + 1.5)},
        {"id": "api", "kind": "block", "text": "FastAPI /v1", "c": INKc, "tc": "#ffffff", "p": [-1.6, 0, 0.5], "w": 4.4, "t0": T("ar2", "FastAPI"), "flash": [T("ar2", "FastAPI")],
         "label": L("AI service · REST /v1", "parse · search · résumé check", dot=INKc, t0=T("ar2", "FastAPI", 0.3), t1=t_kafka + 1.0)},
        {"id": "parse", "kind": "block", "text": "parser", "p": [3.6, 0, 0.5], "w": 3.0, "t0": T("ar2", "parses"), "flash": [T("ar2", "parses")]},
        {"id": "mongo", "kind": "db", "c2": GR, "p": [8.2, 0, 0.5], "t0": T("ar2", "MongoDB"), "flash": [T("ar2", "MongoDB")],
         "label": L("MongoDB", "cited excerpts · analyses · cache", dot=GR, t0=T("ar2", "MongoDB", 0.3), t1=t_kafka + 1.0)},
        {"id": "qd", "kind": "db", "c2": PU, "p": [12.8, 0, 0.5], "t0": T("ar2", "Qdrant"), "flash": [T("ar2", "Qdrant")],
         "label": L("Qdrant", "vectors · search both ways", dot=PU, t0=T("ar2", "Qdrant", 0.3), t1=t_kafka + 1.0)},
        # ③ queue & workers
        {"id": "l3", "kind": "plate", "p": [0, -0.2, 8], "w": 34, "d": 7, "hh": 0.3, "c": "#ffffff", "edge": INKc, "t0": t_kafka - 0.4,
         "label": L("③ Kafka & workers", "at-least-once · scale by adding workers", plain=True, t0=t_kafka, t1=t_models, dx=-12.5, dz=2.9, dy=0.1)},
        {"id": "kafka", "kind": "block", "text": "Kafka", "c": INKc, "tc": "#ffffff", "p": [-12.4, 0, 8], "w": 3.4, "t0": T("ar3", "Kafka"), "flash": [T("ar3", "Kafka")],
         "label": L("analysis.requests", "6 partitions · keyed by application", dot=BL, t0=T("ar3", "Kafka", 0.3), t1=t_graph + 0.5)},
        {"id": "w1", "kind": "block", "text": "worker 1", "c": "#DBEAFE", "p": [-6.6, 0, 6.6], "w": 3.4, "t0": T("ar3", "Workers")},
        {"id": "w2", "kind": "block", "text": "worker 2", "c": "#DBEAFE", "p": [-6.6, 0, 8.0], "w": 3.4, "t0": T("ar3", "Workers", 0.15)},
        {"id": "w3", "kind": "block", "text": "worker 3", "c": "#DBEAFE", "p": [-6.6, 0, 9.4], "w": 3.4, "t0": T("ar3", "Workers", 0.3),
         "label": L("one consumer group", "a crash means a retry", dot=BL, t0=T("ar3", "crash"), t1=t_graph + 0.5)},
        {"id": "graph", "kind": "agents", "p": [2.6, 0, 8], "t0": T("ar4", "LangGraph"), "flash": [T("ar4", "agents")],
         "lane": [[T("ar4", "agents"), T("ar4", "agents", 2.0)]] * 5,
         "label": L("LangGraph specialists", "skills · experience · education · …", dot=PU, t0=T("ar4", "agents", 0.2), t1=t_models)},
        {"id": "ver", "kind": "block", "text": "verifier", "c": GR, "tc": "#ffffff", "p": [10.2, 0, 7.0], "w": 3.4, "t0": T("ar4", "verifies"), "flash": [T("ar4", "verifies")],
         "label": L("plain-code verifier", "citations · quotes · list-only", dot=GR, t0=T("ar4", "verifies", 0.2), t1=t_models)},
        {"id": "score", "kind": "block", "text": "score", "p": [14.2, 0, 9.2], "w": 2.8, "t0": T("ar4", "formula"), "flash": [T("ar4", "formula")],
         "label": L("fixed formula", "same input → same score", dot=INKc, t0=T("ar4", "formula", 0.2), t1=t_models)},
        # ④ models
        {"id": "l4", "kind": "plate", "p": [0, -0.2, 15], "w": 34, "d": 5.5, "hh": 0.3, "c": "#F3F4F6", "edge": INKc, "t0": t_models - 0.4,
         "label": L("④ Model providers", "interchangeable · validated answers cached", plain=True, t0=t_models, dx=-12.5, dz=2.4, dy=0.1)},
        {"id": "gG", "kind": "gem", "c": BL, "p": [-4.0, 0, 15], "t0": T("a5", "Gemini"), "flash": [T("a5", "Gemini")],
         "label": L("Gemini", "primary", dot=BL, t0=T("a5", "Gemini", 0.2))},
        {"id": "gQ", "kind": "gem", "c": OR, "p": [1.6, 0, 15], "t0": T("a5", "Groq"), "flash": [T("a5", "Groq")],
         "label": L("Groq", "fallback", dot=OR, t0=T("a5", "Groq", 0.2))},
        {"id": "gO", "kind": "gem", "c": PU, "p": [7.2, 0, 15], "t0": T("a5", "OpenRouter"), "flash": [T("a5", "OpenRouter")],
         "label": L("OpenRouter", "fallback", dot=PU, t0=T("a5", "OpenRouter", 0.2))},
        {"id": "cache", "kind": "block", "text": "LLM cache", "p": [12.8, 0, 15], "w": 3.8, "t0": T("a5", "cached"), "flash": [T("a5", "cached")]},
    ]
    pipes = [
        {"a": "sc2", "b": "next", "t0": T("ar1", "Next", 0.2), "c": GR, "n": 3, "lift": 2.2},
        {"a": "sc4", "b": "next", "t0": T("ar1", "Next", 0.4), "c": BL, "n": 3, "lift": 2.6},
        {"a": "next", "b": "ten", "t0": T("ar1", "checked"), "c": YL, "n": 2},
        {"a": "ten", "b": "api", "t0": T("ar2", "FastAPI", 0.2), "c": INKc, "n": 2},
        {"a": "api", "b": "parse", "t0": T("ar2", "parses", 0.1), "c": INKc, "n": 2},
        {"a": "parse", "b": "mongo", "t0": T("ar2", "MongoDB", 0.1), "c": GR, "n": 3},
        {"a": "api", "b": "qd", "t0": T("ar2", "Qdrant", 0.1), "c": PU, "n": 3, "lift": 2.0},
        {"a": "api", "b": "kafka", "t0": T("ar3", "event"), "c": BL, "n": 4, "lift": 2.6},
        {"a": "kafka", "b": "w1", "t0": T("ar3", "Workers"), "c": BL, "n": 2},
        {"a": "kafka", "b": "w2", "t0": T("ar3", "Workers", 0.1), "c": BL, "n": 2},
        {"a": "kafka", "b": "w3", "t0": T("ar3", "Workers", 0.2), "c": BL, "n": 2},
        {"a": "w2", "b": "graph", "t0": T("ar4", "LangGraph"), "c": PU, "n": 3},
        {"a": "graph", "b": "ver", "t0": T("ar4", "verifies"), "c": GR, "n": 3},
        {"a": "ver", "b": "score", "t0": T("ar4", "formula"), "c": INKc, "n": 2},
        {"a": "score", "b": "mongo", "t0": T("ar4", "formula", 0.6), "c": GR, "n": 3, "lift": 3.0},
        {"a": "graph", "b": "gG", "t0": T("a5", "Gemini", 0.1), "c": BL, "n": 3, "lift": 2.0},
        {"a": "graph", "b": "cache", "t0": T("a5", "cached", 0.1), "c": INKc, "n": 2, "lift": 2.4},
    ]
    cams = [
        {"t": 0, "frame": ["sc1", "sc6", "l1"], "dir": [-0.15, 0.62, 0.77], "pad": 1.14},
        {"t": T("ar1", "every request", -0.6), "d": 1.3, "frame": ["l1", "l2", "sc1", "sc6", "next", "qd"], "dir": [-0.15, 0.7, 0.7], "pad": 1.05},
        {"t": t_kafka - 0.5, "d": 1.4, "frame": ["l2", "l3", "kafka", "api", "qd", "score", "graph"], "dir": [-0.15, 0.72, 0.68], "pad": 1.05},
        {"t": t_models - 0.5, "d": 1.4, "frame": ["l3", "l4", "kafka", "score", "gG", "cache"], "dir": [-0.15, 0.74, 0.66], "pad": 1.06},
        {"t": d - 4.5, "d": 1.8, "frame": ["l1", "l2", "l3", "l4", "sc1", "sc6", "cache", "kafka"], "dir": [-0.2, 0.8, 0.57], "pad": 1.0},
    ]
    spec = {"id": "hirex", "fov": 30, "center": [0, 0, 4], "drift": 0.003, "groundY": -0.52, "objects": objs, "pipes": pipes, "cams": cams,
            "waves": [{"t": T("ar3", "Kafka"), "p": [-12.4, 0, 8], "c": BL, "s": 4}, {"t": T("ar4", "verifies"), "p": [10.2, 0, 7.0], "c": GR, "s": 4}]}
    w1, w3 = QB[1]["wall_seconds"], QB[3]["wall_seconds"]
    LOGL = [l.replace("6b2df09c9fa576fe0ff6b10c", "6b2df0…") for l in (LOG[0], LOG[1], LOG[2], LOG[3])]
    steps = [("①", "Apps", "Next.js · tenant checks"), ("②", "Service & data", "FastAPI · MongoDB · Qdrant"),
             ("③", "Kafka & workers", "events in, parallel workers"), ("④", "Analysis", "agents → verifier → formula"),
             ("⑤", "Scale", "measured"), ("⑥", "Models", "failover · cached")]
    step_t = [T("ar1", "every request", -0.3), t_api, t_kafka, t_graph, t_scale, t_models]
    capbar = "".join(f'<div class="st" id="s5-st{i}"><b>{n}</b> {esc(a_)} <span>· {esc(b_)}</span></div>' for i, (n, a_, b_) in enumerate(steps))
    css = f"""
#s5-bg {{ position: absolute; inset: 0; background: radial-gradient(1500px 900px at 50% 42%, #ffffff, #EEF0F4 70%, #E5E7EB); }}
.c3 {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
.l3wrap {{ position: absolute; inset: 0; }}
.l3 {{ position: absolute; left: 0; top: 0; display: flex; align-items: center; gap: 12px; padding: 10px 18px 10px 14px; background: #fff;
       border: 1.5px solid #D4D4D4; border-radius: 10px; box-shadow: 0 8px 22px rgba(0,0,0,0.12); white-space: nowrap; opacity: 0; transform-origin: 50% 100%; }}
.l3 i {{ width: 14px; height: 14px; border-radius: 50%; flex: none; }}
.l3 .n {{ font-family: 'Inter', sans-serif; font-weight: 800; font-size: 28px; color: {INKc}; letter-spacing: -0.01em; }}
.l3 .s {{ font-family: 'JetBrains Mono', monospace; font-size: 23px; color: #52525B; margin-top: 3px; }}
.l3.plain {{ background: {INKc}; border-color: {INKc}; }} .l3.plain .n {{ color: #fff; font-size: 26px; }} .l3.plain .s {{ color: #D4D4D8; }}
#s5-ttl {{ position: absolute; left: 110px; top: 56px; }}
#s5-ttl .k {{ font-family: 'JetBrains Mono', monospace; font-size: 26px; letter-spacing: .08em; color: {BL}; text-transform: uppercase; }}
#s5-ttl .t {{ font-weight: 800; font-size: 58px; letter-spacing: -0.03em; margin-top: 6px; }}
#s5-bar {{ position: absolute; left: 110px; top: 50px; height: 64px; }}
.st {{ position: absolute; left: 0; top: 0; white-space: nowrap; padding: 14px 22px; border-radius: 12px; background: #fff; border: 1.5px solid #D4D4D4;
       box-shadow: 0 8px 22px rgba(0,0,0,0.1); font-size: 30px; font-weight: 700; opacity: 0; }}
.st b {{ color: {BL}; margin-right: 6px; }} .st span {{ color: #52525B; font-weight: 600; }}
#s5-ev {{ position: absolute; right: 70px; bottom: 54px; width: 760px; padding: 16px 20px; border-radius: 12px; background: #0F172A; color: #E2E8F0;
          font-family: 'JetBrains Mono', monospace; font-size: 24px; line-height: 1.55; opacity: 0; }}
#s5-ev .h {{ color: #4ADE80; font-weight: 700; margin-bottom: 6px; }} #s5-ev .lg {{ opacity: 0; white-space: nowrap; }}
#s5-sc {{ position: absolute; right: 70px; bottom: 330px; width: 760px; padding: 18px 22px; border-radius: 12px; background: #fff; border: 1.5px solid #D4D4D4;
          box-shadow: 0 8px 22px rgba(0,0,0,0.12); opacity: 0; }}
#s5-sc .t {{ font-size: 26px; font-weight: 700; margin-bottom: 10px; }}
.br5 {{ display: flex; align-items: center; gap: 14px; height: 46px; font-size: 26px; }} .bl5 {{ width: 140px; font-weight: 700; }}
.bb5 {{ height: 28px; border-radius: 6px; background: #94A3B8; transform-origin: 0 50%; }} .bb5.g {{ background: {GR}; }}
#s5-note {{ position: absolute; left: 50%; bottom: 56px; transform: translateX(-50%); padding: 12px 22px; border-radius: 10px; background: {INKc}; color: #fff;
            font-family: 'JetBrains Mono', monospace; font-size: 24px; white-space: nowrap; opacity: 0; }}
#s5-flood {{ position: absolute; inset: 0; background: #ffffff; }}
"""
    body = f"""
    <div id="s5-bg"></div>
    <div id="s5-host" class="c3" data-layout-allow-overlap data-layout-ignore data-hold><canvas class="c3" width="1920" height="1080"></canvas><div class="l3wrap"></div></div>
    <div id="s5-ttl"><div class="k">Under the hood</div><div class="t">The system around the model</div></div>
    <div id="s5-bar">{capbar}</div>
    <div id="s5-sc"><div class="t">12 real analyses · model cache off</div>
      <div class="br5"><span class="bl5">1 worker</span><div class="bb5" style="width:{w1 * 2.4:.0f}px"></div><b>{w1:.0f} s</b></div>
      <div class="br5"><span class="bl5">3 workers</span><div class="bb5 g" style="width:{w3 * 2.4:.0f}px"></div><b>{w3:.0f} s</b></div></div>
    <div id="s5-ev"><div class="h">● live worker log</div>{"".join(f'<div class="lg">{esc(x)}</div>' for x in LOGL)}</div>
    <div id="s5-note">EVERY BLOCK IS IN THIS REPO · LINES = REAL CALL PATHS</div>
    <div id="s5-flood"></div>
    """
    steps_js = "".join(f"tl.fromTo('#s5-st{i}', {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: 'expo.out' }}, {t0:.3f});"
                       + (f"tl.to('#s5-st{i}', {{ opacity: 0, duration: 0.25 }}, {step_t[i + 1] - 0.15:.3f});" if i + 1 < len(step_t) else "")
                       for i, t0 in enumerate(step_t))
    js = f"""
      const SPEC = {json.dumps(spec)};
      const R = Arch3D.create(document.getElementById('s5-host'), SPEC);
      const P = {{ t: 0 }}; R(0);
      tl.to(P, {{ t: {d:.3f}, duration: {d:.3f}, ease: 'none', onUpdate: () => R(P.t) }}, 0);
      tl.fromTo('#s5-flood', {{ opacity: 1 }}, {{ opacity: 0, duration: 0.6, ease: 'power2.inOut' }}, 0);
      tl.fromTo('#s5-ttl', {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: 'expo.out' }}, 0.3);
      tl.to('#s5-ttl', {{ opacity: 0, duration: 0.3 }}, {T("ar1", "every request", -0.6):.3f});
      {steps_js}
      tl.fromTo('#s5-sc', {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: 'expo.out' }}, {t_scale:.3f});
      tl.fromTo('#s5-sc .bb5', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, stagger: 0.5, ease: 'expo.out' }}, {T("a4", "One"):.3f});
      tl.fromTo('#s5-ev', {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: 'expo.out' }}, {t_scale + 0.6:.3f});
      tl.to('#s5-ev .lg', {{ opacity: 1, duration: 0.2, stagger: 0.7 }}, {t_scale + 1.0:.3f});
      tl.to('#s5-sc, #s5-ev', {{ opacity: 0, duration: 0.3 }}, {t_models + 1.6:.3f});
      tl.fromTo('#s5-note', {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: 'expo.out' }}, {d - 4.3:.3f});
      tl.to('#s5-flood', {{ opacity: 1, duration: 0.35, ease: 'power3.in' }}, {d - 0.38:.3f});
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s6 close
def s6():
    k = "s6"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    body = f"""
    <div style="position:absolute;inset:0;background:{BLACK}"></div>
    <div id="s6-api" class="sub6">runs as a service · REST API</div>
    <div id="s6-h">Plug it into your stack.</div>
    <div id="s6-ep">
      <div class="ep"><b>POST</b> /v1/resumes</div>
      <div class="ep"><b>POST</b> /v1/applications/{{id}}/analyze <span>202 · queued on Kafka</span></div>
      <div class="ep"><b>GET&nbsp;</b> /v1/jobs/{{id}}/candidates</div>
      <div class="ep"><b>POST</b> /v1/candidates/{{id}}/check</div>
    </div>
    <div id="s6-aud"><span class="au" id="s6-u1">ATS platforms</span><span class="au" id="s6-u2">staffing agencies</span><span class="au" id="s6-u3">in-house hiring teams</span></div>
    <div id="s6-l1" class="l6"><span class="w">For</span> <span class="w">engineers,</span> <span class="w">a</span> <span class="w">résumé</span> <span class="w">check</span> <span class="w">you</span> <span class="w">can</span> <span class="w">trust.</span></div>
    <div id="s6-l2" class="l6"><span class="w">For</span> <span class="w">recruiters,</span> <span class="w">a</span> <span class="w">shortlist</span> <span class="w">built</span> <span class="w">on</span> <span class="w g">evidence.</span></div>
    <div id="s6-mark" data-hold>Hire<span>X</span></div>
    """
    css = f"""
    #s6-aud {{ position: absolute; left: 160px; top: 860px; display: flex; gap: 22px; }}
    .au {{ padding: 14px 26px; border-radius: 12px; border: 2px solid #3F3F46; color: #fff; font-size: 34px; font-weight: 700; opacity: 0; }}
    .sub6 {{ position: absolute; left: 160px; top: 230px; color: #A3A3A3; font-size: 34px; font-weight: 600; opacity: 0; }}
    .l6 {{ position: absolute; left: 160px; color: #fff; font-weight: 700; letter-spacing: -0.03em; line-height: 1.05; font-size: 72px; }}
    #s6-l1 {{ top: 360px; }} #s6-l2 {{ top: 470px; }} .g {{ color: #4ADE80; }}
    #s6-h {{ position: absolute; left: 160px; top: 320px; color: #fff; font-size: 72px; font-weight: 700; letter-spacing: -0.03em; opacity: 0; }}
    #s6-ep {{ position: absolute; left: 160px; top: 450px; }}
    .ep {{ font-family: 'JetBrains Mono', monospace; font-size: 34px; color: #E4E4E7; height: 62px; opacity: 0; white-space: nowrap; }}
    .ep b {{ color: #4ADE80; margin-right: 14px; }} .ep span {{ color: #71717A; margin-left: 18px; font-size: 28px; }}
    #s6-mark {{ position: absolute; left: 160px; top: 720px; color: #fff; font-size: 84px; font-weight: 800; letter-spacing: -0.04em; opacity: 0; }}
    #s6-mark span {{ color: #4ADE80; }}
    """
    js = f"""
      inBlur(tl, '#s6-api', {r(at('z1')) + 0.2:.3f}, 0.3);
      inUp(tl, '#s6-h', {r(at('z1')) + 0.3:.3f});
      tl.fromTo('#s6-ep .ep', {{ opacity: 0, x: -14 }}, {{ opacity: 1, x: 0, duration: 0.35, stagger: 0.32, ease: 'expo.out' }}, {r(at('z1', 'REST')):.3f});
      tl.to('#s6-h, #s6-ep', {{ opacity: 0, duration: 0.3, ease: 'power3.in' }}, {r(at('z2')) - 0.35:.3f});
      inUp(tl, '#s6-u1', {r(at('z1', 'ATS')):.3f}); inUp(tl, '#s6-u2', {r(at('z1', 'staffing')):.3f}); inUp(tl, '#s6-u3', {r(at('z1', 'in-house')):.3f});
      words(tl, '#s6-l1 .w', {r(at('z2')):.3f}, 0.08);
      words(tl, '#s6-l2 .w', {r(at('z2', 'For recruiters')):.3f}, 0.08);
      tl.fromTo('#s6-mark', {{ opacity: 0, filter: 'blur(10px)' }}, {{ opacity: 1, filter: 'blur(0px)', duration: 0.4, ease: 'power2.out' }}, {r(at('z2', 'HireX')):.3f});
    """
    return scene_file(k, d, body, js, css)
