"""Shared pieces for the HireX film build (pattern from gen-ed's build): timeline from real VO durations, palette, CSS,
helpers. Edit here or in scenes_*.py, then: python3 build/build.py  (writes index.html + compositions/*.html)."""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VP = os.path.join(ROOT, "..")
DUR = json.load(open(os.path.join(VP, "audio", "vo", "durations.json")))
LINES = {L["id"]: L["text"] for L in json.load(open(os.path.join(VP, "audio", "tools", "lines.json")))["lines"]}
DATA = os.path.join(VP, "data")

WORDS = json.load(open(os.path.join(VP, "audio", "vo", "words.json")))
PENDING = set()
for _id, _txt in LINES.items():          # lines not voiced yet: estimate from word count until real audio exists
    if not DUR.get(_id) or not os.path.exists(os.path.join(VP, "audio", "vo", "fast", f"{_id}.wav")):
        DUR[_id] = round(len(_txt.split()) / 3.35, 2); PENDING.add(_id)


def seq(ids, start=0.4, gap=0.45):
    """Scene-relative starts for lines spoken back to back."""
    out, t = {}, start
    for i in ids:
        out[i] = round(t, 2); t += DUR[i] + gap
    return out, round(t, 2)


# ---- film v2: scenes and where each line starts inside its scene (seconds). Lines are anchored to footage marks. ----
_S5, _S5_END = seq(["ar1", "ar2", "ar3", "ar4", "a4", "a5"], start=0.6, gap=0.5)
PLAN = [
    ("s1", 27.0, {"h1": 0.5, "h2": 4.4, "h3": 7.0, "h4": 14.0, "h5": 19.6, "gh": 23.6}),
    ("s2", 96.8, {"r1": 0.4, "r2": 2.2, "r3": 7.6, "r4": 14.1, "r5": 18.9, "g1": 22.3, "r6": 27.0, "g2": 31.3, "r7": 34.5,
                  "g3": 39.3, "r8": 44.6, "r9": 50.6, "r10": 56.2, "g4": 61.2, "r11": 67.5, "g5": 73.0, "r12": 79.0,
                  "g6": 81.7, "r13": 87.4, "g7": 91.4}),
    ("s3", 38.0, {"c1": 0.3, "c2": 1.4, "g8": 6.3, "c3": 10.1, "g9": 13.9, "c4": 16.8, "g10": 23.2, "c5": 26.1, "g11": 30.0}),
    ("s4", 11.4, {"b1": 0.5, "b2": 4.6}),
    ("s5", max(_S5_END + 1.2, 30.0), _S5),
    ("s6", 13.8, {"z1": 0.5, "z2": 6.8}),
]
TAIL = {"s6": 2.8, "s1": 1.5}             # seconds the picture holds after the last line (the closing card needs to land)
SCENES, VO = [], {}
_t = 0.0
for _k, _d, _lines in PLAN:
    _prev = None
    for _id, _off in sorted(_lines.items(), key=lambda kv: kv[1]):   # anchors are earliest starts; never overlap
        _start = _t + _off if _prev is None else max(_t + _off, _prev + 0.35)
        VO[_id] = round(_start, 3); _prev = _start + DUR[_id]
    _d = max(_d, round(_prev - _t + TAIL.get(_k, 0.7), 2))           # a scene always fits its narration
    SCENES.append((_k, round(_t, 3), round(_t + _d, 3)))
    _t += _d
TOTAL = round(_t, 3)
SC = {k: (a, b) for k, a, b in SCENES}
COVERAGE = []                 # (scene, from, to, seconds) stretches with no narration, reported by the build
for _k, _a, _b in SCENES:
    _ids = sorted(PLAN[[p[0] for p in PLAN].index(_k)][2], key=lambda i: VO[i])
    _t = _a
    for _i in _ids:
        assert VO[_i] >= _t - 0.01 or _t == _a, ("overlap", _i, round(VO[_i] - _a, 2), round(_t - _a, 2))
        if VO[_i] - _t > 2.0:
            COVERAGE.append((_k, round(_t - _a, 1), round(VO[_i] - _a, 1), round(VO[_i] - _t, 1)))
        _t = VO[_i] + DUR[_i]
    if _b - _t > max(2.6, TAIL.get(_k, 0) + 0.1):
        COVERAGE.append((_k, round(_t - _a, 1), round(_b - _a, 1), round(_b - _t, 1)))
for _k, _a, _b in SCENES:      # no line may run past its scene
    for _id in PLAN[[p[0] for p in PLAN].index(_k)][2]:
        assert VO[_id] + DUR[_id] <= _b + 0.01, (_id, VO[_id] + DUR[_id], _b)


