# HireX film: storylines

**The one thing:** the model can read a résumé; the question is whether anything checks what it says. HireX is a
system around the model (excerpts, retrieval, a LangGraph of specialists, a deterministic verifier and a fixed
scoring formula), and that system is what makes a verdict trustworthy.

**Facts source:** `docs/restoration/VIDEO_FACTS.md`, plus three real runs made for the film:
- `data/plain_vs_hirex_demo.json` (`tools/plain_on_demo.py`)
- `data/hidden_line_kavya.json` (`tools/hidden_line_demo.py`)
- the live demo database (Dev Malhotra: plain AI 95, HireX 77)

## Picked: "Same résumé, same model, different system" (was A, "one résumé through the machine")
*Device: the worked example (one real résumé with a hidden line travels through both screeners). Form: the real
product as the home stage, with one diagram that grows in between.*

Dev Malhotra's résumé (fictional, in the live demo) looks clean but hides a white-text keyword block. One plain
Gemini call gives him 95/100 and "demonstrates" three skills he never used. The same résumé goes through HireX on
the same model: the diagram grows step by step as the résumé travels, and the verifier drops those skills to
"listed only", citing the hidden line E8. The real recruiter screen shows 77. Then the measured proof, including
where HireX still fails, then reliability, scale and fairness, then one closing line.

**Why this one:** it is relatable (everyone has pasted a résumé into a chatbot), it is literally true on the live
system (both numbers are real runs), and it shows the harness deciding on one concrete input, not a feature list.

**What changed after the facts came in:** plain AI is *not* fooled by the seeded Rohan and Rahul résumés (it scored
them 10 and 25). It is fooled when a plausible candidate hides claims about skills they lack. The film uses that
case and says so honestly.

## Not built
- **B "Three judges":** a split screen of rules / plain AI / HireX. It's clearer for numbers but weaker as a story;
  pieces of it appear in the proof beat.
- **C "Failure drill":** failures thrown at the architecture. Kept as the reliability beat (malformed replies, the
  provider chain) rather than as the whole film.
