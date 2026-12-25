"""Build the HireX film: writes index.html (root: scene hosts + audio) and compositions/s1..s9.html.
usage: python3 build/build.py"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import *
import scenes_v3 as V

BUILDERS = {"s1": V.s1, "s2": V.s2, "s3": V.s3, "s4": V.s4, "s5": V.s5, "s6": V.s6}


def adur(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True).stdout)


# music cues: (file, abs start, media in, abs end, volume, fade in, fade out)
# music cues: (file, abs start, media in, abs end, fade in, fade out). Pre-mixed into one bed at BED_LEVEL, then
# side-chain ducked by the narration: fuller in the gaps, about -9 dB under the voice.
MUSIC = [
    ("1-hook", 0.0, 0.0, SC["s2"][0] + 0.5, 0.6, 1.0),
    ("3-proof", SC["s2"][0], 0.0, SC["s2"][0] + 89.0, 0.8, 1.5),
    ("2-machine", SC["s2"][0] + 88.0, 0.0, SC["s4"][0] + 0.6, 1.2, 1.2),
    ("2-machine", SC["s4"][0], 40.0, SC["s6"][0] + 0.6, 0.8, 1.2),
    ("4-close", SC["s6"][0], 0.0, TOTAL, 0.8, 2.2),
]
BED_LEVEL = 0.34


def make_bed():
    """One stereo music bed for the whole film, ducked under the voice (ffmpeg sidechaincompress)."""
    mdir, vdir = os.path.join(ROOT, "assets", "audio", "music"), os.path.join(ROOT, "assets", "audio", "vo")
    inputs, parts, labels = [], [], []
    for i, (name, t, m0, t1, fi, fo) in enumerate(MUSIC):
        f = os.path.join(mdir, f"{name}.wav")
        d = min(t1 - t, adur(f) - m0)
        inputs += ["-i", f]
        parts.append(f"[{i}:a]atrim={m0:.3f}:{m0 + d:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fi},afade=t=out:st={max(0, d - fo):.3f}:d={fo},"
                     f"aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(t * 1000)}|{int(t * 1000)}[m{i}]")
        labels.append(f"[m{i}]")
    n = len(MUSIC)
    vo_labels = []
    voiced = [(vid, t) for vid, t in VO.items() if os.path.exists(os.path.join(vdir, f"{vid}.wav"))]
    for j, (vid, t) in enumerate(voiced):
        inputs += ["-i", os.path.join(vdir, f"{vid}.wav")]
        parts.append(f"[{n + j}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(t * 1000)}|{int(t * 1000)}[v{j}]")
        vo_labels.append(f"[v{j}]")
    parts.append(f"{''.join(labels)}amix=inputs={n}:normalize=0,volume={BED_LEVEL},apad=whole_dur={TOTAL:.3f}[bed]")
    parts.append(f"{''.join(vo_labels)}amix=inputs={len(vo_labels)}:normalize=0,apad=whole_dur={TOTAL:.3f}[vo]")
    parts.append("[bed][vo]sidechaincompress=threshold=0.015:ratio=9:attack=25:release=450:knee=4[out]")
    out = os.path.join(mdir, "bed_v3.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(parts), "-map", "[out]",
                    "-t", f"{TOTAL:.3f}", "-ar", "48000", out], check=True)
    return out


SFX = [
    ("whoosh-short", SC["s1"][0] + at("h2") - 0.1, 0.18), ("pop", at("h4", "plain") + 0.1, 0.2),
    ("whoosh", SC["s2"][0] + 0.05, 0.2),
    ("whoosh-short", SC["s3"][0] + 0.05, 0.2), ("whoosh-short", SC["s4"][0] + 0.05, 0.2),
    ("pop", at("b2", "13") - 0.2, 0.22), ("whoosh-short", SC["s5"][0] + 0.05, 0.2),
    ("whoosh-short", SC["s6"][0] + 0.05, 0.2), ("impact-bass-1", at("z2", "HireX") + 0.05, 0.3),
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
        if not os.path.exists(os.path.join(ROOT, "assets", "audio", "vo", f"{vid}.wav")):
            print("voice pending (skipped):", vid); continue
        aud.append(f'      <audio id="vo-{vid}" class="clip" src="assets/audio/vo/{vid}.wav" data-start="{t:.3f}" '
                   f'data-duration="{DUR[vid]:.3f}" data-track-index="4" data-volume="1"></audio>')
    make_bed()
    aud.append(f'      <audio id="mu-bed" class="clip" src="assets/audio/music/bed_v3.wav" data-start="0" '
               f'data-duration="{TOTAL:.3f}" data-track-index="6" data-volume="1"></audio>')
    sdir = os.path.join(ROOT, "assets", "audio", "sfx")
    for i, (name, t, vol) in enumerate(SFX):
        aud.append(f'      <audio id="fx-{i}" class="clip" src="assets/audio/sfx/{name}.mp3" data-start="{max(0, t - 0.02):.3f}" '
                   f'data-duration="{adur(os.path.join(sdir, name + ".mp3")):.3f}" data-track-index="{7 + i % 2}" data-volume="{vol}"></audio>')
    index = f"""<!doctype html>
<html lang="en" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>HireX: evidence-based hiring</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <script src="assets/vendor/three.min.js"></script>
    <script src="assets/arch3d.js"></script>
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