def warp(scene, t):
    """Map a time in the scene as originally planned (PLAN anchors, PLAN length) to the same moment in the voiced scene.
    Footage was cut against the plan; when real takes run longer or shorter, the picture follows the voice."""
    i = [p[0] for p in PLAN].index(scene); a, b = SC[scene]
    knots = [(0.0, 0.0)] + sorted((off, VO[j] - a) for j, off in PLAN[i][2].items()) + [(PLAN[i][1], b - a)]
    knots = [k for n, k in enumerate(knots) if n == 0 or k[0] > knots[n - 1][0]]
    for (x0, y0), (x1, y1) in zip(knots, knots[1:]):
        if t <= x1:
            return y0 + (y1 - y0) * (max(t, x0) - x0) / (x1 - x0)
    x0, y0 = knots[-1]
    return y0 + (t - x0)


ALIAS = {"qdrant": "quad", "langgraph": "lan", "groq": "grok", "ats": "ts"}   # how the voice's transcript spells these


def _norm(w):
    return "".join(ch for ch in w.lower().replace("é", "e") if ch.isalnum())


def at(line, frag=None, k=0.0):
    """Absolute time a word is spoken: real whisper word timestamps; character-offset estimate as fallback."""
    t0, d, text = VO[line], DUR[line], LINES[line]
    if frag is None:
        return round(t0 + k, 3)
    target = [ALIAS.get(_norm(x), _norm(x)) for x in frag.split()]
    ws = WORDS.get(line, [])
    for i in range(len(ws)):
        if all(i + j < len(ws) and _norm(ws[i + j]["text"]).startswith(target[j][:4]) for j in range(min(2, len(target)))):
            return round(t0 + ws[i]["start"] + k, 3)
    i = text.lower().find(frag.lower())
    assert i >= 0, (line, frag)
    return round(t0 + d * (i / max(1, len(text))) + k, 3)


def end(line, k=0.0):
    return round(VO[line] + DUR[line] + k, 3)


def rel(scene, t):
    """Absolute time → time inside a scene."""
    return round(t - SC[scene][0], 3)


# ---- look (SPEC.md) ----
INK, INK2, HAIR, WHITE, DESK, BLACK = "#141414", "#6B6B6B", "#E5E5E5", "#FFFFFF", "#F4F4F2", "#111111"
DEM, DEM_BG = "#15803D", "#DCFCE7"
REL, REL_BG = "#2563EB", "#DBEAFE"
LST, LST_BG = "#B45309", "#FEF3C7"
NF, NF_BG = "#6B6B6B", "#F4F4F4"
RED = "#DC2626"

BASE_CSS = f"""
#root {{ position: absolute; inset: 0; overflow: hidden; background: {WHITE}; color: {INK}; font-family: 'Inter', sans-serif; }}
.mono {{ font-family: 'JetBrains Mono', monospace; }}
.w {{ display: inline-block; }}
.card {{ position: absolute; background: {WHITE}; border: 1.5px solid {HAIR}; border-radius: 10px; box-shadow: 0 8px 24px rgba(0,0,0,0.08); }}
.pill {{ display: inline-flex; align-items: center; height: 42px; padding: 0 16px; border-radius: 999px; font-size: 28px; font-weight: 600; white-space: nowrap; }}
.p-dem {{ color: {DEM}; background: {DEM_BG}; }} .p-rel {{ color: {REL}; background: {REL_BG}; }}
.p-lst {{ color: {LST}; background: {LST_BG}; }} .p-nf {{ color: {NF}; background: {NF_BG}; }}
.p-red {{ color: {RED}; background: #FEE2E2; }}
.chip {{ display: inline-flex; align-items: center; height: 40px; padding: 0 12px; border-radius: 8px; background: #F1F1EF; border: 1.5px solid {HAIR};
         font-family: 'JetBrains Mono', monospace; font-size: 28px; font-weight: 600; color: {INK}; white-space: nowrap; }}
.title {{ font-weight: 700; letter-spacing: -0.02em; line-height: 1.05; }}
.label {{ font-size: 30px; font-weight: 500; color: {INK2}; }}
/* product window: light browser frame on the white stage */
.win {{ position: absolute; left: 160px; top: 70px; width: 1600px; height: 940px; border-radius: 14px; background: {WHITE};
        border: 1.5px solid #DADADA; box-shadow: 0 24px 60px rgba(0,0,0,0.12); overflow: hidden; }}
.win .bar {{ position: absolute; left: 0; right: 0; top: 0; height: 40px; background: #F3F3F3; border-bottom: 1.5px solid {HAIR};
             display: flex; align-items: center; gap: 9px; padding-left: 16px; }}
.win .bar i {{ width: 13px; height: 13px; border-radius: 50%; background: #D4D4D4; display: inline-block; }}
.win .bar .url {{ margin-left: 18px; height: 26px; padding: 0 14px; border-radius: 7px; background: {WHITE}; color: {INK2};
                  font-family: 'JetBrains Mono', monospace; font-size: 15px; display: flex; align-items: center; }}
.win .vp {{ position: absolute; left: 0; top: 40px; width: 1600px; height: 900px; overflow: hidden; background: {WHITE}; }}
.cam {{ position: absolute; left: 0; top: 0; width: 1600px; height: 900px; transform-origin: 0 0; }}
.cam video {{ position: absolute; left: 0; top: 0; width: 1600px; height: 900px; object-fit: cover; }}
"""

