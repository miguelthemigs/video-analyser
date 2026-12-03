# video-analyser

A proof of concept that turns any short video (up to 60 s) into one `timeline.json` that Claude can
read: summary, transcript, shot list, audio and one merged timeline. Learning is the priority.

## Read before changing anything

Each paper is in `docs/source/` as a PDF and as the `.md` it was made from; read the `.md`.

- `3 - Video Analyser Design`: the approved design, and the authority when the plan and the code
  disagree.
- `2 - Video Analyser Requirements`: FR-1 to FR-13, NFR-1 to NFR-5.
- `1 - Video Analyser Research` (version 2): where every choice comes from, and the four criteria
  the Gemini comparison is scored on.
- `docs/analysis.md`: how the three fit together, and the open decisions.
- `docs/screens/`: the four mockups; `docs/screens/source/` has their HTML, colours, fonts and the
  Console & Tape direction.
- `docs/superpowers/plans/2026-11-25-video-analyser-delivery-1.md`: the plan in flight, in three
  parts (1 Measure, 2 Describe, 3 Compare with Gemini), each ending in one comparison and a report.
- `docs/reports/`: one report per part, 5 pages at most.

## How we work

- One small task at a time, together with the owner. After each task: say what was built, show it
  running, and stop for the go-ahead. Never run the whole plan in one go.
- Each part ends with a comparison on clips whose answers are known (built by code, or labelled by a
  public dataset) and a report (what was built and how,
  what was compared, what I learned). The expectation is committed before the comparison runs.
  A part starts only after the report of the part before is approved.
- This is its own project. It describes what is in a video (content, speech, sound, text, shots),
  not how it was filmed and not how well it sells.

## Rules

- The frame number is the only clock. Seconds are derived from it. Claude never writes a time.
- Split by shot: every shot gets its own form. A video with no cuts is one shot. Since the Part 2
  comparisons (2 Dec 2026) the default is architecture A (one Claude call for all shots) with
  Sonnet, Opus for the summary; B (one call per shot) with Opus is the quality mode
  (`--arch b --shot-model claude-opus-5-5`). See `docs/reports/`.
- Every check is a yes/no rule in code. One retry, then `failed`. No AI judges another AI, and no
  AI scores a result: code scores against answers built by code or taken from labelled datasets.
  Nobody labels clips by hand.
- Every step writes its file in `runs/<run id>/`; every API call logs model, tokens, cost, time.
- Tests never call a paid API. A real run is always the owner's press.
- Every part is licence-checked in `docs/licences.md` before it is installed; outside services get
  their data terms checked there too.
- Never commit a key. `ANTHROPIC_API_KEY` and `GOOGLE_AI_KEY` (Gemini, Part 3) live in `.env`;
  `.env.example` documents them.

## Commands

- `uv run pytest`: the tests (`-m "not slow"` skips the ones that load local models).
- `uv run va analyse <video>`: video in, `runs/<id>/timeline.json` out.
- `uv run va lab audit`: checks the grading rules were kept (answers unchanged, expectations first, cost).
- `uv run va serve`: the backend and the screens on http://127.0.0.1:8765 (build `web/` first:
  `cd web && npm install && npm run build`). After changing `analyser/forms.py`, run
  `uv run python -m analyser.typegen` (a test fails if `web/src/types.ts` drifts).
