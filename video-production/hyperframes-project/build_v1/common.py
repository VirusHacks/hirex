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

# ---- narration order and the gap AFTER each line (seconds). Chapter turns breathe longer. ----
ORDER = [
    ("s1a", 0.55), ("s1b", 0.45), ("s1c", 0.95),
    ("s2a", 0.5), ("s2b", 0.75), ("s2c", 1.5),
    ("s3a", 1.3),
    ("s4a", 0.6), ("s4b", 0.55), ("s4c", 0.6), ("s4d", 0.5), ("s4e", 0.65), ("s4f", 0.75), ("s4g", 1.6),
    ("s5a", 1.4), ("s5b", 0.8), ("s5c", 1.3),
    ("s6a", 0.6), ("s6b", 0.85), ("s6c", 0.85), ("s6d", 1.6),
    ("s7a", 0.6), ("s7b", 0.6), ("s7c", 1.1),
    ("s8a", 1.1),
    ("s9a", 3.2),
]
FIRST = 0.6
VO = {}
_t = FIRST
for _id, _gap in ORDER:
    VO[_id] = round(_t, 3)
    _t += DUR[_id] + _gap
TOTAL = round(_t, 3)


def at(line, frag=None, k=0.0):
    """Absolute time a word fragment is spoken in a VO line (character-offset estimate), plus k seconds."""
    t0, d, text = VO[line], DUR[line], LINES[line]
    if frag is None:
        return round(t0 + k, 3)
    i = text.lower().find(frag.lower())
    assert i >= 0, (line, frag)
    return round(t0 + d * (i / max(1, len(text))) + k, 3)


def end(line, k=0.0):
    return round(VO[line] + DUR[line] + k, 3)


# ---- scene slots: each starts slightly before its first line ----
def _slots():
    s = [("s1", 0.0, None), ("s2", at("s2a", k=-0.45), None), ("s3", at("s3a", k=-0.5), None),
         ("s4", at("s4a", k=-0.45), None), ("s5", at("s5a", k=-0.5), None), ("s6", at("s6a", k=-0.5), None),
         ("s7", at("s7a", k=-0.5), None), ("s8", at("s8a", k=-0.5), None), ("s9", at("s9a", k=-0.6), None)]
    return [(k, a, (s[i + 1][1] if i + 1 < len(s) else TOTAL)) for i, (k, a, _) in enumerate(s)]


SCENES = _slots()
SC = {k: (a, b) for k, a, b in SCENES}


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
