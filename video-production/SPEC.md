# SPEC: "Same résumé, same model, different system"

GOAL: a technical judge leaves believing HireX is a *system* (code that cites, verifies and scores around a model),
not a chatbot, and remembers "the model judges, code scores".
OUTPUT: HyperFrames, 1920×1080, 30 fps, H.264 + AAC 48 kHz, finalized to −15 LUFS / −1.5 dBTP (gen-ed finalize).
TIME: about 195 s × 30 = about 5850 frames. The voice is the clock (26 lines, 158 s of speech). Gaps between lines
0.35–1.0 s, longer (1.2–1.6 s) only at the three chapter turns (after s2c, after s4g, after s6d). Music beds sit under
the voice at 0.12–0.16 volume and rise to 0.5 for the gaps at chapter turns.

LOOK: the product's own medium. HireX is a white app with near-black ink and status colours, so the film is too.
- Ground: #FFFFFF for product and diagram worlds; #F4F4F2 (warm grey, 0 grain) for the résumé "desk" world;
  #111111 full-bleed only for the two type beats (s3a reframe, s9a close).
- Ink: #141414 (oklch 0.145), secondary #6B6B6B, hairlines #E5E5E5, 1.5 px.
- Status colours, taken from the app's Tailwind classes:
  - demonstrated: #15803D on #DCFCE7
  - related: #2563EB on #DBEAFE
  - listed only: #B45309 on #FEF3C7
  - not found: #6B6B6B on #F4F4F4
  - false credit (plain AI): #DC2626
- Accent: the green #15803D is rationed to verified evidence, the payoff score and the final word "evidence".
- Type: Inter, 600/700 display at 64–96 px with −2% tracking; body Inter 500 at 30–36 px; excerpt IDs and quotes in
  JetBrains Mono 500 at 26–30 px. Nothing smaller than 28 px.
