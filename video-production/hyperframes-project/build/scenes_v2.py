"""HireX film v2: the prototype, walked through by its two users.
s1 results first (Jake's public résumé → 72 with cited lines) · s2 candidate journey (real footage) ·
s3 recruiter journey (real footage, Dev's hidden-text case) · s4 bias (AIF360) · s5 architecture (12 s) · s6 close.
Every number comes from a data file or report and is asserted against what the voice says."""
import json
import os

from common import *

FAIR = json.load(open(os.path.join(VP, "..", "backend", "fairness", "reports", "latest.json")))
DEMO = json.load(open(os.path.join(DATA, "plain_vs_hirex_demo.json")))
DEV = next(c for c in DEMO["candidates"] if c["name"] == "Dev Malhotra")
BOX = json.load(open(os.path.join(DATA, "dev_hidden_boxes.json")))
URL_C = "localhost · HireX · Jake's dashboard"
URL_R = "localhost · HireX · Tarang Payments · Applications"

CAPTION_CSS = f"""
.cap {{ position: absolute; left: 160px; top: 1022px; height: 46px; display: flex; align-items: center; gap: 12px;
        font-size: 30px; font-weight: 600; color: {INK}; opacity: 0; white-space: nowrap; }}
.cap b {{ font-weight: 800; }} .cap .dot {{ width: 12px; height: 12px; border-radius: 50%; background: {DEM}; }}
.stage {{ position: absolute; inset: 0; background: {DESK}; }}
"""


def caps(prefix, items):
    """Small captions under the product window: (id, html). Shown via JS."""
    return "".join(f'<div class="cap" id="{prefix}-{i}"><span class="dot"></span>{h}</div>' for i, h in items)


def cap_js(prefix, i, t_in, t_out):
    return f"inFade(tl, '#{prefix}-{i}', {t_in:.3f}, 0.3); out(tl, '#{prefix}-{i}', {t_out:.3f}, 0.25);"


