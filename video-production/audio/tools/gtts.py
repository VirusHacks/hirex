"""Gemini 3.8 Flash TTS (Interactions API) client with key rotation. Keys from ../../backend/.env (HireX); never printed. Adapted from gen-ed/video-production/audio/tools/gtts.py.
usage (module): synth(text, voice, style, out_wav)"""
import json, os, base64, urllib.request, itertools, time, threading
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
_env = dict(l.strip().split("=", 1) for l in open(os.path.join(ROOT, "..", "backend", ".env")) if "=" in l and not l.startswith("#"))
KEYS = [k.strip() for k in _env["GEMINI_API_KEYS"].split(",") if k.strip()]
_cyc = itertools.cycle(KEYS); _lk = threading.Lock()
def _key():
    with _lk: return next(_cyc)
def post(path, body, key=None, timeout=420):
    r = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/{path}", data=json.dumps(body).encode(),
                               headers={"Content-Type": "application/json", "x-goog-api-key": key or _key()})
    with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read())
def synth(text, voice, style, out, model="gemini-3.8-flash-tts"):
    content = {"type": "text", "text": text}
    if style: content["annotations"] = [{"type": "speech_metadata", "style": style}]
    body = {"model": model, "input": [{"type": "user_input", "content": [content]}],
            "response_format": {"type": "audio", "mime_type": "audio/wav"},
            "generation_config": {"speech_config": [{"voice": voice}]}, "store": False}
    last = None
    for attempt in range(len(KEYS) * 2):
        try:
            p = post("interactions", body)
            aud = [c for s in p.get("steps", []) if s.get("type") == "model_output" for c in s.get("content", []) if c.get("type") == "audio"]
            open(out, "wb").write(base64.b64decode(aud[0]["data"])); return out
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.read()[:160]!r}"; time.sleep(1 + attempt)
        except Exception as e:
            last = str(e)[:160]; time.sleep(1 + attempt)
    raise RuntimeError(last)
def ask_audio(prompt, wavs, model="gemini-3.8-flash"):
    parts = [{"text": prompt}]
    for name, w in wavs:
        parts += [{"text": f"Clip {name}:"}, {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(open(w, "rb").read()).decode()}}]
    p = post(f"models/{model}:generateContent", {"contents": [{"role": "user", "parts": parts}]})
    return "".join(x.get("text", "") for x in p["candidates"][0]["content"]["parts"])
