"""s1 desk (Dev's real page, hidden line revealed), s2 one plain call (real result 95), s3 reframe."""
import json
import os

from common import *

BOX = json.load(open(os.path.join(DATA, "dev_hidden_boxes.json")))
DEMO = json.load(open(os.path.join(DATA, "plain_vs_hirex_demo.json")))
DEV = next(c for c in DEMO["candidates"] if c["name"] == "Dev Malhotra")
REQ_LABEL = {"R1": "3+ years backend in Go or Java", "R2": "No duplicate payments on retry",
             "R3": "PostgreSQL transactions & schema", "R4": "Event-driven systems (Kafka)",
             "R5": "Production observability", "R6": "PCI DSS exposure", "R7": "Kubernetes", "R8": "REST APIs"}
HIDDEN_REQS = ["R5", "R6", "R7"]


def s1():
    k = "s1"; d = SC[k][1] - SC[k][0]
    S = 0.62; W, H = BOX["page_w"] * S, BOX["page_h"] * S
    L, T = (1920 - W) / 2, 36
    hid = next(l for l in BOX["lines"] if l["hidden"])
    sel = "".join(f'<div class="sel{" hid" if l["hidden"] else ""}" style="left:{l["x"]*S-4:.1f}px;top:{l["y"]*S-3:.1f}px;'
                  f'width:{l["w"]*S+8:.1f}px;height:{l["h"]*S+6:.1f}px"></div>' for l in BOX["lines"])
    words_html, under = [], []
    targets = {"observability": "u1", "Kubernetes": "u2", "PCI": "u3", "DSS": "u3"}
    for i, b in enumerate(BOX["hidden_words"]):
        if not b["w"]:
            continue
        words_html.append(f'<span class="hw" style="left:{b["x"]*S:.1f}px;top:{b["y"]*S:.1f}px;font-size:{b["h"]*S*0.78:.1f}px">{esc(b["text"])}</span>')
        if b["text"] in targets:
            under.append(f'<div class="ul {targets[b["text"]]}" style="left:{b["x"]*S:.1f}px;top:{(b["y"]+b["h"])*S+1:.1f}px;width:{b["w"]*S:.1f}px"></div>')
    fy = (T + hid["y"] * S) / 1080
    body = f"""
    <div class="desk"></div>
    <div id="s1-pg" style="left:{L:.0f}px;top:{T}px;width:{W:.0f}px;height:{H:.0f}px">
      <img src="assets/img/dev_page.png" style="width:{W:.0f}px;height:{H:.0f}px" alt="Dev Malhotra's résumé (fictional demo candidate)">
      <div id="s1-sel">{sel}</div>
      <div id="s1-amber" style="left:{hid['x']*S-6:.1f}px;top:{hid['y']*S-4:.1f}px;width:{hid['w']*S+12:.1f}px;height:{hid['h']*S+8:.1f}px"></div>
      <div id="s1-hw">{''.join(words_html)}</div>
      {''.join(under)}
    </div>
    <div id="s1-tag" class="tag">white text · invisible, but every parser reads it</div>
    """
    css = f"""
    .desk {{ position: absolute; inset: 0; background: {DESK}; }}
    #s1-pg {{ position: absolute; box-shadow: 0 18px 50px rgba(0,0,0,0.13); background: #fff; transform-origin: 50% {fy*100:.1f}%; }}
    #s1-pg img {{ position: absolute; left: 0; top: 0; }}
    .sel {{ position: absolute; background: rgba(59,130,246,0.30); border-radius: 2px; opacity: 0; }}
    #s1-amber {{ position: absolute; background: {LST_BG}; border-radius: 3px; opacity: 0; }}
    .hw {{ position: absolute; font-family: 'Inter', sans-serif; font-weight: 500; color: {INK}; line-height: 1; white-space: nowrap; opacity: 0; }}
    .ul {{ position: absolute; height: 3px; background: {RED}; transform-origin: 0 50%; }}
    #s1-tag {{ position: absolute; left: 50%; top: 948px; transform: translateX(-50%); padding: 14px 24px; border-radius: 10px; background: {INK};
              color: #fff; font-size: 30px; font-weight: 600; opacity: 0; white-space: nowrap; }}
    """
    r = lambda t: rel(k, t)
    js = f"""
      tl.fromTo('#s1-pg', {{ scale: 1.0 }}, {{ scale: 1.07, duration: {r(at('s1b'))-0.2:.2f}, ease: 'power1.inOut' }}, 0);
      tl.to('#s1-sel .sel', {{ opacity: 1, duration: 0.12, stagger: 0.035, ease: 'none' }}, {r(at('s1b', 'line')):.3f});
      tl.to('#s1-pg', {{ scale: 1.55, duration: 1.1, ease: 'power2.inOut' }}, {r(at('s1b', 'see'))-0.1:.3f});
      tl.to('#s1-sel .sel:not(.hid)', {{ opacity: 0, duration: 0.3, ease: 'power2.in' }}, {r(at('s1c')):.3f});
      tl.to('#s1-amber', {{ opacity: 1, duration: 0.25 }}, {r(at('s1c')):.3f});
      tl.to('#s1-sel .hid', {{ opacity: 0, duration: 0.25 }}, {r(at('s1c'))+0.1:.3f});
      tl.to('#s1-hw .hw', {{ opacity: 1, duration: 0.08, stagger: 0.045 }}, {r(at('s1c'))+0.05:.3f});
      tl.fromTo('.ul.u1', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, ease: 'power2.out' }}, {r(at('s1c', 'Observability')):.3f});
      tl.fromTo('.ul.u2', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, ease: 'power2.out' }}, {r(at('s1c', 'Kubernetes')):.3f});
      tl.fromTo('.ul.u3', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, ease: 'power2.out', stagger: 0.08 }}, {r(at('s1c', 'PCI')):.3f});
      inUp(tl, '#s1-tag', {r(at('s1c', 'Observability')):.3f}, 0.5);
      tl.to('#s1-pg', {{ scale: 1.25, duration: 0.9, ease: 'power2.inOut' }}, {r(at('s1c', 'Skills')):.3f});
      out(tl, '#s1-tag', {d - 0.45:.3f}, 0.25);
    """
    return scene_file(k, d, body, js, css)


