# frames.json (CDP screencast, epoch timestamps) -> constant-30fps H.264 at native 3200x1800 (for punch-ins).
# usage: python assemble.py <take_dir> <out.mp4>
import json, sys, subprocess, os
take, out = sys.argv[1], sys.argv[2]
d = json.load(open(f"{take}/frames/frames.json")); t0 = d["t0"]; end = d["end"] - t0
fr = sorted(d["frames"], key=lambda x: x["t"])
lst = f"{take}/concat.txt"
with open(lst, "w") as f:
    prev_t, prev_f = 0.0, fr[0]["f"]
    for x in fr:
        t = x["t"] - t0
        if t <= prev_t: prev_f = x["f"]; continue
        f.write(f"file '{os.path.abspath(prev_f)}'\nduration {t - prev_t:.4f}\n"); prev_t, prev_f = t, x["f"]
    f.write(f"file '{os.path.abspath(prev_f)}'\nduration {max(0.04, end - prev_t):.4f}\nfile '{os.path.abspath(prev_f)}'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
  "-vf", "fps=30,scale=3200:1800:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
  "-g", "30", "-movflags", "+faststart", "-r", "30", out], check=True)
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
json.dump({"marks": d.get("marks", []), "duration": float(dur)}, open(out.replace(".mp4", ".marks.json"), "w"), indent=1)
print(os.path.basename(out), dur, [(m["name"], m["t"]) for m in d.get("marks", [])])
