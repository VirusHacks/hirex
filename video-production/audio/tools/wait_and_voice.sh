#!/bin/zsh
# Waits for the Gemini 3.8 TTS daily quota, then voices the pending lines with the main model and verifies them.
cd "${0:A:h}"
IDS=(gh g1 g2 g3 g4 g5 g6 g7 g8 g9 g10 g11 ar1 ar2 ar3 ar4 r13 a4)
PY=../../../backend/.venv/bin/python
for attempt in $(seq 1 40); do
  if $PY - <<'PYEOF'
import gtts, urllib.error, sys
for k in gtts.KEYS:
    try:
        gtts.post("interactions", {"model": "gemini-3.8-flash-tts", "input": [{"type": "user_input", "content": [{"type": "text", "text": "Ready."}]}],
                  "response_format": {"type": "audio", "mime_type": "audio/wav"}, "generation_config": {"speech_config": [{"voice": "Achird"}]}, "store": False}, key=k, timeout=60)
        sys.exit(0)
    except urllib.error.HTTPError:
        pass
sys.exit(1)
PYEOF
  then echo "quota available at $(date +%H:%M)"; break; fi
  echo "quota not yet available at $(date +%H:%M); waiting"; sleep 300
done
for i in r13 a4; do rm -f ../vo/raw/$i.wav; done
$PY make_vo.py $IDS
cd ../.. && python3 audio/tools/transcribe_vo.py $IDS
echo "VOICE_DONE $(date +%H:%M)"
