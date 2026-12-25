# HireX film v3: startup pitch (delivery note)

**File:** `output/HIREX_FILM.mp4`. 1920×1080, 30 fps, **3:56**, H.264 + AAC 48 kHz.
- The Kokoro-voiced cut is kept as `output/HIREX_FILM_kokoro.mp4`.
- Earlier cuts are kept as `output/HIREX_FILM_v1.mp4` (the harness story) and `output/HIREX_FILM_v2.mp4` (the first walkthrough).
- Builds are in `hyperframes-project/build_v1/` and git history.

**Rebuild:**
```
cd hyperframes-project && python3 build/build.py && ../hf.sh render -q delivery --video-frame-format png -o renders/final_raw_v3.mp4
cd .. && ./finalize.sh hyperframes-project/renders/final_raw_v3.mp4
```

## Structure
1. **Hook (0:00–0:27):** Jake's real résumé (the "Jake's Resume" template sample, MIT) is tailored by a real AI model, using the prompt people actually type.
   - The AI added keywords and **invented work**.
   - ATS-style keyword match: 29% → 53%. One plain AI call: 75 → 95.
   - Then "AI versus AI" and the HireX title.
   - Sources: `tools/tailor_resume.py`, `data/tailored_scores.json`.
2. **Recruiter (0:27–2:04):**
   - the ranked list;
   - Jake's application (his score did rise, and we say no screener can prove a claim false);
   - the **job-ad echo** flag (4 lines; 2.1% of 799 real résumés reach 2+);
   - evidence notes and "Clarify in Interview", then the assistant naming the lines to verify;
   - Asha's paraphrase credited, and "listed only" on a skills-list claim;
   - semantic talent search across every résumé, and a side-by-side comparison;
   - notes and status history;
   - re-scoring: Jake re-uploads his honest résumé, a Kafka worker re-analyses it, and the recruiter sees 72.0 with the flags gone.
3. **Candidate (2:04–2:43):** upload, then parse, then matches with "why", then **Check my résumé** on the tailored version, which warns about the copied lines. Then apply with consent, then track.
4. **Bias (2:43–2:55):** an AIF360 name and background swap. 0% of HireX decisions changed, against 13% for a naive text scorer.
5. **Architecture and scale (2:55–3:40):** a 3D tier stack (gen-ed's Arch3D engine, credited in `assets/arch3d.js`).
   - ① apps (real HireX screenshots) · ② Next.js, tenant check, FastAPI, parser, MongoDB, Qdrant · ③ Kafka, the worker group, LangGraph agents, verifier, fixed formula · ④ Gemini / Groq / OpenRouter and the cache.
   - One request travels the real call paths; labels appear as the voice names each part. Numbered step captions, a live worker-log panel, and the measured throughput card (12 analyses: 1 worker 150.5 s, 3 workers 38.2 s).
   - Closing note: "EVERY BLOCK IS IN THIS REPO · LINES = REAL CALL PATHS".
6. **Close:** "Plug it into your stack" with the four real `/v1` endpoints, the three audiences, then the closing lines and the mark.

## Built for this film (real, tested)
- **Kafka job queue:**
  - files: `hirex/queue.py`, `hirex/worker.py`, `docker-compose.yml`, and the API dispatch, fallback and restart recovery;
  - tests: `tests/test_queue.py`, which includes a real round trip;
  - benchmark: `eval/run_queue_benchmark.py`.
- **Job-ad echo flag:**
  - code: `evidence.jd_echo`, plus the analysis output, clarifications, reliability note, recruiter UI, candidate check and assistant context;
  - calibration: `eval/run_jd_echo.py`;
  - unit test in `tests/test_evidence.py`.
- **Cache key now uses `prompt_version`**, so the 2.3 post-processing didn't change any model verdicts (Jake 72.0, Dev 77.0 and Asha 88.7 are unchanged).
- **Backend tests:** 54 passing.

## Measured
- `hyperframes check`: 0 errors; no narration gap over 2 s anywhere (the build fails if two lines overlap and reports any gap).
- `finalize.sh`: −15.0 LUFS, LRA 2.2 LU, peak −1.1 dBFS; no black frames; no silences over 2.5 s; decodes cleanly.
- **Audio levels:** voice clips two-pass normalised to −18 LUFS (`audio/tools/norm_vo.py`); music is one pre-mixed bed, side-chain ducked by the narration.
- **Voice:** Gemini 3.8 Flash TTS, voice Achird (the original narrator), ~205 wpm. The 29 original lines are the earlier takes; the 16 lines added this round were voiced with the same model and voice. Every line was transcribed (Whisper) and diffed against the script.
- **Sync:** footage is cut against the planned timeline, then warped onto the voiced one (`common.warp`), so the picture follows the real takes. Spot-checked at the start of 17 lines.

## Honest caveats
- **Voice history:** a full Kokoro cut was made while the Gemini quota was exhausted (kept as `output/HIREX_FILM_kokoro.mp4`, voice files in `audio/vo_kokoro/`); the Gemini voice was preferred and restored.
  - Two lines in this cut came from Gemini 2.5 Flash TTS (same voice) on the earlier quota day: r13 and a4 (a4's invented extra sentence was cut by word timestamps).
  - g8 was reworded slightly ("cites the résumé lines behind it") because two takes slurred "lines".
- **The throughput speed-up (3.9×) exceeds 3×** partly because model responses were faster during the 3-worker run (median 7.8 s vs 11.5 s per analysis). The film states only the two wall times.
- **The echo flag is calibrated on a modest sample** (799 real pairs, 36 demo résumés). It is a prompt to ask, not proof.
- **No person has listened to the final mix yet**, only the automated check.

## Weakest spots
- Some architecture label sub-lines and the log panel are 23–24 px: readable on a laptop, small on a phone.
- The app's own narrow layouts leave margins; zoom-ins mitigate this.
