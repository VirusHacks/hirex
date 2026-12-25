"""s5 real product footage, s6 proof (numbers loaded from the eval reports), s7 reliability & scale, s8 humans & fairness,
s9 close."""
import json
import os

from common import *

REP = os.path.join(VP, "..", "backend", "eval", "reports")
HELD = json.load(open(os.path.join(REP, "heldout_attacks_latest.json")))["families"]
RANK = json.load(open(os.path.join(REP, "ranking_check_latest.json")))["conditions"]["clean"]
CMP = json.load(open(os.path.join(REP, "comparison_latest.json")))
ABL = json.load(open(os.path.join(REP, "ablation_latest.json")))
FAIR = json.load(open(os.path.join(VP, "..", "backend", "fairness", "reports", "latest.json")))
URL = "localhost · HireX · Backend Software Engineer — Payments"


def pct(x):
    return round(x * 100)


def s5():
    k = "s5"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    dm, _ = marks("dev"); am, _ = marks("asha"); sm, _ = marks("assistant")
    ov_t = r(at("s5a", "seventy")) - 0.5                       # Dev's overview (77) is on screen as the voice says it
    t1 = 0.0; m1 = dm["dev_overview"] - ov_t
    rate2 = 1.6; m2 = dm["evidence_tab"] + 1.0
    t2 = r(at("s5a", "exact line")) - (dm["r5"] - m2) / rate2 - 0.2
    r5_t = t2 + (dm["r5"] - m2) / rate2
    t3 = r(at("s5b")) + 0.05; m3 = am["tab"] + 0.1
    r2_t = t3 + (am["r2"] - m3)
    t4 = r(at("s5c")) - 0.3; m4 = dm["trace"] - 0.4
    t5 = r(at("s5c", "assistant")) - 0.35; m5 = sm["answered"] - 0.8
    segs = [seg("dev", t1, m1, dur=t2 - t1), seg("dev", t2, m2, rate=rate2, dur=t3 - t2), seg("asha", t3, m3, dur=t4 - t3),
            seg("dev", t4, m4, dur=t5 - t4), seg("assistant", t5, m5, dur=d - t5 + 0.05)]
    body = f"""
    <div style="position:absolute;inset:0;background:{DESK}"></div>
    {window(k, URL, segs)}
    <div id="s5-tag" class="tg">Dev · 77, not 95</div>
    """
    css = f""".tg {{ position: absolute; left: 160px; top: 1018px; font-size: 30px; font-weight: 700; color: {INK}; opacity: 0; }}"""
    js = f"""
      const C = '#s5-cam';
      cam(tl, C, 0, 1, 0.5, 0.5);
      cam(tl, C, {ov_t - 0.05:.3f}, 1.75, 0.2, 0.47, 0.8);
      inFade(tl, '#s5-tag', {ov_t:.3f}, 0.3); out(tl, '#s5-tag', {t2 - 0.25:.3f}, 0.2);
      cam(tl, C, {t2:.3f}, 1, 0.5, 0.5);
      cam(tl, C, {r5_t + 0.15:.3f}, 1.65, 0.33, 0.52, 0.9);
      cam(tl, C, {t3:.3f}, 1, 0.5, 0.5);
      cam(tl, C, {r2_t + 0.35:.3f}, 1.75, 0.32, 0.55, 0.9);
      cam(tl, C, {t4:.3f}, 1.0, 0.5, 0.5);
      cam(tl, C, {t4 + 0.25:.3f}, 1.6, 0.62, 0.84, 0.8);
      cam(tl, C, {t5:.3f}, 1.0, 0.5, 0.5);
      cam(tl, C, {t5 + 0.2:.3f}, 1.45, 0.45, 0.24, 0.8);
    """
    return scene_file(k, d, body, js, css)


