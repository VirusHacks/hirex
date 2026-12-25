#!/usr/bin/env python3
"""Cut the README screenshots from the recorded HireX demo captures and the final film.

Run from the repo root:  python3 docs/readme/shots.py
Needs ffmpeg, Pillow, the capture clips in video-production/hyperframes-project/assets/clips (3200x1800, recorded
from the app running locally on 25 December 2026 with fictional demo data) and the film in video-production/output.

Each app shot names a clip, a recorded mark in that clip and an offset in seconds, plus an optional crop
(centre x, centre y, height as fractions of the frame; width follows the 16:10 aspect).
"""
import json
import os
import subprocess
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CLIPS = os.path.join(ROOT, "video-production", "hyperframes-project", "assets", "clips")
FILM = os.path.join(ROOT, "video-production", "output", "HIREX_FILM.mp4")
OUT = os.path.join(HERE, "shots")
WIDTH = 1600

APP = {
    # name:                  (clip,          mark,          dt,  crop or None)
    "01-ranked-list":        ("r1",          "list",        1.0, None),
    "02-jake-overview":      ("r1",          "overview",    2.0, None),
    "03-reliability-echo":   ("r1",          "reliability", 1.2, None),
    "04-echo-evidence":      ("r1",          "ev_writing",  0.8, None),
    "05-interview-questions": ("r1",         "clarify",     1.0, None),
    "06-assistant-cited":    ("r4",          "answered",    2.5, None),
    "07-paraphrase-credited": ("asha",       "r2",          0.8, None),
    "08-analytics":          ("r2",          "analytics",   1.0, None),
    "09-compare":            ("r2",          "compared",    1.0, None),
    "10-status-history":     ("r1",          "status",      1.0, None),
    "11-agent-trace":        ("rec",         "trace",       1.0, None),
    "12-remeasured":         ("remeasure_r", "recruiter",   1.2, None),
    "13-hidden-text":        ("dev",         "r5",          0.8, None),
    "c1-parsed":             ("cand1t",      "parsed",      1.2, None),
    "c2-matches-why":        ("cand1t",      "why",         1.0, None),
    "c3-check-banner":       ("cand1t",      "result",      1.5, None),
    "c4-check-verdicts":     ("cand1t",      "improve",     1.0, None),
    "c5-consent":            ("cand2t",      "consent",     0.6, None),
    "c6-applications":       ("cand2t",      "applications", 1.0, None),
    "c7-resume-replaced":    ("remeasure",   "notice",      0.6, None),
}

FILM_FRAMES = {          # name: seconds into the final film (3:56 cut)
    "film-hook": 18.5,
    "film-ai-vs-ai": 22.5,
    "film-bias": 175.0,
    "film-architecture": 219.8,
    "film-scale": 211.5,
    "film-api": 225.5,
    "film-close": 234.5,
}


def grab(src, t, dst_png):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", dst_png], check=True)


def save(img, name, width=WIDTH):
    img = img.convert("RGB")
    img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    img.save(os.path.join(OUT, f"{name}.jpg"), quality=86, optimize=True, progressive=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        for name, (clip, mark, dt, crop) in APP.items():
            meta = json.load(open(os.path.join(CLIPS, f"{clip}.marks.json")))
            t = min({m["name"]: m["t"] for m in meta["marks"]}[mark] + dt, meta["duration"] - 0.2)
            png = os.path.join(td, f"{name}.png")
            grab(os.path.join(CLIPS, f"{clip}.mp4"), t, png)
            img = Image.open(png)
            if crop:
                cx, cy, h = crop
                H = img.height * h; W = H * 1.6
                x0 = max(0, min(img.width - W, img.width * cx - W / 2)); y0 = max(0, min(img.height - H, img.height * cy - H / 2))
                img = img.crop((round(x0), round(y0), round(x0 + W), round(y0 + H)))
            save(img, name)
        for name, t in FILM_FRAMES.items():
            png = os.path.join(td, f"{name}.png")
            grab(FILM, t, png)
            save(Image.open(png), name, width=1920)
    print("wrote", len(APP) + len(FILM_FRAMES), "images to", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