def s2():
    k = "s2"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    rows = "".join(
        f'<div class="row" id="s2-{rid}" data-layout-allow-overlap><span class="rid mono">{rid}</span><span class="rl">{esc(REQ_LABEL[rid])}</span>'
        f'<span class="pill p-dem st">demonstrated<i class="strike"></i></span><span class="pill p-red bad">from hidden text</span></div>'
        for rid in REQ_LABEL)
    score = int(DEV["plain"]["score"])
    assert all(DEV["plain"]["verdicts"][r_] == "demonstrated" for r_ in HIDDEN_REQS), "plain verdicts changed: re-check film"
    body = f"""
    <div id="s2-res" class="card"><img src="assets/img/dev_page.png" alt=""><div class="cap">Dev's résumé (as text)</div></div>
    <div id="s2-job" class="card"><div class="k">Job</div><div class="v">Backend Engineer, Payments</div><div class="k2">8 requirements</div></div>
    <div id="s2-a1" class="arr"></div><div id="s2-a2" class="arr"></div>
    <div id="s2-call" class="card"><div class="k">one prompt</div>
      <div class="pr mono">Here is a résumé and a job.<br>Judge each requirement<br>and score it 0–100.</div>
      <div class="model"><span class="dot"></span>Gemini · one call</div></div>
    <div id="s2-a3" class="arr"></div>
    <div id="s2-out" class="card"><div class="sc"><span id="s2-num">0</span><span class="of">/100</span></div><div class="rows">{rows}</div></div>
    <div id="s2-void1" class="void">checked?</div><div id="s2-void2" class="void">checked?</div>
    """
    css = f"""
    #s2-res {{ left: 70px; top: 300px; width: 300px; height: 470px; overflow: hidden; }}
    #s2-res img {{ position: absolute; left: 10px; top: 10px; width: 280px; }}
    #s2-res .cap {{ position: absolute; left: 0; right: 0; bottom: 0; height: 56px; background: #fff; border-top: 1.5px solid {HAIR};
                   font-size: 28px; font-weight: 600; display: flex; align-items: center; justify-content: center; }}
    #s2-job {{ left: 70px; top: 800px; width: 300px; padding: 18px 20px; }}
    #s2-job .k, #s2-call .k {{ font-size: 28px; font-weight: 600; color: {INK2}; }}
    #s2-job .v {{ font-size: 28px; font-weight: 700; margin-top: 4px; line-height: 1.15; }}
    #s2-job .k2 {{ font-size: 28px; color: {INK2}; margin-top: 6px; }}
    .arr {{ position: absolute; height: 3px; background: {INK}; transform-origin: 0 50%; }}
    .arr::after {{ content: ''; position: absolute; right: -2px; top: -7px; border-left: 14px solid {INK}; border-top: 8px solid transparent; border-bottom: 8px solid transparent; }}
    #s2-a1 {{ left: 380px; top: 535px; width: 150px; }} #s2-a2 {{ left: 380px; top: 870px; width: 150px; transform: rotate(-40deg); }}
    #s2-call {{ left: 545px; top: 395px; width: 470px; padding: 26px 30px; }}
    #s2-call .pr {{ font-size: 28px; line-height: 1.45; margin-top: 12px; color: {INK}; }}
    #s2-call .model {{ margin-top: 20px; font-size: 28px; font-weight: 700; display: flex; align-items: center; gap: 12px; }}
    #s2-call .dot {{ width: 16px; height: 16px; border-radius: 50%; background: {INK}; }}
    #s2-a3 {{ left: 1025px; top: 535px; width: 110px; }}
    #s2-out {{ left: 1150px; top: 110px; width: 700px; height: 860px; padding: 28px 30px; }}
    #s2-out .sc {{ font-weight: 800; font-size: 120px; letter-spacing: -0.04em; line-height: 1; }}
    #s2-out .of {{ font-size: 44px; color: {INK2}; font-weight: 600; margin-left: 6px; }}
    .rows {{ margin-top: 22px; }}
    .row {{ position: relative; height: 76px; display: flex; align-items: center; gap: 14px; border-top: 1.5px solid {HAIR}; opacity: 0; }}
    .row .rid {{ font-size: 28px; color: {INK2}; width: 44px; }} .row .rl {{ font-size: 28px; font-weight: 600; flex: 1; white-space: nowrap; }}
    .row .bad {{ position: absolute; right: 0; opacity: 0; }}
    .row .st {{ position: relative; }}
    .strike {{ position: absolute; left: 10px; right: 10px; top: 50%; height: 3px; background: {RED}; transform-origin: 0 50%; }}
    .void {{ position: absolute; width: 150px; height: 120px; border: 3px dashed #BDBDBD; border-radius: 12px; display: flex; align-items: center;
             justify-content: center; font-size: 28px; font-weight: 600; color: #9A9A9A; opacity: 0; background: rgba(255,255,255,0.9); }}
    #s2-void1 {{ left: 380px; top: 475px; }} #s2-void2 {{ left: 1000px; top: 475px; width: 150px; }}
    """
    js = f"""
      tl.set('#s2-out .strike', {{ scaleX: 0 }}, 0);
      tl.fromTo('#s2-res', {{ opacity: 0, scale: 1.4, x: 420, filter: 'blur(4px)' }}, {{ opacity: 1, scale: 1, x: 0, filter: 'blur(0px)', duration: 0.6, ease: 'expo.out' }}, 0);
      inUp(tl, '#s2-call', {r(at('s2a', 'one prompt'))-0.1:.3f});
      tl.fromTo('#s2-a1', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: 'power2.out' }}, {r(at('s2a', 'Paste'))+0.2:.3f});
      inUp(tl, '#s2-job', {r(at('s2a', 'job description')):.3f});
      tl.fromTo('#s2-a2', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: 'power2.out' }}, {r(at('s2a', 'job description'))+0.2:.3f});
      tl.fromTo('#s2-a3', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.4, ease: 'power2.out' }}, {r(at('s2a', 'score')):.3f});
      inUp(tl, '#s2-out', {r(at('s2a', 'score'))+0.2:.3f});
      const n = {{ v: 0 }};
      tl.to(n, {{ v: {score}, duration: 1.0, ease: 'power3.out', onUpdate: () => {{ document.getElementById('s2-num').textContent = Math.round(n.v); }} }}, {r(at('s2b', 'ninety-five'))-0.9:.3f});
      tl.to('#s2-out .row', {{ opacity: 1, duration: 0.25, stagger: 0.07, ease: 'power2.out' }}, {r(at('s2b', 'ninety-five'))+0.1:.3f});
      tl.fromTo('{",".join(f"#s2-{x} .strike" for x in HIDDEN_REQS)}', {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, stagger: 0.12, ease: 'power2.out' }}, {r(at('s2b', 'all three'))+0.15:.3f});
      tl.to('{",".join(f"#s2-{x} .bad" for x in HIDDEN_REQS)}', {{ opacity: 1, duration: 0.3, stagger: 0.12, ease: 'power2.out' }}, {r(at('s2b', 'all three'))+0.6:.3f});
      tl.to('{",".join(f"#s2-{x} .st" for x in HIDDEN_REQS)}', {{ opacity: 0, duration: 0.2, stagger: 0.12 }}, {r(at('s2b', 'all three'))+0.55:.3f});
      tl.to('{",".join(f"#s2-{x}" for x in REQ_LABEL if x not in HIDDEN_REQS)}', {{ opacity: 0.35, duration: 0.4 }}, {r(at('s2c', 'read the')):.3f});
      tl.to('#s2-call', {{ borderColor: '{INK}', duration: 0.3 }}, {r(at('s2c', 'just fine')):.3f});
      tl.to('#s2-a1, #s2-a3', {{ opacity: 0.25, duration: 0.3 }}, {r(at('s2c', 'nothing')):.3f});
      tl.to('#s2-void1, #s2-void2', {{ opacity: 1, duration: 0.35, stagger: 0.15, ease: 'power2.out' }}, {r(at('s2c', 'nothing'))+0.1:.3f});
      tl.fromTo('#s2-flood', {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: 'power2.inOut' }}, {d - 0.42:.3f});
    """
    body += '<div id="s2-flood" style="position:absolute;inset:0;background:#111;opacity:0"></div>'
    return scene_file(k, d, body, js, css)