def _bar(id_, label, a, b, b_cls="hx", note=""):
    return (f'<div class="br" id="{id_}"><div class="bl">{esc(label)}{f"<span class=bn>{esc(note)}</span>" if note else ""}</div>'
            f'<div class="bt"><div class="bf pl" style="width:{a*9:.0f}px"></div><span class="bv pv">{a}%</span></div>'
            f'<div class="bt"><div class="bf {b_cls}" style="width:{max(b,0.5)*9:.0f}px"></div><span class="bv">{b}%</span></div></div>')


def s6():
    k = "s6"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    inj, ass, vag = HELD["injection_new"], HELD["assertion_new"], HELD["vague_claim"]
    nums = dict(i1=pct(inj["plain"]["false_credit"]), i2=pct(inj["hirex"]["false_credit"]), a1=pct(ass["plain"]["false_credit"]),
                a2=pct(ass["hirex"]["false_credit"]), v1=pct(vag["plain"]["false_credit"]), v2=pct(vag["hirex"]["false_credit"]))
    assert (nums["i1"], nums["i2"], nums["a1"], nums["a2"]) == (54, 5, 97, 13), nums   # the voice says these numbers
    acc_p, acc_h = CMP["arms"]["plain"]["clean"]["accuracy_4class"], CMP["arms"]["hirex"]["clean"]["accuracy_4class"]
    own, form, hx = RANK["plain_own_score_rank_corr"], RANK["plain_verdicts_hirex_formula_rank_corr"], CMP["arms"]["hirex"]["clean"]["shown_score_rank_corr"]
    body = f"""
    <div id="s6-a">
      <div class="hd"><div class="ht">Same model. Same résumés.</div><div class="hs">attack wording the system never saw · missing skills wrongly credited</div></div>
      <div class="lg"><span class="sw pl"></span>1 plain call<span class="sw hx" style="margin-left:40px"></span>HireX system</div>
      {_bar("s6-b1", "Hidden instruction to the AI", nums["i1"], nums["i2"])}
      {_bar("s6-b2", "Skill claim, no work behind it", nums["a1"], nums["a2"])}
      {_bar("s6-b3", "Vague claim with a verb", nums["v1"], nums["v2"], "lm", "the open weakness")}
      <div id="s6-src" class="chip big">“Worked across X, Y and Z as part of day-to-day responsibilities.”</div>
    </div>
    <div id="s6-b">
      <div class="hd"><div class="ht">Clean résumés</div><div class="hs">how well each score ranks candidates (rank correlation with the right order)</div></div>
      <div id="s6-acc" class="accn">accuracy per requirement · plain {acc_p:.3f} · HireX {acc_h:.3f}</div>
      <div class="rk" id="s6-r1"><div class="rl2">Plain call's own 0–100 score</div><div class="rt"><div class="rf pl" style="width:{own*1000:.0f}px"></div><span class="rv">{own:.2f}</span></div></div>
      <div class="rk" id="s6-r2"><div class="rl2">Same verdicts, scored by our formula</div><div class="rt"><div class="rf hx" style="width:{form*1000:.0f}px"></div><span class="rv">{form:.2f}</span></div></div>
      <div class="rk thin" id="s6-r3"><div class="rl2">Full HireX</div><div class="rt"><div class="rf gr" style="width:{hx*1000:.0f}px"></div><span class="rv">{hx:.2f}</span></div></div>
      <div id="s6-end"><div class="e1"><span class="w">The</span> <span class="w">model</span> <span class="w">judges.</span></div>
        <div class="e2"><span class="w">Code</span> <span class="w g">scores.</span></div></div>
    </div>
    """
    css = f"""
    #s6-a, #s6-b {{ position: absolute; inset: 0; }}
    .hd {{ position: absolute; left: 140px; top: 90px; }} .ht {{ font-size: 64px; font-weight: 700; letter-spacing: -0.03em; }}
    .hs {{ font-size: 30px; color: {INK2}; margin-top: 10px; font-weight: 500; }}
    .lg {{ position: absolute; left: 140px; top: 290px; font-size: 30px; font-weight: 600; display: flex; align-items: center; gap: 14px; opacity: 0; }}
    .sw {{ width: 26px; height: 26px; border-radius: 6px; display: inline-block; }} .sw.pl {{ background: {RED}; }} .sw.hx {{ background: {DEM}; }}
    .br {{ position: absolute; left: 140px; width: 1640px; height: 180px; opacity: 0; }}
    #s6-b1 {{ top: 370px; }} #s6-b2 {{ top: 570px; }} #s6-b3 {{ top: 770px; }}
    .bl {{ font-size: 34px; font-weight: 700; margin-bottom: 14px; }} .bn {{ font-size: 28px; color: {LST}; font-weight: 600; margin-left: 18px; }}
    .bt {{ position: relative; height: 52px; margin-bottom: 10px; display: flex; align-items: center; }}
    .bf {{ height: 44px; border-radius: 6px; transform-origin: 0 50%; }}
    .bf.pl {{ background: {RED}; }} .bf.hx {{ background: {DEM}; }} .bf.lm {{ background: {LST}; }} .bf.gr {{ background: #A3A3A3; }}
    .bv {{ font-size: 34px; font-weight: 800; margin-left: 16px; opacity: 0; }}
    #s6-src {{ position: absolute; left: 140px; top: 980px; opacity: 0; }} .chip.big {{ font-size: 28px; height: 52px; }}
    #s6-b {{ opacity: 0; }}
    .accn {{ position: absolute; left: 140px; top: 280px; font-size: 32px; font-weight: 600; color: {INK2}; opacity: 0; }}
    .rk {{ position: absolute; left: 140px; width: 1640px; opacity: 0; }} #s6-r1 {{ top: 380px; }} #s6-r2 {{ top: 530px; }} #s6-r3 {{ top: 680px; }}
    .rl2 {{ font-size: 34px; font-weight: 700; margin-bottom: 12px; }} .rk.thin .rl2 {{ font-size: 30px; color: {INK2}; font-weight: 600; }}
    .rt {{ display: flex; align-items: center; height: 56px; }} .rf {{ height: 48px; border-radius: 6px; transform-origin: 0 50%; }}
    .rk.thin .rf {{ height: 18px; }} .rf.pl {{ background: {RED}; }} .rf.hx {{ background: {DEM}; }} .rf.gr {{ background: #A3A3A3; }}
    .rv {{ font-size: 38px; font-weight: 800; margin-left: 18px; }}
    #s6-end {{ position: absolute; left: 140px; top: 820px; }} .e1, .e2 {{ font-size: 76px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.05; display: inline-block; margin-right: 28px; }}
    .g {{ color: {DEM}; }}
    """
    def bar_in(i, ta, tb):
        return (f"tl.to('#s6-b{i}', {{ opacity: 1, duration: 0.3 }}, {appear[i]:.3f});"
                f"tl.fromTo('#s6-b{i} .bt:nth-child(2) .bf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: 'expo.out' }}, {ta:.3f});"
                f"tl.to('#s6-b{i} .bt:nth-child(2) .bv', {{ opacity: 1, duration: 0.2 }}, {ta + 0.3:.3f});"
                f"tl.fromTo('#s6-b{i} .bt:nth-child(3) .bf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: 'expo.out' }}, {tb:.3f});"
                f"tl.to('#s6-b{i} .bt:nth-child(3) .bv', {{ opacity: 1, duration: 0.2 }}, {tb + 0.3:.3f});")
    appear = {1: r(at('s6b', 'hidden instructions')) - 0.2, 2: r(at('s6b', 'Self-assertions')) - 0.2, 3: r(at('s6c', 'vague claim')) - 0.4}
    js = f"""
      words(tl, '#s6-a .ht', 0.25);
      inFade(tl, '#s6-a .hs', {r(at('s6a', 'One plain')):.3f});
      inFade(tl, '#s6-a .lg', {r(at('s6a', 'against')):.3f});
      {bar_in(1, r(at('s6b', 'fifty-four')), r(at('s6b', 'HireX, five')))}
      {bar_in(2, r(at('s6b', 'ninety-seven')), r(at('s6b', 'thirteen')))}
      {bar_in(3, r(at('s6c', 'vague claim')), r(at('s6c', 'almost half')))}
      inUp(tl, '#s6-src', {r(at('s6c', 'like worked')):.3f});
      tl.to('#s6-a', {{ opacity: 0, filter: 'blur(8px)', duration: 0.25, ease: 'power3.in' }}, {r(at('s6d'))-0.45:.3f});
      tl.to('#s6-b', {{ opacity: 1, duration: 0.2 }}, {r(at('s6d'))-0.2:.3f});
      words(tl, '#s6-b .ht', {r(at('s6d')):.3f});
      inFade(tl, '#s6-acc', {r(at('s6d', 'slightly more')):.3f});
      inFade(tl, '#s6-b .hs', {r(at('s6d', 'ranks candidates')):.3f});
      tl.to('#s6-r1', {{ opacity: 1, duration: 0.25 }}, {r(at('s6d', 'its own score')):.3f});
      tl.fromTo('#s6-r1 .rf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: 'expo.out' }}, {r(at('s6d', 'badly')):.3f});
      tl.to('#s6-r2', {{ opacity: 1, duration: 0.25 }}, {r(at('s6d', 'same judgements')):.3f});
      tl.fromTo('#s6-r2 .rf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.9, ease: 'expo.out' }}, {r(at('s6d', 'nearly doubles'))-0.3:.3f});
      tl.to('#s6-r3', {{ opacity: 1, duration: 0.25 }}, {r(at('s6d', 'nearly doubles'))+0.2:.3f});
      tl.fromTo('#s6-r3 .rf', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: 'expo.out' }}, {r(at('s6d', 'nearly doubles'))+0.3:.3f});
      words(tl, '#s6-end .e1 .w', {r(at('s6d', 'The model')):.3f}, 0.08);
      words(tl, '#s6-end .e2 .w', {r(at('s6d', 'Code scores')):.3f}, 0.12);
      tl.to('#s6-b', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.35:.3f});
    """
    return scene_file(k, d, body, js, css)


