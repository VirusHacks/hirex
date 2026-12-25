"""Two-pass loudnorm of every film line (audio/vo/fast/<id>.wav) to -18 LUFS / -2 dBTP into the HyperFrames assets folder.
    python3 audio/tools/norm_vo.py            (from video-production/)"""
import concurrent.futures as cf, json, os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, f"{ROOT}/hyperframes-project/build")
from common import PLAN
OUT = f"{ROOT}/hyperframes-project/assets/audio/vo"
TARGET = "I=-18:TP=-2:LRA=7"


def norm(i):
    src = f"{ROOT}/audio/vo/fast/{i}.wav"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm={TARGET}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(re.findall(r"\{[^{}]+\}", r.stderr)[-1])
    af = (f"loudnorm={TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ar", "48000", "-ac", "1", f"{OUT}/{i}.wav"], check=True)
    return i, m["input_i"]


ids = [i for _, _, l in PLAN for i in l]
with cf.ThreadPoolExecutor(6) as ex:
    res = list(ex.map(norm, ids))
print(len(res), "clips normalised; input loudness range", min(float(x[1]) for x in res), "to", max(float(x[1]) for x in res), "LUFS")