JS_HELPERS = """
function words(tl, sel, t, gap) { tl.fromTo(sel, { opacity: 0, filter: 'blur(6px)' }, { opacity: 1, filter: 'blur(0px)', duration: 0.14, stagger: gap || 0.07, ease: 'power2.out' }, t); }
function inUp(tl, sel, t, d) { tl.fromTo(sel, { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: d || 0.55, ease: 'expo.out' }, t); }
function inFade(tl, sel, t, d) { tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: d || 0.4, ease: 'power2.out' }, t); }
function inBlur(tl, sel, t, d) { tl.fromTo(sel, { opacity: 0, filter: 'blur(8px)' }, { opacity: 1, filter: 'blur(0px)', duration: d || 0.2, ease: 'power2.out' }, t); }
function out(tl, sel, t, d) { tl.to(sel, { opacity: 0, duration: d || 0.3, ease: 'power3.in' }, t); }
// punch-in on a 1600x900 footage camera: zoom z centred on focus (fx, fy in 0..1), clamped to the frame
function camPose(z, fx, fy) { const W = 1600, H = 900; let x = W / 2 - fx * W * z, y = H / 2 - fy * H * z;
  x = Math.min(0, Math.max(W - W * z, x)); y = Math.min(0, Math.max(H - H * z, y)); return { x, y, scale: z }; }
function cam(tl, sel, t, z, fx, fy, d) { const p = camPose(z, fx, fy); if (!d) tl.set(sel, p, t); else tl.to(sel, Object.assign(p, { duration: d, ease: 'power2.inOut' }), t); }
"""


def scene_file(cid, dur, body, js, extra_css=""):
    return f"""<template>
  <style>
{BASE_CSS}
{extra_css}
  </style>
  <div id="root" data-composition-id="{cid}" data-start="0" data-duration="{dur:.3f}" data-width="1920" data-height="1080">
{body}
  </div>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
{JS_HELPERS}
{js}
      window.__timelines["{cid}"] = tl;
    }})();
  </script>
</template>
"""


def wsplit(text, cls="w"):
    return " ".join(f'<span class="{cls}">{html.escape(w)}</span>' for w in text.split())


def esc(s):
    return html.escape(s)


def footage(prefix, segs):
    """<video> clips inside a camera; segs: dicts (clip, start, media, dur, rate) in scene time."""
    out = []
    for i, v in enumerate(segs):
        out.append(f'<video id="{prefix}-v{i}" class="clip" src="assets/clips/{v["clip"]}.mp4" muted playsinline '
                   f'data-start="{v["start"]:.3f}" data-duration="{v["dur"]:.3f}" data-media-start="{v["media"]:.3f}" '
                   f'data-playback-rate="{v.get("rate", 1)}" data-track-index="{2 + i % 2}"></video>')
    return "".join(out)


def seg(clip, start, media_in, media_out=None, rate=1.0, dur=None):
    if dur is None:
        dur = (media_out - media_in) / rate
    return {"clip": clip, "start": round(start, 3), "media": media_in, "rate": rate, "dur": round(dur, 3)}


def window(prefix, url, segs, extra=""):
    return (f'<div class="win" id="{prefix}-win"><div class="bar"><i></i><i></i><i></i>'
            f'<div class="url" data-layout-ignore>{esc(url)}</div></div>'
            f'<div class="vp"><div class="cam" id="{prefix}-cam">{footage(prefix, segs)}{extra}</div></div></div>')


def marks(clip):
    d = json.load(open(os.path.join(ROOT, "assets", "clips", f"{clip}.marks.json")))
    return {m["name"]: m["t"] for m in d["marks"]}, d["duration"]
