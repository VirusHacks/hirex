"""s4 the machine: one diagram that grows left→right as the camera travels; Dev's E8 is the carrier. Real data only."""
import json
import os

from common import *

DEVA = json.load(open(os.path.join(DATA, "dev_analysis.json")))
REQS = {r["id"]: r for r in DEVA["requirements"]}
CH = DEVA["chunks"]
SHORT = {"R1": "3+ years backend in Go or Java", "R2": "No duplicate payments on retry", "R3": "PostgreSQL transactions & schema",
         "R4": "Event-driven systems (Kafka)", "R5": "Production observability", "R6": "PCI DSS exposure", "R7": "Kubernetes",
         "R8": "REST APIs"}
STATUS_CLASS = {"demonstrated": "p-dem", "related": "p-rel", "listed_only": "p-lst", "not_found": "p-nf"}
STATUS_TEXT = {"demonstrated": "demonstrated", "related": "related", "listed_only": "listed only", "not_found": "not found"}
ROW_H = 58
E_TOP = 205


def _ey(i):  # centre y of excerpt row i
    return E_TOP + i * ROW_H + ROW_H / 2


def _ry(i):
    return 250 + i * 92 + 32


def s4():
    k = "s4"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    assert DEVA["score"] == 77.0 and all(REQS[x]["status"] == "listed_only" and REQS[x]["evidence"] == ["E8"] for x in ("R5", "R6", "R7"))
    # --- A: excerpts
    erows = []
    for i, c in enumerate(CH):
        t = c["text"].lstrip("• ").strip()
        t = (t[:36] + "…") if len(t) > 37 else t
        cls = "er hdr" if c["section"] == "header" else ("er carrier" if c["id"] == "E8" else "er")
        if c["section"] == "header":
            t = "contact details"
        erows.append(f'<div class="{cls}" id="s4-{c["id"]}" style="top:{E_TOP + i*ROW_H}px"><span class="chip">{c["id"]}</span>'
                     f'<span class="et">{esc(t)}</span></div>')
    # --- B: requirements + retrieval links (real evidence ids)
    rrows, links = [], []
    eidx = {c["id"]: i for i, c in enumerate(CH)}
    for i, rid in enumerate(SHORT):
        rrows.append(f'<div class="rr" id="s4-{rid}" style="top:{250 + i*92}px"><span class="rid mono">{rid}</span><span class="rl">{esc(SHORT[rid])}</span></div>')
        for e in REQS[rid]["evidence"]:
            y1, y2 = _ey(eidx[e]), _ry(i)
            links.append(f'<path class="lk{" lk8" if e == "E8" else ""}" d="M 905 {y1:.0f} C 960 {y1:.0f}, 1000 {y2:.0f}, 1060 {y2:.0f}"/>')
    # --- C: LangGraph specialists
    specs = [("skills", "model"), ("experience", "model"), ("education", "model"), ("achievements", "code"), ("links", "code")]
    scards, fan = [], []
    for i, (n, kind) in enumerate(specs):
        y = 180 + i * 116
        scards.append(f'<div class="sp" id="s4-sp{i}" style="top:{y}px"><span class="{"dotm" if kind == "model" else "sq"}"></span>'
                      f'<span class="sn">{n}</span><span class="sk">{kind}</span></div>')
        fan.append(f'<path class="fn" d="M 2010 520 C 2060 520, 2060 {y+44}, 2110 {y+44}"/>')
        fan.append(f'<path class="fn" d="M 2560 {y+44} C 2610 {y+44}, 2610 520, 2660 520"/>')
    q = REQS["R5"]["quote"]
    body = f"""
    <div id="s4-world">
      <div class="h" id="s4-h1" style="left:80px">Résumé → numbered excerpts</div>
      {''.join(erows)}
      <div id="s4-quar" class="card"><div class="qk">Quarantine</div><div class="qv">lines that instruct the AI</div><div class="qn">Dev: 0 lines</div></div>
      <svg class="sv" width="5300" height="1080">{''.join(links)}{''.join(fan)}</svg>
      <div class="h" id="s4-h2" style="left:1060px">Job → requirements</div>
      {''.join(rrows)}
      <div class="h" id="s4-h3" style="left:2110px">LangGraph · 5 specialists in parallel</div>
      <div class="node" style="left:1990px;top:502px"></div><div class="node" style="left:2650px;top:502px"></div>
      {''.join(scards)}
      <div id="s4-vc" class="card"><div class="vk"><span class="mono rid">R5</span> Production observability</div>
        <div class="vr"><span class="pill p-dem">demonstrated</span><span class="chip">E8</span></div>
        <div class="vq mono">“{esc(q)}”</div></div>
      <div class="h" id="s4-h4" style="left:2900px">Verifier · plain code</div>
      <div id="s4-gate" class="card">
        <div class="ck" id="s4-c1"><span class="tick">✓</span>Does excerpt E8 exist?</div>
        <div class="ck" id="s4-c2"><span class="tick">✓</span>Is the quote really in E8?</div>
        <div class="ck" id="s4-c3"><span class="tick x">✗</span>A sentence about work, or a list of words?</div>
      </div>
      <div id="s4-note">E8 is a list of words, not a description of work</div><div id="s4-flip">{''.join(f'<div class="fr" id="s4-f{x}"><span class="mono rid">{x}</span><span class="rl">{esc(SHORT[x])}</span><span class="pill p-dem a">demonstrated</span><span class="pill p-lst b">listed only</span></div>' for x in ("R5", "R6", "R7"))}</div>
      <div class="h" id="s4-h5" style="left:4060px">Score · a fixed formula</div>
      <div id="s4-formula" class="card">
        <div class="fl"><span class="pill p-dem">demonstrated</span><span class="fx mono">× 1.0</span></div>
        <div class="fl"><span class="pill p-rel">related</span><span class="fx mono">× 0.6</span></div>
        <div class="fl"><span class="pill p-lst">listed only</span><span class="fx mono">× 0.25</span></div>
        <div class="fl"><span class="pill p-nf">not found</span><span class="fx mono">× 0</span></div>
        <div class="fw">weighted by section · experience, skills, achievements</div>
      </div>
      <div id="s4-ring"><svg width="340" height="340"><circle cx="170" cy="170" r="150" stroke="{HAIR}" stroke-width="18" fill="none"/>
        <circle id="s4-arc" cx="170" cy="170" r="150" stroke="{DEM}" stroke-width="18" fill="none" stroke-linecap="round"
          stroke-dasharray="942.5" stroke-dashoffset="942.5" transform="rotate(-90 170 170)"/></svg>
        <div class="rn"><span id="s4-num">0</span></div><div class="rc">Dev · verified score</div></div>
    </div>
    """
    css = f"""
    #s4-world {{ position: absolute; left: 0; top: 0; width: 5300px; height: 1080px; }}
    .h {{ position: absolute; top: 100px; font-size: 40px; font-weight: 700; letter-spacing: -0.02em; opacity: 0; white-space: nowrap; }}
    .er {{ position: absolute; left: 80px; width: 825px; height: {ROW_H - 8}px; display: flex; align-items: center; gap: 14px; opacity: 0; }}
    .er .et {{ font-size: 28px; font-weight: 500; white-space: nowrap; flex: 1; overflow: hidden; }}
    .er .es {{ font-size: 22px; color: {INK2}; }}
    .er.carrier {{ background: {LST_BG}; border-radius: 8px; }}
    .er.carrier .chip {{ background: {LST}; color: #fff; border-color: {LST}; }}
    #s4-quar {{ left: 1060px; top: 300px; width: 640px; padding: 26px 30px; opacity: 0; }} .qk {{ font-size: 40px; font-weight: 700; }} .qv {{ font-size: 30px; color: {INK2}; margin-top: 6px; }} .qn {{ font-size: 34px; font-weight: 700; margin-top: 14px; }}
    .sv {{ position: absolute; left: 0; top: 0; pointer-events: none; }}
    .lk {{ fill: none; stroke: #9CA3AF; stroke-width: 2.5; }} .lk8 {{ stroke: {LST}; stroke-width: 3.5; }}
    .fn {{ fill: none; stroke: #9CA3AF; stroke-width: 2.5; }}
    .rr {{ position: absolute; left: 1060px; width: 740px; height: 64px; display: flex; align-items: center; gap: 16px; padding: 0 18px;
           background: #fff; border: 1.5px solid {HAIR}; border-radius: 10px; opacity: 0; }}
    .rid {{ font-size: 28px; color: {INK2}; }} .rl {{ font-size: 28px; font-weight: 600; white-space: nowrap; }}
    .node {{ position: absolute; width: 36px; height: 36px; border-radius: 50%; background: {INK}; opacity: 0; }}
    .sp {{ position: absolute; left: 2110px; width: 450px; height: 88px; display: flex; align-items: center; gap: 16px; padding: 0 22px;
           background: #fff; border: 1.5px solid {HAIR}; border-radius: 10px; box-shadow: 0 8px 24px rgba(0,0,0,0.06); opacity: 0; }}
    .sp .sn {{ font-size: 32px; font-weight: 700; flex: 1; }} .sp .sk {{ font-size: 28px; color: {INK2}; font-weight: 600; }}
    .dotm {{ width: 20px; height: 20px; border-radius: 50%; background: {INK}; }} .sq {{ width: 20px; height: 20px; border: 3px solid {INK}; }}
    #s4-vc {{ left: 2080px; top: 800px; width: 820px; padding: 18px 22px; opacity: 0; }}
    .vk {{ font-size: 30px; font-weight: 700; }} .vr {{ display: flex; gap: 12px; margin-top: 10px; }}
    .vq {{ font-size: 28px; margin-top: 12px; color: {INK}; line-height: 1.35; }}
    #s4-gate {{ left: 2920px; top: 200px; width: 960px; padding: 14px 30px; opacity: 0; }}
    .ck {{ height: 92px; display: flex; align-items: center; gap: 22px; font-size: 34px; font-weight: 600; border-bottom: 1.5px solid {HAIR}; opacity: 0.18; }}
    .ck:last-child {{ border-bottom: 0; }}
    .tick {{ width: 50px; height: 50px; border-radius: 50%; background: {DEM_BG}; color: {DEM}; display: flex; align-items: center; justify-content: center; font-size: 30px; font-weight: 800; }}
    .tick.x {{ background: {LST_BG}; color: {LST}; }}
    #s4-flip {{ position: absolute; left: 2920px; top: 560px; width: 960px; }} #s4-note {{ position: absolute; left: 2920px; top: 900px; font-size: 32px; font-weight: 600; color: {LST}; opacity: 0; }}
    .fr {{ position: relative; height: 92px; display: flex; align-items: center; gap: 16px; padding: 0 20px; margin-bottom: 14px; background: #fff;
           border: 1.5px solid {HAIR}; border-radius: 10px; opacity: 0; }}
    .fr .rl {{ flex: 1; }} .fr .pill {{ position: absolute; right: 20px; }} .fr .b {{ opacity: 0; }}
    #s4-formula {{ left: 4060px; top: 210px; width: 640px; padding: 24px 30px; opacity: 0; }}
    .fl {{ height: 76px; display: flex; align-items: center; justify-content: space-between; }} .fx {{ font-size: 32px; font-weight: 700; }}
    .fw {{ font-size: 28px; color: {INK2}; margin-top: 10px; }}
    #s4-ring {{ position: absolute; left: 4220px; top: 640px; width: 340px; height: 400px; opacity: 0; }}
    #s4-ring .rn {{ position: absolute; left: 0; top: 0; width: 340px; height: 340px; display: flex; align-items: center; justify-content: center;
                   font-size: 120px; font-weight: 800; letter-spacing: -0.04em; color: {DEM}; }}
    #s4-ring .rc {{ position: absolute; left: -100px; width: 540px; top: 352px; text-align: center; font-size: 28px; font-weight: 600; color: {INK2}; }}
    """
    hdr = ",".join(f"#s4-{c['id']}" for c in CH if c["section"] == "header")
    sp_model = ",".join(f"#s4-sp{i}" for i in range(3)); sp_code = ",".join(f"#s4-sp{i}" for i in range(3, 5))
    js = f"""
      const W = '#s4-world';
      tl.set(W, {{ x: 0 }}, 0);
      inBlur(tl, '#s4-h1', 0.1);
      tl.to('#s4-world .er', {{ opacity: 1, duration: 0.3, stagger: 0.04, ease: 'power2.out' }}, {r(at('s4a', 'split')):.3f});
      tl.to('{hdr}', {{ opacity: 0.32, duration: 0.3 }}, {r(at('s4a', 'Contact')):.3f});
      inUp(tl, '#s4-quar', {r(at('s4a', 'quarantined'))-0.4:.3f});
      out(tl, '#s4-quar', {r(at('s4b'))-0.2:.3f}, 0.25);
      // B
      inBlur(tl, '#s4-h2', {r(at('s4b', 'job')):.3f});
      tl.to('#s4-world .rr', {{ opacity: 1, duration: 0.3, stagger: 0.05, ease: 'power2.out' }}, {r(at('s4b', 'requirements')):.3f});
      tl.fromTo('.lk', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35, stagger: 0.06 }}, {r(at('s4b', 'retrieval')):.3f});
      // C
      tl.to(W, {{ x: -1000, duration: 1.1, ease: 'power2.inOut' }}, {r(at('s4c'))-0.2:.3f});
      inBlur(tl, '#s4-h3', {r(at('s4c', 'LangGraph')):.3f});
      tl.to('.node', {{ opacity: 1, duration: 0.2 }}, {r(at('s4c', 'five')):.3f});
      tl.fromTo('.fn', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, {r(at('s4c', 'five')):.3f});
      tl.to('#s4-world .sp', {{ opacity: 1, duration: 0.3, stagger: 0.03, ease: 'power2.out' }}, {r(at('s4c', 'parallel')):.3f});
      tl.to('{sp_model}', {{ borderColor: '{INK}', duration: 0.2 }}, {r(at('s4c', 'Three')):.3f});
      tl.to('{sp_model}', {{ borderColor: '{HAIR}', duration: 0.2 }}, {r(at('s4c', 'Two')):.3f});
      tl.to('{sp_code}', {{ borderColor: '{INK}', duration: 0.2 }}, {r(at('s4c', 'Two')):.3f});
      inUp(tl, '#s4-vc', {r(at('s4d', 'cite')):.3f});
      tl.fromTo('#s4-vc .vq', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {r(at('s4d', 'quote')):.3f});
      // D
      tl.to(W, {{ x: -2350, duration: 1.1, ease: 'power2.inOut' }}, {r(at('s4e'))-0.25:.3f});
      inBlur(tl, '#s4-h4', {r(at('s4e', 'verifier')):.3f});
      inUp(tl, '#s4-gate', {r(at('s4e', 'checks')):.3f});
      tl.to('#s4-c1', {{ opacity: 1, duration: 0.25 }}, {r(at('s4e', 'exist')):.3f});
      tl.to('#s4-c2', {{ opacity: 1, duration: 0.25 }}, {r(at('s4e', 'quote really')):.3f});
      tl.to('#s4-c3', {{ opacity: 1, duration: 0.25 }}, {r(at('s4e', 'sentence about')):.3f});
      tl.to('#s4-flip .fr', {{ opacity: 1, duration: 0.3, stagger: 0.08 }}, {r(at('s4f')):.3f});
      tl.to('#s4-flip .a', {{ opacity: 0, duration: 0.2, stagger: 0.12 }}, {r(at('s4f', 'drop')):.3f});
      tl.to('#s4-flip .b', {{ opacity: 1, duration: 0.25, stagger: 0.12, ease: 'power2.out' }}, {r(at('s4f', 'drop'))+0.1:.3f});
      inFade(tl, '#s4-note', {r(end('s4f'))-0.2:.3f});
      // E
      tl.to(W, {{ x: -3380, duration: 1.1, ease: 'power2.inOut' }}, {r(at('s4g'))-0.2:.3f});
      inBlur(tl, '#s4-h5', {r(at('s4g', 'score')):.3f});
      inUp(tl, '#s4-formula', {r(at('s4g', 'fixed formula')):.3f});
      tl.to('#s4-ring', {{ opacity: 1, duration: 0.3 }}, {r(at('s4g', 'verified')):.3f});
      const n = {{ v: 0 }};
      tl.to(n, {{ v: 77, duration: 1.2, ease: 'power3.out', onUpdate: () => {{ document.getElementById('s4-num').textContent = Math.round(n.v); }} }}, {r(at('s4g', 'verified')):.3f});
      tl.to('#s4-arc', {{ attr: {{ 'stroke-dashoffset': 942.5 * (1 - 0.77) }}, duration: 1.2, ease: 'power3.out' }}, {r(at('s4g', 'verified')):.3f});
      tl.to(W, {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.32:.3f});
    """
    return scene_file(k, d, body, js, css)