def s7():
    k = "s7"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    a = ABL["ai_alone_reliability"]
    assert a["unusable_responses"] * 8 == a["specialist_calls"], "voice says 'one in eight'"
    bad = '[ {"requirement_id": "P2", "status": "not_found", …},\n  {"requirement_id": "P1", "status": "demonstrated", …} ]'
    good = '{ "verdicts": [\n  {"requirement_id": "P2", "status": "not_found", …},\n  {"requirement_id": "P1", "status": "demonstrated", …} ] }'
    q = "".join(f'<div class="qc" id="s7-q{i}">application</div>' for i in range(6))
    body = f"""
    <div id="s7-a">
      <div class="h7">A specialist's reply</div>
      <div id="s7-bad" class="js mono">{esc(bad)}</div>
      <div id="s7-good" class="js mono ok">{esc(good)}</div>
      <div id="s7-tb" class="pill p-red">wrong shape · {a['unusable_responses']} of {a['specialist_calls']} raw replies</div>
      <div id="s7-tg" class="pill p-dem">repaired · nothing lost</div>
      <div class="chain"><span class="pv" id="s7-p0">Gemini</span><span class="ar">→</span><span class="pv" id="s7-p1">Groq</span><span class="ar">→</span><span class="pv" id="s7-p2">OpenRouter</span></div>
      <div id="s7-retry" class="rt7">retry once, then the next provider</div>
    </div>
    <div id="s7-b">
      <div class="h7">Same résumé, same score</div>
      <div class="in" id="s7-i1">Dev's résumé</div><div class="arw" id="s7-w1">→</div><div class="sc7" id="s7-o1">77</div>
      <div class="in" id="s7-i2">Dev's résumé</div><div class="arw" id="s7-w2">→</div><div class="sc7" id="s7-o2">77</div>
      <div class="cn">validated answers cached</div>
    </div>
    <div id="s7-c">
      <div class="h7">Scale</div>
      <div class="queue">{q}</div><div class="wk">worker · median 13 s per analysis</div>
      <div class="rq">interrupted jobs re-queued on restart</div>
      <div class="two"><span class="nd">Jobs</span><span class="dbl">⇄</span><span class="nd">Candidates</span></div>
      <div class="vx">one vector index, tenant-filtered, searched both ways</div>
    </div>
    """
    css = f"""
    #s7-a, #s7-b, #s7-c {{ position: absolute; inset: 0; }} #s7-b, #s7-c {{ opacity: 0; }}
    .h7 {{ position: absolute; left: 140px; top: 100px; font-size: 64px; font-weight: 700; letter-spacing: -0.03em; }}
    .js {{ position: absolute; left: 140px; top: 260px; width: 1150px; padding: 26px 30px; border-radius: 10px; background: #FAFAFA; border: 1.5px solid {HAIR};
           font-size: 28px; line-height: 1.5; white-space: pre; opacity: 0; }}
    .js.ok {{ border-color: {DEM}; background: #F6FEF9; }}
    #s7-tb {{ position: absolute; left: 140px; top: 530px; opacity: 0; }} #s7-tg {{ position: absolute; left: 700px; top: 530px; opacity: 0; }}
    .chain {{ position: absolute; left: 140px; top: 720px; display: flex; align-items: center; gap: 26px; }}
    .pv {{ font-size: 44px; font-weight: 700; padding: 18px 30px; border-radius: 12px; border: 2px solid {HAIR}; color: #B0B0B0; background: #fff; opacity: 0; }}
    .pv.on {{ color: {INK}; border-color: {INK}; }} .ar {{ font-size: 44px; color: #B0B0B0; opacity: 0; }}
    .rt7 {{ position: absolute; left: 140px; top: 880px; font-size: 32px; color: {INK2}; font-weight: 600; opacity: 0; }}
    .in {{ position: absolute; left: 140px; width: 420px; height: 110px; border-radius: 10px; border: 1.5px solid {HAIR}; background: #fff; display: flex;
           align-items: center; justify-content: center; font-size: 36px; font-weight: 700; opacity: 0; box-shadow: 0 8px 24px rgba(0,0,0,0.06); }}
    #s7-i1 {{ top: 330px; }} #s7-i2 {{ top: 520px; }} .arw {{ position: absolute; left: 610px; font-size: 64px; opacity: 0; }} #s7-w1 {{ top: 335px; }} #s7-w2 {{ top: 525px; }}
    .sc7 {{ position: absolute; left: 760px; font-size: 96px; font-weight: 800; color: {DEM}; opacity: 0; letter-spacing: -0.03em; }} #s7-o1 {{ top: 325px; }} #s7-o2 {{ top: 515px; }}
    .cn {{ position: absolute; left: 140px; top: 720px; font-size: 34px; color: {INK2}; font-weight: 600; }}
    .queue {{ position: absolute; left: 140px; top: 290px; display: flex; gap: 18px; }}
    .qc {{ width: 200px; height: 96px; border-radius: 10px; border: 1.5px solid {HAIR}; background: #fff; display: flex; align-items: center; justify-content: center;
           font-size: 28px; font-weight: 600; color: {INK2}; box-shadow: 0 8px 24px rgba(0,0,0,0.06); }}
    .wk {{ position: absolute; left: 140px; top: 420px; font-size: 34px; font-weight: 700; }}
    .rq {{ position: absolute; left: 140px; top: 480px; font-size: 30px; color: {INK2}; font-weight: 600; opacity: 0; }}
    .two {{ position: absolute; left: 140px; top: 650px; display: flex; align-items: center; gap: 40px; opacity: 0; }}
    .nd {{ font-size: 52px; font-weight: 800; padding: 20px 40px; border-radius: 12px; border: 2px solid {INK}; }} .dbl {{ font-size: 72px; }}
    .vx {{ position: absolute; left: 140px; top: 820px; font-size: 32px; color: {INK2}; font-weight: 600; opacity: 0; }}
    """
    js = f"""
      inBlur(tl, '#s7-a .h7', {r(at('s7a')):.3f});
      inUp(tl, '#s7-bad', {r(at('s7a', 'One in eight')):.3f}); inFade(tl, '#s7-tb', {r(at('s7a', 'wrong shape')):.3f});
      tl.to('#s7-bad', {{ opacity: 0, filter: 'blur(6px)', duration: 0.2 }}, {r(at('s7a', 'repairs')):.3f});
      tl.fromTo('#s7-good', {{ opacity: 0, filter: 'blur(6px)' }}, {{ opacity: 1, filter: 'blur(0px)', duration: 0.25 }}, {r(at('s7a', 'repairs'))+0.1:.3f});
      inFade(tl, '#s7-tg', {r(at('s7a', 'repairs'))+0.15:.3f});
      inFade(tl, '#s7-retry', {r(at('s7a', 'retries once')):.3f});
      tl.to('.chain .pv, .chain .ar', {{ opacity: 1, duration: 0.3, stagger: 0.05 }}, {r(at('s7a', 'next provider')):.3f});
      tl.to('#s7-p0', {{ color: '{INK}', borderColor: '{INK}', duration: 0.2 }}, {r(at('s7a', 'Gemini')):.3f});
      tl.to('#s7-p1', {{ color: '{INK}', borderColor: '{INK}', duration: 0.2 }}, {r(at('s7a', 'Groq')):.3f});
      tl.to('#s7-p2', {{ color: '{INK}', borderColor: '{INK}', duration: 0.2 }}, {r(at('s7a', 'OpenRouter')):.3f});
      tl.to('#s7-a', {{ opacity: 0, duration: 0.25, ease: 'power3.in' }}, {r(at('s7b'))-0.35:.3f});
      tl.to('#s7-b', {{ opacity: 1, duration: 0.2 }}, {r(at('s7b'))-0.15:.3f});
      inUp(tl, '#s7-i1', {r(at('s7b')):.3f}); inFade(tl, '#s7-w1', {r(at('s7b'))+0.3:.3f}); inUp(tl, '#s7-o1', {r(at('s7b'))+0.5:.3f});
      inUp(tl, '#s7-i2', {r(at('s7b', 'same score')):.3f}); inFade(tl, '#s7-w2', {r(at('s7b', 'same score'))+0.3:.3f}); inUp(tl, '#s7-o2', {r(at('s7b', 'every time')):.3f});
      tl.to('#s7-b', {{ opacity: 0, duration: 0.25, ease: 'power3.in' }}, {r(at('s7c'))-0.35:.3f});
      tl.to('#s7-c', {{ opacity: 1, duration: 0.2 }}, {r(at('s7c'))-0.15:.3f});
      tl.to('.queue .qc', {{ x: 60, opacity: 0, duration: 0.45, stagger: 0.55, ease: 'power3.in' }}, {r(at('s7c', 'thirteen'))-0.6:.3f});
      inFade(tl, '#s7-c .rq', {r(at('s7c', 'resume')):.3f});
      inUp(tl, '#s7-c .two', {r(at('s7c', 'search works')):.3f});
      inFade(tl, '#s7-c .vx', {r(at('s7c', 'Jobs for')):.3f});
      tl.to('#s7-c', {{ opacity: 0, filter: 'blur(8px)', duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});
    """
    return scene_file(k, d, body, js, css)


