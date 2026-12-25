"""Build the HireX film: writes index.html (root: scene hosts + audio) and compositions/s1..s9.html.
usage: python3 build/build.py"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import scenes_a, scenes_b, scenes_c

BUILDERS = {"s1": scenes_a.s1, "s2": scenes_a.s2, "s3": scenes_a.s3, "s4": scenes_b.s4, "s5": scenes_c.s5,
            "s6": scenes_c.s6, "s7": scenes_c.s7, "s8": scenes_c.s8, "s9": scenes_c.s9}


def adur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout)


# music cues: (file, abs start, media in, abs end, volume, fade in, fade out)
MUSIC = [
    ("1-hook", 0.0, 0.0, SC["s3"][0] + 0.4, 0.16, 0.6, 1.2),
    ("2-machine", SC["s3"][0], 0.0, SC["s5"][0] + 0.6, 0.15, 0.8, 1.2),
    ("3-proof", SC["s5"][0], 0.0, SC["s8"][0] + 0.8, 0.14, 1.0, 1.5),
    ("4-close", SC["s8"][0], 0.0, TOTAL, 0.2, 1.2, 2.5),
]
# sound effects: (file, abs time of the visual hit, volume)
SFX = [
    ("key-press", at("s1c") + 0.1, 0.22), ("key-press", at("s1c") + 0.35, 0.2),
    ("pop", at("s2b", "ninety-five") + 0.05, 0.25),
    ("pop", at("s2b", "all three") + 0.15, 0.2), ("pop", at("s2b", "all three") + 0.4, 0.2),
    ("whoosh-short", SC["s3"][0] + 0.05, 0.25),
    ("whoosh", SC["s4"][0] + 0.05, 0.22),
    ("whoosh-short", at("s4c") - 0.15, 0.2), ("whoosh", at("s4e") - 0.2, 0.2), ("whoosh-short", at("s4g") - 0.15, 0.2),
    ("pop", at("s4f", "drop") + 0.15, 0.22), ("pop", at("s4g", "verified") + 1.0, 0.25),
    ("click", SC["s5"][0] + 1.3, 0.35),
    ("pop", at("s6d", "Code scores") + 0.1, 0.25),
    ("whoosh-short", SC["s9"][0] + 0.05, 0.22),
    ("impact-bass-1", end("s9a") + 0.35, 0.35),
]


def main():
    os.makedirs(os.path.join(ROOT, "compositions"), exist_ok=True)
    for k, fn in BUILDERS.items():
        open(os.path.join(ROOT, "compositions", f"{k}.html"), "w").write(fn())
    hosts = "\n".join(
        f'      <div id="{k}" data-composition-id="{k}" data-composition-src="compositions/{k}.html" data-start="{a:.3f}" '
        f'data-duration="{b - a:.3f}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>'
        for k, a, b in SCENES)
    aud = []
    for vid, t in VO.items():
        aud.append(f'      <audio id="vo-{vid}" class="clip" src="assets/audio/vo/{vid}.wav" data-start="{t:.3f}" '
                   f'data-duration="{DUR[vid]:.3f}" data-track-index="4" data-volume="1"></audio>')
    mus_dir = os.path.join(ROOT, "assets", "audio", "music")
    for mi, (name, t, m0, t1, vol, fi, fo) in enumerate(MUSIC):
        f = os.path.join(mus_dir, f"{name}.wav")
        if not os.path.exists(f):
            print("music missing (skipped):", name); continue
        d = min(t1 - t, adur(f) - m0)
        aud.append(f'      <audio id="mu-{mi}" class="clip" src="assets/audio/music/{name}.wav" data-start="{t:.3f}" '
                   f'data-media-start="{m0:.3f}" data-duration="{d:.3f}" data-track-index="{6 if mi % 2 == 0 else 9}" '
                   f'data-volume="{vol}" data-fade-in="{fi}" data-fade-out="{fo}"></audio>')
    sdir = os.path.join(ROOT, "assets", "audio", "sfx")
    for i, (name, t, vol) in enumerate(SFX):
        aud.append(f'      <audio id="fx-{i}" class="clip" src="assets/audio/sfx/{name}.mp3" data-start="{max(0, t - 0.02):.3f}" '
                   f'data-duration="{adur(os.path.join(sdir, name + ".mp3")):.3f}" data-track-index="{7 + i % 2}" data-volume="{vol}"></audio>')
    index = f"""<!doctype html>
<html lang="en" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>HireX: same résumé, same model, different system</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: {WHITE}; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      #bg {{ position: absolute; inset: 0; background: {WHITE}; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL:.3f}" data-width="1920" data-height="1080">
      <div id="bg"></div>
{hosts}
{chr(10).join(aud)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    open(os.path.join(ROOT, "index.html"), "w").write(index)
    print("built", len(BUILDERS), "scenes,", len(aud), "audio clips; total", TOTAL, "s")


if __name__ == "__main__":
    main()