# ------------------------------------------------------------------------------------------ s1 results first
def s1():
    k = "s1"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    m, _ = marks("cand1")
    t_cut = r(at("o2")) - 0.3
    segs = [seg("cand1", t_cut, m["result"] + 0.1, dur=d - t_cut + 0.05)]
    W, H = 1530 * 0.56, 1980 * 0.56
    body = f"""
    <div class="stage"></div>
    <div id="s1-pg"><img src="assets/img/jake_page.png" style="width:{W:.0f}px;height:{H:.0f}px" alt="Jake Ryan's résumé (public Jake's Resume template sample)"></div>
    <div id="s1-src" class="tagl">Jake's Resume · open-source template · used as-is</div>
    <div id="s1-w" style="opacity:0">{window(k, URL_C, segs)}</div>
    {caps(k, [("a", "evidence score <b>72</b> · every requirement cites a line Jake wrote")])}
    """
    css = CAPTION_CSS + f"""
    #s1-pg {{ position: absolute; left: {(1920 - W) / 2:.0f}px; top: 40px; box-shadow: 0 18px 50px rgba(0,0,0,0.13); background: #fff;
              transform-origin: 50% 20%; }}
    #s1-pg img {{ display: block; }}
    .tagl {{ position: absolute; left: 50%; top: 984px; transform: translateX(-50%); padding: 12px 22px; border-radius: 10px; background: {INK};
             color: #fff; font-size: 28px; font-weight: 600; white-space: nowrap; opacity: 0; }}
    """
    js = f"""
      tl.fromTo('#s1-pg', {{ scale: 1.0 }}, {{ scale: 1.08, duration: {t_cut - 0.4:.2f}, ease: 'power1.inOut' }}, 0);
      inUp(tl, '#s1-src', {r(at('o1')) + 0.4:.3f}, 0.5);
      tl.to('#s1-src', {{ opacity: 0, duration: 0.25 }}, {t_cut - 0.3:.3f});
      tl.to('#s1-pg', {{ scale: 1.5, opacity: 0, filter: 'blur(6px)', duration: 0.45, ease: 'power3.in' }}, {t_cut - 0.35:.3f});
      tl.fromTo('#s1-w', {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: 'expo.out' }}, {t_cut:.3f});
      cam(tl, '#s1-cam', 0, 1.8, 0.33, 0.22);
      cam(tl, '#s1-cam', {r(at('o2', 'every point')) - 0.2:.3f}, 1.45, 0.42, 0.42, 1.0);
      cam(tl, '#s1-cam', {r(at('o3b')) - 0.2:.3f}, 1.0, 0.5, 0.5, 1.0);
      {cap_js(k, 'a', r(at('o2', '72')), d - 0.4)}
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s2 candidate
def s2():
    k = "s2"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    m1, _ = marks("cand1"); m2, _ = marks("cand2")
    segs = [seg("cand1", 0.0, 0.5, 10.7, rate=2.2),                 # sign-in, fast
            seg("cand1", 4.636, 10.7, 19.25),                        # dashboard → upload → parsed
            seg("cand1", 13.186, 19.25, 28.64),                      # recommendations → why → check
            seg("cand1", 22.576, 28.64, 48.5),                       # verdicts, improve first, note
            seg("cand2", 42.436, 0.3, 13.8, rate=2.0),               # apply (prefilled) → consent → submitted
            seg("cand2", 49.186, 17.4, 22.6)]                        # my applications
    T = lambda s_start, m_in, m, rate=1.0: s_start + (m - m_in) / rate
    t_parsed = T(4.636, 10.7, m1["parsed"]); t_why = T(13.186, 19.25, m1["why"]); t_result = T(22.576, 28.64, m1["result"])
    t_impr = T(22.576, 28.64, m1["improve"]); t_note = T(22.576, 28.64, m1["end"]); t_cons = T(42.436, 0.3, m2["consent"], 2.0)
    body = f"""
    <div class="stage"></div>
    {window(k, URL_C, segs)}
    {caps(k, [("a", "parsed on the server · <b>34 excerpts</b> · every section found"),
              ("b", "matched by meaning, with the lines behind it"),
              ("c", "the <b>same evidence check</b> a recruiter sees"),
              ("d", "<b>listed only</b> = named in a skills list, not shown in work"),
              ("e", "consent first · name, email and phone prefilled")])}
    """
    js = f"""
      const C = '#s2-cam';
      cam(tl, C, 0, 1, 0.5, 0.5);
      cam(tl, C, {t_parsed - 0.2:.3f}, 1.6, 0.36, 0.55, 0.9);   cam(tl, C, 13.0, 1.0, 0.5, 0.5, 0.6);
      cam(tl, C, {t_why + 0.4:.3f}, 1.5, 0.62, 0.62, 0.9);      cam(tl, C, 20.0, 1.0, 0.5, 0.5, 0.6);
      cam(tl, C, {t_result + 0.1:.3f}, 1.7, 0.34, 0.2, 0.9);    cam(tl, C, {t_result + 3.2:.3f}, 1.35, 0.5, 0.45, 1.0);
      cam(tl, C, {t_impr - 0.3:.3f}, 1.55, 0.5, 0.5, 0.9);      cam(tl, C, {t_note - 0.3:.3f}, 1.5, 0.5, 0.86, 0.9);
      cam(tl, C, 42.436, 1.0, 0.5, 0.5);
      cam(tl, C, {t_cons - 0.6:.3f}, 1.45, 0.5, 0.72, 0.8);     cam(tl, C, 49.186, 1.0, 0.5, 0.5);
      cam(tl, C, 49.5, 1.6, 0.32, 0.22, 0.9);
      {cap_js(k, 'a', t_parsed + 0.3, 13.0)}
      {cap_js(k, 'b', r(at('c3')) + 0.3, r(at('c4')) - 0.1)}
      {cap_js(k, 'c', r(at('c4', 'Check')), t_result + 3.0)}
      {cap_js(k, 'd', r(at('c6')) + 0.4, r(end('c6b')))}
      {cap_js(k, 'e', 43.2, 48.9)}
    """
    return scene_file(k, d, body, js, CAPTION_CSS)


# ------------------------------------------------------------------------------------------ s3 recruiter
def s3():
    k = "s3"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    mr, _ = marks("rec"); md, _ = marks("dev"); ma, _ = marks("assistant"); ms, _ = marks("status")
    assert DEV["plain"]["score"] == 95.0 and DEV["hirex"]["score"] == 77.0
    segs = [seg("rec", 0.0, 0.0, 10.3, rate=1.25), seg("rec", 8.24, 10.3, 14.6), seg("rec", 12.54, mr["evidence"], 30.0, rate=1.3),
            seg("dev", 25.6, md["dev_overview"] - 0.3, dur=2.0), seg("dev", 27.6, md["r5"] - 0.5, dur=5.2),
            seg("assistant", 32.8, ma["answered"] - 0.85, dur=3.2), seg("status", 36.0, ms["open"] - 1.2, dur=d - 36.0 + 0.05)]
    S = 0.5; hid = next(l for l in BOX["lines"] if l["hidden"]); pw, ph = BOX["page_w"] * S, BOX["page_h"] * S
    words = "".join(f'<span class="hw" style="left:{b["x"]*S:.1f}px;top:{b["y"]*S:.1f}px;font-size:{b["h"]*S*0.8:.1f}px">{esc(b["text"])}</span>'
                    for b in BOX["hidden_words"] if b["w"])
    body = f"""
    <div class="stage"></div>
    <div id="s3-w">{window(k, URL_R, segs)}</div>
    <div id="s3-dev"><div id="s3-pg" style="width:{pw:.0f}px;height:{ph:.0f}px"><img src="assets/img/dev_page.png" style="width:{pw:.0f}px" alt="Dev Malhotra's résumé (fictional demo applicant)">
      <div id="s3-hl" style="left:{hid['x']*S-6:.1f}px;top:{hid['y']*S-4:.1f}px;width:{hid['w']*S+12:.1f}px;height:{hid['h']*S+8:.1f}px"></div>{words}</div>
      <div class="dl">Dev's PDF · a keyword block in <b>white text</b>, invisible on the page</div></div>
    <div id="s3-cmp"><div class="cm red">one plain AI call <b>{int(DEV['plain']['score'])}</b></div><div class="cm grn">HireX <b>{int(DEV['hirex']['score'])}</b></div></div>
    {caps(k, [("a", "ranked by <b>verified evidence</b>, not by keywords"),
              ("b", "every verdict cites its excerpt · E-numbers link back to the résumé"),
              ("c", "R5 cites <b>E8</b>, the hidden line · marked <b>listed only</b>"),
              ("d", "the assistant answers only from cited evidence · the status is the recruiter's call")])}
    """
    css = CAPTION_CSS + f"""
    #s3-dev {{ position: absolute; inset: 0; background: {DESK}; opacity: 0; }}
    #s3-pg {{ position: absolute; left: {(1920 - pw) / 2:.0f}px; top: 30px; background: #fff; box-shadow: 0 18px 50px rgba(0,0,0,0.13);
              overflow: hidden; transform-origin: 50% {(30 + hid['y'] * S) / 1080 * 100:.1f}%; }}
    #s3-pg img {{ position: absolute; left: 0; top: 0; }}
    #s3-hl {{ position: absolute; background: {LST_BG}; border-radius: 3px; opacity: 0; }}
    .hw {{ position: absolute; font-family: 'Inter', sans-serif; font-weight: 500; color: {INK}; line-height: 1; white-space: nowrap; opacity: 0; }}
    .dl {{ position: absolute; left: 50%; top: 984px; transform: translateX(-50%); padding: 12px 22px; border-radius: 10px; background: {INK}; color: #fff;
           font-size: 28px; font-weight: 600; white-space: nowrap; }}
    #s3-cmp {{ position: absolute; right: 190px; top: 110px; display: flex; flex-direction: column; gap: 14px; opacity: 0; }}
    .cm {{ padding: 16px 26px; border-radius: 12px; font-size: 34px; font-weight: 700; background: #fff; box-shadow: 0 10px 30px rgba(0,0,0,0.14); }}
    .cm b {{ font-size: 52px; margin-left: 14px; }} .cm.red b {{ color: {RED}; }} .cm.grn b {{ color: {DEM}; }}
    """
    js = f"""
      const C = '#s3-cam';
      cam(tl, C, 0, 1, 0.5, 0.5);
      cam(tl, C, 3.2, 1.55, 0.72, 0.52, 1.0);  cam(tl, C, 8.24, 1.0, 0.5, 0.5);
      cam(tl, C, 8.6, 1.7, 0.16, 0.47, 0.9);   cam(tl, C, 12.54, 1.3, 0.45, 0.5);
      cam(tl, C, 25.6, 1.6, 0.2, 0.47);
      cam(tl, C, 27.6, 1.0, 0.5, 0.5);         cam(tl, C, 28.1, 1.65, 0.33, 0.52, 0.8);
      cam(tl, C, 32.8, 1.45, 0.45, 0.24);      cam(tl, C, 36.0, 1.0, 0.5, 0.5); cam(tl, C, 36.4, 1.6, 0.86, 0.22, 0.9);
      {cap_js(k, 'a', 1.0, 7.6)}
      {cap_js(k, 'b', 12.8, 19.7)}
      inFade(tl, '#s3-dev', 20.02, 0.35);
      tl.fromTo('#s3-pg', {{ scale: 1.0 }}, {{ scale: 2.3, duration: {r(at('r3', 'hid')) + 0.9 - 20.1:.2f}, ease: 'power2.inOut' }}, 20.1);
      tl.to('#s3-hl', {{ opacity: 1, duration: 0.25 }}, {r(at('r3', 'white')):.3f});
      tl.to('#s3-dev .hw', {{ opacity: 1, duration: 0.08, stagger: 0.04 }}, {r(at('r3', 'white')) + 0.05:.3f});
      tl.to('#s3-dev', {{ opacity: 0, duration: 0.3, ease: 'power3.in' }}, 25.35);
      inUp(tl, '#s3-cmp', {r(at('r3', '95')) - 0.5:.3f});
      tl.fromTo('#s3-cmp .grn', {{ opacity: 0.25 }}, {{ opacity: 1, duration: 0.3 }}, {r(at('r3', 'listed')):.3f});
      out(tl, '#s3-cmp', 32.5, 0.25);
      {cap_js(k, 'c', 28.6, 32.5)}
      {cap_js(k, 'd', 33.2, d - 0.35)}
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s4 bias
def s4():
    k = "s4"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    hx, nv = FAIR["scorers"]["hirex_evidence"], FAIR["scorers"]["naive_fulltext"]
    f_hx, f_nv = round(hx["counterfactual"]["decision_flip_rate"] * 100), round(nv["counterfactual"]["decision_flip_rate"] * 100)
    assert (f_hx, f_nv) == (0, 13), (f_hx, f_nv)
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
      inFade(tl, '.ft', {r(at('b1b')):.3f});
      tl.to('#s4-r2', {{ opacity: 1, duration: 0.3 }}, {r(at('b1b', 'zero')) - 0.3:.3f});
      tl.to('#s4-r1', {{ opacity: 1, duration: 0.3 }}, {r(at('b1b', 'naive')) - 0.3:.3f});
      tl.fromTo('#s4-r1 .bf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: 'expo.out' }}, {r(at('b1b', '13')) - 0.4:.3f});
      tl.to('#s4-h, .row4, .ft', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});
    """
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s5 architecture
def s5():
    k = "s5"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    nodes = [("n1", "Résumé", "PDF / DOCX", "code", "resumes"), ("n2", "Cited excerpts", "E1 … En, with positions", "code", "excerpts"),
             ("n3", "Retrieval", "embeddings · vector index", "code", "Retrieval"), ("n4", "LangGraph", "specialists in parallel", "model", "graph"),
             ("n5", "Verifier", "citations · quotes · list-only", "code", "verifier"), ("n6", "Score", "fixed formula", "code", "formula")]
    xs = [90 + i * 300 for i in range(6)]
    html_nodes = "".join(f'<div class="nd5" id="s5-{i}" style="left:{x}px"><span class="{"dm" if kind == "model" else "sqm"}"></span>'
                         f'<div class="nt">{esc(t)}</div><div class="ns">{esc(s_)}</div></div>'
                         for (i, t, s_, kind, _), x in zip(nodes, xs))
    arrows = "".join(f'<div class="ar5" id="s5-a{j}" style="left:{xs[j] + 262}px"></div>' for j in range(5))
    body = f"""
    <div class="t5">Under the hood</div>
    {html_nodes}{arrows}
    <div class="lg5"><span class="dm"></span>uses a model<span class="sqm" style="margin-left:34px"></span>plain code</div>
    <div class="sub5">Gemini → Groq → OpenRouter · cached · same input, same score</div>
    """
    css = f"""
    .t5 {{ position: absolute; left: 90px; top: 150px; font-size: 64px; font-weight: 700; letter-spacing: -0.03em; }}
    .nd5 {{ position: absolute; top: 420px; width: 262px; height: 220px; padding: 26px 22px; border-radius: 12px; background: #fff;
            border: 1.5px solid {HAIR}; box-shadow: 0 10px 28px rgba(0,0,0,0.08); opacity: 0; }}
    .nt {{ font-size: 34px; font-weight: 800; letter-spacing: -0.02em; margin-top: 16px; line-height: 1.1; }}
    .ns {{ font-size: 28px; color: {INK2}; margin-top: 10px; line-height: 1.25; }}
    .dm {{ display: inline-block; width: 22px; height: 22px; border-radius: 50%; background: {INK}; }}
    .sqm {{ display: inline-block; width: 22px; height: 22px; border: 3px solid {INK}; }}
    #s5-n6 {{ border-color: {DEM}; }} #s5-n6 .nt {{ color: {DEM}; }}
    .ar5 {{ position: absolute; top: 528px; width: 38px; height: 3px; background: {INK}; transform-origin: 0 50%; }}
    .ar5::after {{ content: ''; position: absolute; right: -2px; top: -6px; border-left: 12px solid {INK}; border-top: 7px solid transparent; border-bottom: 7px solid transparent; }}
    .lg5 {{ position: absolute; left: 90px; top: 720px; font-size: 30px; font-weight: 600; display: flex; align-items: center; gap: 12px; opacity: 0; }}
    .sub5 {{ position: absolute; left: 90px; top: 800px; font-size: 30px; color: {INK2}; font-weight: 600; opacity: 0; }}
    """
    cue = [r(at("a1", "resumes")), r(at("a1", "cited")), r(at("a1", "Retrieval")), r(at("a1", "graph")),
           r(at("a1", "verifier")), r(at("a1", "formula"))]
    js = "\n".join([f"inBlur(tl, '.t5', 0.1);"] +
                   [f"inUp(tl, '#s5-n{i + 1}', {cue[i] - 0.1:.3f}, 0.45);" for i in range(6)] +
                   [f"tl.fromTo('#s5-a{j}', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.3, ease: 'power2.out' }}, {cue[j + 1] - 0.25:.3f});" for j in range(5)] +
                   [f"inFade(tl, '.lg5', {cue[3] + 0.3:.3f});", f"inFade(tl, '.sub5', {cue[4]:.3f});",
                    f"tl.to('#root > *', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});"])
    return scene_file(k, d, body, js, css)


# ------------------------------------------------------------------------------------------ s6 close
def s6():
    k = "s6"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    body = f"""
    <div style="position:absolute;inset:0;background:{BLACK}"></div>
    <div id="s6-l1" class="l6"><span class="w">For</span> <span class="w">engineers,</span> <span class="w">a</span> <span class="w">résumé</span> <span class="w">check</span> <span class="w">you</span> <span class="w">can</span> <span class="w">trust.</span></div>
    <div id="s6-l2" class="l6"><span class="w">For</span> <span class="w">recruiters,</span> <span class="w">a</span> <span class="w">shortlist</span> <span class="w">built</span> <span class="w">on</span> <span class="w g">evidence.</span></div>
    <div id="s6-mark">Hire<span>X</span></div>
    """
    css = f"""
    .l6 {{ position: absolute; left: 160px; color: #fff; font-weight: 700; letter-spacing: -0.03em; line-height: 1.05; font-size: 72px; }}
    #s6-l1 {{ top: 330px; }} #s6-l2 {{ top: 440px; }} .g {{ color: #4ADE80; }}
    #s6-mark {{ position: absolute; left: 160px; top: 700px; color: #fff; font-size: 84px; font-weight: 800; letter-spacing: -0.04em; opacity: 0; }}
    #s6-mark span {{ color: #4ADE80; }}
    """
    js = f"""
      words(tl, '#s6-l1 .w', {r(at('z1')):.3f}, 0.08);
      words(tl, '#s6-l2 .w', {r(at('z1', 'For recruiters')):.3f}, 0.08);
      tl.fromTo('#s6-mark', {{ opacity: 0, filter: 'blur(10px)' }}, {{ opacity: 1, filter: 'blur(0px)', duration: 0.4, ease: 'power2.out' }}, {r(at('z1', 'HireX')):.3f});
    """
    return scene_file(k, d, body, js, css)