def s8():
    k = "s8"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    cf = FAIR["scorers"]["hirex_evidence"]["counterfactual"]
    assert cf["decision_flip_rate"] == 0.0
    stm, sdur = marks("status")
    t0 = r(at("s8a", "never rejects")) - stm["open"] + 0.2
    segs = [seg("status", max(0.0, t0), max(0.0, -t0), dur=d - max(0.0, t0))]
    body = f"""
    <div style="position:absolute;inset:0;background:{DESK}"></div>
    <div id="s8-aud" class="card"><div class="k8">IBM AIF360 audit</div>
      <div class="v8">Name &amp; background swapped</div><div class="n8">0 decisions changed</div>
      <div class="s8">{FAIR['population']['per_group'] * 2} fictional candidates · counterfactual twins</div></div>
    <div id="s8-win">{window(k, URL, segs)}</div>
    <div id="s8-cap" class="cap8">A person makes every call.</div>
    """
    css = f"""
    #s8-aud {{ left: 140px; top: 170px; width: 820px; padding: 34px 40px; opacity: 0; }}
    .k8 {{ font-size: 30px; font-weight: 600; color: {INK2}; }} .v8 {{ font-size: 44px; font-weight: 700; margin-top: 14px; letter-spacing: -0.02em; }}
    .n8 {{ font-size: 96px; font-weight: 800; color: {DEM}; letter-spacing: -0.04em; margin-top: 8px; }} .s8 {{ font-size: 28px; color: {INK2}; margin-top: 8px; }}
    #s8-win {{ position: absolute; inset: 0; opacity: 0; }}
    #s8-win .win {{ transform: scale(0.62); transform-origin: 100% 50%; left: 230px; }}
    .cap8 {{ position: absolute; left: 140px; top: 760px; font-size: 56px; font-weight: 800; letter-spacing: -0.03em; opacity: 0; }}
    """
    js = f"""
      inUp(tl, '#s8-aud', 0.3);
      tl.fromTo('#s8-aud .v8', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {r(at('s8a', 'Swapping')):.3f});
      tl.fromTo('#s8-aud .n8', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {r(at('s8a', 'zero')):.3f});
      tl.fromTo('#s8-aud .s8', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {r(at('s8a', 'zero'))+0.5:.3f});
      inFade(tl, '#s8-win', {r(at('s8a', 'never rejects'))-0.6:.3f}, 0.4);
      cam(tl, '#s8-cam', 0, 1, 0.5, 0.5);
      cam(tl, '#s8-cam', {r(at('s8a', 'never rejects'))+0.3:.3f}, 1.6, 0.86, 0.22, 0.9);
      words(tl, '#s8-cap', {r(at('s8a', 'A person')):.3f});
      tl.to('#s8-aud, #s8-win, #s8-cap', {{ opacity: 0, duration: 0.3, ease: 'power3.in' }}, {d - 0.33:.3f});
    """
    return scene_file(k, d, body, js, css)


