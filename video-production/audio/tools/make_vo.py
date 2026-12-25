"""Generate narration per line (Gemini TTS), trim, speed up (atempo, pitch kept), write durations.
usage: python make_vo.py [ids...]   (env TARGET_WPM default 205: per-line atempo = target / raw pace, clamped 0.96-1.15)"""
import json, os, sys, subprocess, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__)); from gtts import synth
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
cfg = json.load(open(f"{ROOT}/audio/tools/lines.json")); only = set(sys.argv[1:])
TARGET = float(os.environ.get("TARGET_WPM", "205"))
def dur(p): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
def go(L):
    raw = f"{ROOT}/audio/vo/raw/{L['id']}.wav"; fast = f"{ROOT}/audio/vo/fast/{L['id']}.wav"
    if not os.path.exists(raw) or L['id'] in only:
        synth(L["text"], L.get("voice", cfg["voice"]), cfg["base_style"] + " " + L.get("style", ""), raw)
    words = len(L["text"].split())
    at = min(1.15, max(0.96, TARGET * dur(raw) / (words * 60)))
    trim = "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.06,areverse"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",raw,"-af",f"highpass=f=70,{trim},atempo={at:.3f}","-ar","48000","-ac","1",fast],check=True)
    return L["id"], round(dur(raw),2), round(dur(fast),2), len(L["text"].split())
todo = [L for L in cfg["lines"] if not only or L["id"] in only]
res = {}
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(go, todo): res[r[0]] = r; print(*r, f"{r[3]/r[2]*60:.0f} wpm")
dp = f"{ROOT}/audio/vo/durations.json"; d = json.load(open(dp)) if os.path.exists(dp) else {}
d.update({k: v[2] for k, v in res.items()}); json.dump(d, open(dp, "w"), indent=1)
print("total speech", round(sum(d.values()),1), "s; words", sum(len(L['text'].split()) for L in cfg['lines']))