- Depth: cards on white get one shadow, 0 8px 24px rgba(0,0,0,0.08), radius 10 px (the app's --radius 0.625rem).
  No vignette, no grain, no glow.

OBJECTS:
- Dev's résumé is the real rendered PDF page (`backend/demo/resumes/dev.pdf`, rasterised at 2×) on the warm-grey desk.
  The hidden line is revealed at its true word boxes (pdfplumber), as a text-selection highlight would reveal it.
- An excerpt is a numbered chip (`E8`) with the excerpt text beside it, in the same mono and the same chip shape the
  app uses for evidence.
- A requirement row is `R5 · Production observability` with a status pill, as on the app's applicant page.
- The score is the app's score ring (number in the middle), not a gauge.
- The specialists are five small cards in the graph: three marked "model" (a solid dot) and two marked "code" (a
  square), so "three use the model, two are code" reads without a legend.

MOTION:
- Enter `expo.out` 0.5–0.7 s; camera moves `power2.inOut` 0.8–1.2 s; exits `power3.in` 0.25–0.35 s (40% of the
  entrance).
- Stagger rows 60 ms, chips 40 ms. One hero move per shot; secondary moves start 120–180 ms later at 60% travel.
- Type beats: per-word blur 6 px → 0 in 0.13 s, 0.07 s apart, no translate. Landed titles are dead still.
- Product footage: one continuous take per screen, with punch-ins (1.0 → 1.6 scale on a wrapper, `power2.inOut`
  0.9 s) instead of cuts. No click rings; the real cursor shows.
- Every element is revealed on the word that names it.

SHOTS (times are approximate, set by the voice):
1. 0–13 s, DESK: Dev's page fills 70% of the frame height. Slow push 1.0 → 1.12 over the beat. On "you can't see" a
   selection sweep runs down the page; on "White text" the hidden line's boxes fill with highlight and its words print
   in ink; the three skill words underline in red on their names. Sound: a soft paper tone, then one key tick per
   revealed word group.
2. 13–33 s, ONE CALL: the page shrinks (carry across, 1 → 0.32) into the left slot of a single horizontal pipe:
   `résumé + job → [ one Gemini call ] → 95/100`. On "ninety-five" the score lands; eight requirement rows print with
   all-green pills; on "all three hidden skills" rows R5, R6 and R7 turn red with a strike on "demonstrated". On "nothing
   around it checks" the empty space around the call box is outlined with dashed hairlines (nothing there).
3. 33–39 s, REFRAME (black): "Same résumé." / "Same model." / "Different system." per-word blur-in, the last word in
   green, then the HireX wordmark types in. Whoosh into 4 on a colour flood to white.
4. 39–95 s, THE MACHINE: one diagram that grows left to right as the camera travels along it (continuous pan, no
   cuts), with Dev's E8 chip as the carrier:
   - s4a: the page splits into 12 excerpt chips; header chips grey out ("set aside"); a quarantine lane appears empty
     (Dev has no instruction lines).
   - s4b: requirement rows R1–R8 appear on the right; retrieval lines connect each requirement to its top excerpts.
   - s4c: the graph fans into 5 specialist cards (3 model dots, 2 code squares), drawn in parallel.
   - s4d: each verdict card shows a citation tag `E8` and a quote.
   - s4e: the verifier gate draws as three checks, each ticking on its question.
   - s4f: the R5/R6/R7 verdicts hit the third check; the pills flip from "demonstrated" to amber "listed only".
   - s4g: a formula card (weights 1 / 0.6 / 0.25 / 0) computes the score ring to 77. Hold 1.4 s.
5. 95–121 s, THE PRODUCT (real footage): the recruiter applicants list for the Payments job (Dev 77), then Dev's
   applicant page, scrolling to R5 with its E8 quote (punch-in on the quote), then Asha's R2 quote "idempotent checkout
   retries" (punch-in), then the trace tab, then the assistant answering with citation badges. These are continuous
   takes joined by match cuts on clicks.
6. 121–166 s, THE PROOF: one data world on white.
   - s6a: a title card with the two arms, "1 plain call" vs "HireX system", and "same model · same résumés".
   - s6b: paired horizontal bars that grow to 54% vs 5%, then 97% vs 13%.
   - s6c: a third pair, 92% vs 46%, in muted ink (no green) with the caption "vague claims"; the source line shown as a
     chip.
   - s6d: a ranking ladder: plain own score 0.38 → same verdicts + formula 0.67 (HireX 0.62 shown as a thin tick for
     honesty). The final line "The model judges. Code scores." lands as two lines of type.
7. 166–190 s, RELIABILITY AND SCALE: back on the machine diagram, zoomed:
   - s7a: a malformed reply (a bare JSON array) snaps into the `{verdicts: […]}` shape; the provider chain lights
     Gemini → Groq → OpenRouter.
   - s7b: the same résumé enters twice and returns 77 twice.
   - s7c: a queue of 6 cards drains (13 s median), then a two-way arrow between "jobs" and "candidates" over the vector
     index.
8. 190–199 s, HUMANS AND FAIRNESS: a real footage still of the status dropdown in the applicant page (a person's
   decision), with the overlay "name swap → 0 decisions changed (AIF360 audit)".
9. 199–205 s, CLOSE (black): "AI can read a résumé." then "HireX decides what counts as evidence.", with "evidence"
   in green. HireX wordmark. Hold 2.5 s. Music resolves.

BANNED: the spec.md defaults (dark void with floating UI, glow, purple/blue gradients, glass cards, cream-paper serif,
mono caps labels, pill chips as decoration, three cards in a row, KPI grids, docked logo, everything fading up), and
for this film:
- any fabricated plain-AI output (every plain number comes from `data/*.json`);
- any number not in VIDEO_FACTS.md or the data files;
- the 92%→0% / 77%→3% in-sample attack numbers;
- the narrator's sentence repeated as on-screen text;
- bounce on UI; stock icons in circles.

QA frames:
- 0.0 s: Dev's page is legible as a résumé (thumbnail).
- The "White text" frame: the hidden words are readable.
- The 95/100 frame: three red rows are unambiguous.
- Each s4 step shows only the parts named so far.
- 77 equals the app's number.
- The proof bars match the JSON values.
- The last frame is readable at 360 px wide.
