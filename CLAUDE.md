# video-analyser

A proof of concept that turns any short video (up to 60 s) into one `timeline.json` that Claude can
read: summary, transcript, shot list, audio and one merged timeline. Learning is the priority.

## Read before changing anything

- `docs/source/3 - Video Analyser Design.pdf`: the approved design, and the authority when the plan
  and the code disagree.
- `docs/source/2 - Video Analyser Requirements.pdf`: FR-1 to FR-13, NFR-1 to NFR-5.
- `docs/source/1 - Video Analyser Research.pdf`: where every choice comes from.
- `docs/analysis.md`: how the three fit together, and the open decisions.
- `docs/superpowers/plans/2026-11-25-video-analyser-delivery-1.md`: the plan in flight.

## How we work

- One small task at a time, together with the owner. After each task: say what was built, show it
  running, and stop for the go-ahead. Never run the whole plan in one go.
- This is its own project. It describes what is in a video (content, speech, sound, text, shots),
  not how it was filmed and not how well it sells.

## Rules

- The frame number is the only clock. Seconds are derived from it. Claude never writes a time.
- Split by shot. A video with no cuts is one shot, one Claude call.
- Every check is a yes/no rule in code. One retry, then `failed`. No AI judges another AI.
- Every step writes its file in `runs/<run id>/`; every Claude call logs model, tokens, cost, time.
- The video never leaves the Mac. Only chosen, resized frames and text go to the Anthropic API.
- Tests never call the Anthropic API. A real run is always the owner's press.
- Every part is licence-checked in `docs/licences.md` before it is installed.
- Never commit a key. `ANTHROPIC_API_KEY` lives in `.env`; `.env.example` documents it.

## Commands

- `uv run pytest`: the tests (`-m "not slow"` skips the ones that load local models).
- `uv run va analyse <video>`: video in, `runs/<id>/timeline.json` out.
- `uv run va serve`: the backend for the screens.
