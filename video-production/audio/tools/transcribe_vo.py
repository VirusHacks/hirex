"""Transcribe each voice line locally (HyperFrames whisper, small.en), diff against the script, and save word
timestamps to audio/vo/words.json for exact on-screen sync. usage: python3 audio/tools/transcribe_vo.py [ids...]"""
import difflib, json, os, re, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
cfg = json.load(open(f"{ROOT}/audio/tools/lines.json")); only = set(sys.argv[1:])
wp = f"{ROOT}/audio/vo/words.json"; words = json.load(open(wp)) if os.path.exists(wp) else {}
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("é", "e").replace("’", "'").replace("-", " ")).split()
bad = []
for L in cfg["lines"]:
    if only and L["id"] not in only:
        continue
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([f"{ROOT}/hf.sh", "transcribe", f"{ROOT}/audio/vo/fast/{L['id']}.wav", "--no-runtime-install", "--json", "-d", td],
                       capture_output=True, text=True, timeout=300)
        w = json.load(open(f"{td}/transcript.json"))
    words[L["id"]] = w
    got, want = norm(" ".join(x["text"] for x in w)), norm(L["text"])
    ratio = difflib.SequenceMatcher(None, got, want).ratio()
    missing = [x for x in want if x not in got]
    flag = ratio < 0.9 or len(missing) > 1
    if flag: bad.append(L["id"])
    print(("!! " if flag else "ok ") + L["id"], round(ratio, 2), "missing:", missing[:6], "|", " ".join(x["text"] for x in w)[:110])
json.dump(words, open(wp, "w"), indent=0)
print("flagged:", bad)