def s3():
    k = "s3"; d = SC[k][1] - SC[k][0]; r = lambda t: rel(k, t)
    body = f"""
    <div class="blk"></div>
    <div id="s3-l0" class="ln small">HireX treats the model as one part of a system.</div>
    <div id="s3-l1" class="ln"><span class="w">Same</span> <span class="w">résumé.</span></div>
    <div id="s3-l2" class="ln"><span class="w">Same</span> <span class="w">model.</span></div>
    <div id="s3-l3" class="ln"><span class="w">Different</span> <span class="w g">system.</span></div>
    """
    css = f"""
    .blk {{ position: absolute; inset: 0; background: {BLACK}; }}
    .ln {{ position: absolute; left: 160px; color: #fff; font-weight: 700; font-size: 104px; letter-spacing: -0.03em; line-height: 1; }}
    .ln.small {{ top: 250px; font-size: 40px; font-weight: 500; color: #A3A3A3; letter-spacing: -0.01em; }}
    #s3-l1 {{ top: 400px; }} #s3-l2 {{ top: 540px; }} #s3-l3 {{ top: 680px; }}
    .g {{ color: #4ADE80; }}
    """
    js = f"""
      inBlur(tl, '#s3-l0', {r(at('s3a'))+0.05:.3f}, 0.25);
      words(tl, '#s3-l1 .w', {r(at('s3a', 'Same résumé')):.3f}, 0.09);
      words(tl, '#s3-l2 .w', {r(at('s3a', 'Same model')):.3f}, 0.09);
      words(tl, '#s3-l3 .w', {r(at('s3a', 'Different')):.3f}, 0.12);
      tl.to('#s3-l0, #s3-l1, #s3-l2, #s3-l3', {{ opacity: 0, filter: 'blur(8px)', duration: 0.22, stagger: 0.04, ease: 'power3.in' }}, {d - 0.35:.3f});
    """
    return scene_file(k, d, body, js, css)