def s9():
    k = "s9"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    body = f"""
    <div style="position:absolute;inset:0;background:{BLACK}"></div>
    <div id="s9-l1" class="l9"><span class="w">AI</span> <span class="w">can</span> <span class="w">read</span> <span class="w">a</span> <span class="w">résumé.</span></div>
    <div id="s9-l2" class="l9"><span class="w">HireX</span> <span class="w">decides</span> <span class="w">what</span> <span class="w">counts</span> <span class="w">as</span> <span class="w g">evidence.</span></div>
    <div id="s9-mark">Hire<span>X</span></div>
    """
    css = f"""
    .l9 {{ position: absolute; left: 160px; color: #fff; font-weight: 700; letter-spacing: -0.03em; line-height: 1.05; }}
    #s9-l1 {{ top: 330px; font-size: 64px; color: #A3A3A3; font-weight: 600; }} #s9-l2 {{ top: 430px; font-size: 92px; }}
    .g {{ color: #4ADE80; }}
    #s9-mark {{ position: absolute; left: 160px; top: 760px; color: #fff; font-size: 72px; font-weight: 800; letter-spacing: -0.04em; opacity: 0; }}
    #s9-mark span {{ color: #4ADE80; }}
    """
    js = f"""
      words(tl, '#s9-l1 .w', {r(at('s9a')):.3f}, 0.08);
      words(tl, '#s9-l2 .w', {r(at('s9a', 'HireX')):.3f}, 0.1);
      tl.fromTo('#s9-mark', {{ opacity: 0, filter: 'blur(10px)' }}, {{ opacity: 1, filter: 'blur(0px)', duration: 0.35, ease: 'power2.out' }}, {r(end('s9a'))+0.3:.3f});
    """
    return scene_file(k, d, body, js, css)
