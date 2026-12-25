"""Voice every script line locally with Kokoro-82M (voice am_michael, chosen by a blind listening comparison against the
previous narrator), verify each take with a local Whisper transcript, and write the same outputs as make_vo.py.

    HYPERFRAMES_PYTHON=<venv with kokoro-onnx> python3 audio/tools/voice_kokoro.py [ids...]   (from video-production/)

TTS-only spellings fix pronunciation (HireX → "Hire X", Qdrant → "quadrant", …); on-screen text is unchanged."""
import concurrent.futures as cf, difflib, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from voice25 import norm_words, transcribe, dur, TRIM   # shared helpers (no TTS calls at import time)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VOICE, SPEED = "am_michael", 1.22
cfg = json.load(open(f"{ROOT}/audio/tools/lines.json"))
only = set(sys.argv[1:])
SAY = [("HireX's", "Hire X's"), ("HireX", "Hire X"), ("Qdrant", "quadrant"), ("pytest", "pie-test"), ("AIF360", "A.I.F. three sixty"),
       ("FastAPI", "Fast A.P.I."), ("REST API", "REST A.P.I."), ("ATS", "A.T.S."), ("MongoDB", "Mongo D.B."), ("LangGraph", "Lang-Graph"),
       ("Groq", "grok"), ("OpenRouter", "Open Router"), ("résumés", "resumays"), ("résumé", "resumay"), ("Next.js", "Next J.S."),
       ("IBM's", "I.B.M.'s"), ("idempotent", "eye-dem-potent")]


def spoken(text):
    t = text
    for a, b in SAY:
        t = t.replace(a, b)
    return re.sub(r"\bAI\b", "A.I.", t)


def voice(L):
    raw = f"{ROOT}/audio/vo/raw/{L['id']}.wav"; fast = f"{ROOT}/audio/vo/fast/{L['id']}.wav"
    if os.path.exists(raw):
        os.remove(raw)                 # never reuse a stale take if synthesis fails
    r = subprocess.run([f"{ROOT}/hf.sh", "tts", L.get("say") or spoken(L["text"]), "-v", VOICE, "-s", str(SPEED), "-o", raw, "--json"],
                       capture_output=True, text=True, timeout=600)
    if not os.path.exists(raw):
        return {"id": L["id"], "coverage": 0, "error": (r.stdout + r.stderr)[-200:]}
    words = len(L["text"].split())
    at = min(1.08, max(0.96, 205 * dur(raw) / (words * 60)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", f"highpass=f=70,{TRIM},atempo={at:.3f}",
                    "-ar", "48000", "-ac", "1", fast], check=True)
    w = transcribe(fast)
    got, want = norm_words(" ".join(x["text"] for x in w)), norm_words(L["text"])
    sm = difflib.SequenceMatcher(None, got, want)
    cov = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(want))
    return {"id": L["id"], "coverage": round(cov, 3), "transcript": " ".join(x["text"] for x in w),
            "duration": round(dur(fast), 2), "wpm": round(words / dur(fast) * 60), "words": w}


if __name__ == "__main__":
    lines = [L for L in cfg["lines"] if not only or L["id"] in only]
    results = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(voice, lines):
            results[r["id"]] = r
            print(("ok " if r.get("coverage", 0) >= 0.9 else "!! ") + r["id"], r.get("coverage"), r.get("wpm"), "wpm |",
                  r.get("transcript", r.get("error", ""))[:110], flush=True)
    dp, wp = f"{ROOT}/audio/vo/durations.json", f"{ROOT}/audio/vo/words.json"
    D = json.load(open(dp)) if os.path.exists(dp) else {}
    W = json.load(open(wp)) if os.path.exists(wp) else {}
    for i, r in results.items():
        if "duration" in r:
            D[i] = r["duration"]; W[i] = r["words"]
    json.dump(D, open(dp, "w"), indent=1); json.dump(W, open(wp, "w"), indent=0)
    json.dump({i: {k: v for k, v in r.items() if k != "words"} for i, r in results.items()},
              open(f"{ROOT}/audio/vo/kokoro_report.json", "w"), indent=1, ensure_ascii=False)
    print("flagged:", [i for i, r in results.items() if r.get("coverage", 0) < 0.9])
