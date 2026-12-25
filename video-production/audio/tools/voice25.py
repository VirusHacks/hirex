"""Voice every script line with Gemini 2.5 Flash TTS (voice Achird), verify each take against the script with a local
Whisper transcript, regenerate takes that drop words, and trim any words the model adds after the script ends.

    python3 audio/tools/voice25.py [ids...]          (run from video-production/)

Same processing as make_vo.py: high-pass, silence trim, per-line tempo toward ~205 wpm (pitch kept), 48 kHz mono.
Writes audio/vo/fast/<id>.wav, audio/vo/durations.json, audio/vo/words.json and audio/vo/voice25_report.json."""
import base64, concurrent.futures as cf, difflib, json, os, re, subprocess, sys, tempfile, urllib.error, wave
sys.path.insert(0, os.path.dirname(__file__))
import gtts

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL = "gemini-2.5-flash-preview-tts"
cfg = json.load(open(f"{ROOT}/audio/tools/lines.json"))
only = set(sys.argv[1:])
TRIM = ("silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.02,areverse,"
        "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.06,areverse")
NUM = {"0": "zero", "2": "two", "12": "twelve", "13": "thirteen", "38": "thirtyeight", "72": "seventytwo", "75": "seventyfive",
       "95": "ninetyfive", "150": "ahundredandfifty", "34": "thirtyfour", "360": "threesixty"}


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)


def norm_words(text):
    t = re.sub(r"\b(higher|hire|hi|high) ?(x|ex)(?=[a-z])", r"hirex ", text.lower())
    t = re.sub(r"\b(higher|hire|high) (x|ex)\b", "hirex", t)
    t = t.replace("é", "e").replace("’", "'").replace("%", " percent").replace("-", " ")
    out = []
    for w in re.sub(r"[^a-z0-9' ]", " ", t).split():
        w = w.strip("'")
        out.append(NUM.get(w, w))
    joined = " ".join(out)
    for a, b in (("seventy two", "seventytwo"), ("seventy five", "seventyfive"), ("ninety five", "ninetyfive"), ("thirty eight", "thirtyeight"),
                 ("thirty four", "thirtyfour"), ("a hundred and fifty", "ahundredandfifty"), ("three sixty", "threesixty"),
                 ("hirex", "hx"), ("hire ex", "hx"), ("higher x", "hx"), ("hi rex", "hx"), ("high rex", "hx"), ("hire x", "hx"), ("hirx", "hx"), ("hiring x", "hx"),
                 ("resumes", "resume"), ("analyses", "analysis"), ("grok", "groq"), ("q drant", "qdrant"), ("quadrant", "qdrant"),
                 ("land graph", "langgraph"), ("lang graph", "langgraph"), ("pytest", "pytest"), ("pie test", "pytest")):
        joined = joined.replace(a, b)
    return joined.split()


def synth(text, style, out):
    body = {"contents": [{"parts": [{"text": f"{cfg['base_style']} {style}. Say exactly this, and nothing else: {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": cfg["voice"]}}}}}
    last = None
    for k in gtts.KEYS * 2:
        try:
            p = gtts.post(f"models/{MODEL}:generateContent", body, key=k, timeout=180)
            pcm = base64.b64decode(p["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            with wave.open(out, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            return
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
        except Exception as e:
            last = str(e)[:120]
    raise RuntimeError(last)


def transcribe(wav):
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([f"{ROOT}/hf.sh", "transcribe", wav, "--no-runtime-install", "--json", "-d", td],
                       capture_output=True, text=True, timeout=300)
        return json.load(open(f"{td}/transcript.json"))


def take(L, attempt):
    raw = f"{ROOT}/audio/vo/raw/{L['id']}.wav"; fast = f"{ROOT}/audio/vo/fast/{L['id']}.wav"
    synth(L["text"], L.get("style", ""), raw)
    words = len(L["text"].split())
    at = min(1.15, max(0.96, 205 * dur(raw) / (words * 60)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", f"highpass=f=70,{TRIM},atempo={at:.3f}",
                    "-ar", "48000", "-ac", "1", fast], check=True)
    w = transcribe(fast)
    got, want = norm_words(" ".join(x["text"] for x in w)), norm_words(L["text"])
    sm = difflib.SequenceMatcher(None, got, want)
    coverage = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(want))
    # extra words after the script's last word: trim the audio there
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    trimmed = False
    if blocks:
        last_got = blocks[-1].a + blocks[-1].size            # index in `got` just after the last matched word
        extra = len(got) - last_got
        if extra >= 2:
            # map normalised index back to transcript words (approximate: same order, cumulative)
            cut_word = w[min(len(w) - 1, max(0, last_got - 1 + (len(w) - len(got))))]
            cut = cut_word["end"] + 0.12
            tmp = fast + ".tmp.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", fast, "-t", f"{cut:.3f}", "-af",
                            f"afade=t=out:st={max(0, cut - 0.08):.3f}:d=0.08", tmp], check=True)
            os.replace(tmp, fast); trimmed = True
            w = transcribe(fast)
    return {"id": L["id"], "attempt": attempt, "coverage": round(coverage, 3), "trimmed": trimmed,
            "transcript": " ".join(x["text"] for x in w), "duration": round(dur(fast), 2), "words": w}


def voice(L):
    best = None
    for attempt in range(1, 4):
        try:
            r = take(L, attempt)
        except Exception as e:
            r = {"id": L["id"], "attempt": attempt, "coverage": 0, "error": str(e)[:160]}
        if best is None or r["coverage"] > best["coverage"]:
            best = r
            if r.get("coverage", 0) >= 0.97:
                break
        if r.get("coverage", 0) >= 0.97:
            break
    return best


if __name__ == "__main__":
    lines = [L for L in cfg["lines"] if not only or L["id"] in only]
    results = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for r in ex.map(voice, lines):
            results[r["id"]] = r
            flag = "ok " if r.get("coverage", 0) >= 0.9 else "!! "
            print(flag + r["id"], r.get("coverage"), "try", r.get("attempt"), "trim" if r.get("trimmed") else "", "|", r.get("transcript", r.get("error", ""))[:110], flush=True)
    dp, wp = f"{ROOT}/audio/vo/durations.json", f"{ROOT}/audio/vo/words.json"
    D = json.load(open(dp)) if os.path.exists(dp) else {}
    W = json.load(open(wp)) if os.path.exists(wp) else {}
    for i, r in results.items():
        if "duration" in r:
            D[i] = r["duration"]; W[i] = r["words"]
    json.dump(D, open(dp, "w"), indent=1); json.dump(W, open(wp, "w"), indent=0)
    json.dump({i: {k: v for k, v in r.items() if k != "words"} for i, r in results.items()},
              open(f"{ROOT}/audio/vo/voice25_report.json", "w"), indent=1, ensure_ascii=False)
    print("flagged:", [i for i, r in results.items() if r.get("coverage", 0) < 0.9])
