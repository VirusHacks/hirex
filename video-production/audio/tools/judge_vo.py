"""Gemini listens to each voice line and reports problems (we cannot hear the audio ourselves)."""
import json, os, sys, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__)); import base64, urllib.error, gtts
def ask_audio(prompt, wavs):
    parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(open(w, "rb").read()).decode()}} for _, w in wavs]
    last = None
    for model in ("gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash"):
        for key in gtts.KEYS:
            try:
                p = gtts.post(f"models/{model}:generateContent", {"contents": [{"role": "user", "parts": parts}]}, key=key, timeout=120)
                return "".join(x.get("text", "") for x in p["candidates"][0]["content"]["parts"])
            except urllib.error.HTTPError as e:
                last = f"{model} HTTP {e.code}"
            except Exception as e:
                last = str(e)[:80]
    raise RuntimeError(last)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
cfg = json.load(open(f"{ROOT}/audio/tools/lines.json"))
Q = ("You are a strict voice director. Listen to the clip and compare it with the intended script: \"{t}\". Report in ONE line of JSON: "
     '{{"id":"{i}","words_match":true/false,"mispronounced":[...],"pace":"rushed|good|slow","monotone":true/false,"natural":1-10,"note":"..."}}. '
     "Check carefully: 'HireX' must sound like 'hire-ex'; 'PCI DSS' as letters; 'LangGraph'; 'AIF360' as A-I-F three-sixty; 'Groq' like 'grok'; résumé.")
def go(L):
    try: return ask_audio(Q.format(t=L["text"], i=L["id"]), [(L["id"], f"{ROOT}/audio/vo/fast/{L['id']}.wav")]).strip().strip("`").replace("json\n","")
    except Exception as e: return f'{{"id":"{L["id"]}","error":"{str(e)[:80]}"}}'
only = set(sys.argv[1:])
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(go, [L for L in cfg["lines"] if not only or L["id"] in only]): print(r)
