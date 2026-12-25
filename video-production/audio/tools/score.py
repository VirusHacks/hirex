# Original score for the HireX film (adapted from gen-ed/video-production/audio/tools/score.py): five cues generated locally with MusicGen-medium (CC BY-NC 4.0 weights),
# long cues built by continuing from the cue's own last 10 s for coherence. After ClearAir's tools/score.py.
import torch, numpy as np, soundfile as sf, json, time, sys, os
from transformers import AutoProcessor, MusicgenForConditionalGeneration
OUT = os.path.join(os.path.dirname(__file__), "..", "music")
NO = ", instrumental, no vocals, no choir, no drums solo, studio quality, clean modern mix"
CUES = {
 # name: (prompts per chunk, chunks, first-chunk seconds)
 "1-hook": (["sparse curious felt piano with a soft muted pulse and airy pad, slightly uneasy and searching, minimal, 84 bpm" + NO,
             "sparse felt piano and low soft pulse, quiet unease, restrained, 84 bpm" + NO], 2, 0),
 "2-machine": (["precise sophisticated tech underscore, clean arpeggiated synth sequence, subtle deep bass, glassy plucks, steady and focused, 96 bpm" + NO,
                "precise tech underscore, arpeggiated synth sequence building gently, soft kick pulse, focused and confident, 96 bpm" + NO], 3, 0),
 "3-proof": (["confident modern electronic progression, warm piano chords over a light steady pulse, clear and credible, product film, 96 bpm" + NO,
              "confident modern electronic, warm piano and soft pulse, steady momentum, 96 bpm" + NO], 4, 0),
 "4-close": (["warm hopeful piano resolution with soft strings swelling gently, sincere, ending on a sustained final chord, 80 bpm" + NO], 1, 28),
}
which = sys.argv[1:] or list(CUES)
dev = "mps" if torch.backends.mps.is_available() else "cpu"
proc = AutoProcessor.from_pretrained("facebook/musicgen-medium")
model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-medium", dtype=torch.float16, use_safetensors=False, low_cpu_mem_usage=True).to(dev)
sr = model.config.audio_encoder.sampling_rate
log = {}
for name in which:
    prompts, chunks, first_s = CUES[name]
    torch.manual_seed(20261223)
    song = np.zeros(0, np.float32); t = time.time()
    for i in range(chunks):
        p = prompts[min(i, len(prompts) - 1)]
        if i == 0:
            inp = proc(text=[p], padding=True, return_tensors="pt").to(dev)
            out = model.generate(**inp, do_sample=True, guidance_scale=3.5, max_new_tokens=int((first_s or 30) * 50))
            song = out[0, 0].float().cpu().numpy()
        else:
            ctx = song[-10 * sr:]
            inp = proc(audio=ctx, sampling_rate=sr, text=[p], padding=True, return_tensors="pt").to(dev)
            inp = {k: (v.half() if v.is_floating_point() else v) for k, v in inp.items()}
            out = model.generate(**inp, do_sample=True, guidance_scale=3.5, max_new_tokens=1000)
            song = np.concatenate([song, out[0, 0].float().cpu().numpy()[len(ctx):]])
        sf.write(f"{OUT}/{name}.wav", song, sr)
        print(name, i, round(len(song) / sr, 1), "s", round(time.time() - t), "s elapsed", flush=True)
    log[name] = {"prompts": prompts, "seconds": round(len(song) / sr, 1)}
json.dump({"model": "facebook/musicgen-medium (CC BY-NC 4.0 weights), generated locally", "seed": 20261223, "cues": log}, open(f"{OUT}/score-log.json", "w"), indent=1)
