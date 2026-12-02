# Video Analyser: where the planning stands

## 1. What we have

| # | Document | In this repo | Status |
|---|---|---|---|
| 1 | Video Analyser Research, **version 2** | `docs/source/1 - Video Analyser Research.pdf` + `.md` | Final (24 Nov 15:16), rewritten after Lee's two rounds of feedback |
| 2 | Video Analyser Requirements | `docs/source/2 - Video Analyser Requirements.pdf` + `.md` | Final (the generic version, no ad wording, camera movement dropped) |
| 3 | Video Analyser Design | `docs/source/3 - Video Analyser Design.pdf` + `.md` | Final; the authority where the three disagree |
| – | Screen mockups from the Design | `docs/screens/1-4 *.png` | Example data only |
| – | Screen sources and direction | `docs/screens/source/` | The HTML the mockups were drawn from (colours, fonts, spacing), `PRODUCT.md` and the Console & Tape direction |

The `.md` files are the text the PDFs were made from, so Claude can read them directly. They were
recovered from the earlier sessions (the copies on the Desktop had been deleted) and checked word by
word against the PDFs: Research 0.990, Requirements 0.999, Design 0.994 match. The only differences
are table headers the PDFs repeat after a page break. The Research `.md` keeps its version markers
(`:::v2`, `{v2}`, `@@note`) that the PDF turns into labelled boxes.

The screen HTML files are design-tool canvases. They need a `support.js` that was not kept, so open
them for their styles, not as working pages.

Older drafts were left out on purpose: `Video_Analyser_Research.pdf` (22 Nov, first draft),
`Video Analyser Part 1 - Research.pdf` and `Research (1).pdf` in Downloads (version 1 and the
question after feedback 1, both before version 2), and `Video Analyser Requirements and Advice.pdf`
(the ad-flavoured draft that still mentioned ads and camera movement).

**Research version 2 is only in this repo.** It was never saved to the Desktop or Downloads; it was in
a temporary session folder that is wiped on restart.

## 2. The thread from research to design

1. **Research** asks how an orchestrated set of AI models and agents can combine visual, audio, speech
   and text information into a structured timeline of a short video (up to 60 s) for editing
   support, and to what extent it compares with Gemini's video understanding. It found 14 candidate
   tools and two ways to organise them, and chose a fixed workflow: code measures, Claude describes.
   Version 2 makes the Gemini comparison measurable with four criteria: **timeline completeness,
   temporal accuracy, editing usefulness, overall video understanding**, plus cost and time per clip,
   on 20-30 hand-labelled clips, with Gemini, architecture A (everything in one message) and B
   (one call per shot, what this plan builds).
2. **Requirements** cut the 14 tools to 6 (ffmpeg, Parakeet, PANNs, librosa, SigLIP 2, Claude),
   each with a reason and a fallback, and wrote FR-1 to FR-13 and NFR-1 to NFR-5.
3. **Design** put the 6 parts in a LangGraph pipeline behind a FastAPI backend, with a React screen
   in the Console & Tape style, and fixed the forms (`State`, `ShotDescription`, `timeline.json`)
   and the checks.

The ideas that run through all three and must survive the build:

- Code owns time. The frame number is the only clock; Claude never writes a time.
- Split by shot. A video with no cuts is one shot and one Claude call, never cut into time pieces.
- Parallel where nothing depends on anything: the four measurements, and the shot calls.
- Checks are yes/no rules in code. No AI judges another AI. One retry, then `failed`.
- Every step writes a file, and every Claude call logs model, tokens, cost and time.

## 3. Where the documents disagree, and what the plan does

| # | Disagreement | Plan follows | Needs your OK? |
|---|---|---|---|
| 1 | Requirements FR-13: "No screen in this delivery". Design: FastAPI + React, four screens. | Design, but the command line comes first (Tasks 1-13), so FR-13 is still met before any screen is built. | No |
| 2 | Requirements §11: "Frames sent to the API are deleted after the run". Design: frames are saved in `runs/<id>/frames/` and shown on the Result screen. | Keep frames in the run folder (it is git-ignored); add `--delete-frames` as a later option only if you want it. | **Yes** |
| 3 | Design lists "cuts, fades" from ffmpeg but never says if a fade is a shot border. | Shot borders are hard cuts (`scdet`) only. Fades and black ranges are kept in the timeline as events. A fade between two scenes still shows a cut where the new picture starts. | **Yes** |
| 4 | Design has no step that checks the video before measuring. A phone video often has a variable frame rate, which breaks "frame number is the only clock". | Add a small `prepare` step before the four tools: check length ≤ 60 s, convert to a constant frame rate, pull out one audio file. It is code, not AI. | **Yes** (it is a node the Design does not show) |
| 5 | Design says what happens when a shot answer fails, but not when the summary fails. | Same rule: one retry, then the summary is marked `failed` and `timeline.json` is still written. | **Yes** |
| 6 | The Past runs screen has a "Compare 2 runs" button, but no compare screen was designed. | Build the compare view last, as two shot tables side by side. | No |
| 7 | Research v2, "editing usefulness": every item has a start, an end and an id. The Design gives ids only to shots. | Give every transcript word, sound, silence and black range an id too (`w3`, `s1`, `q2`, `b1`), made by code. | No (it follows from v2) |
| 8 | Research v2 compares Gemini, **A** and **B**. The Requirements only build B. | Both are built: B is the design, A (one call with all frames) is one extra node after `frames` (plan Task 17), compared with B in Part 2. Gemini is compared in Part 3. | **Yes** |

## 4. Open decisions carried over from the Requirements

- **Test set, tolerances and pass mark** (Requirements §10, Research v2 §1): how many clips (the
  research says 20-30), the time tolerance for "temporal accuracy", and a pass mark per criterion.
  Set before testing, not after. Decided in plan Task 28, before any Gemini run.
- **Fallbacks only if the test asks for them**: TransNetV2 (missed dissolves), Silero VAD (invented
  words), Apple Vision OCR (short text), a re-look loop, splitting a long take by time.

## 5. Practical facts found on this Mac (25 Nov 2026)

- Python is 3.14. The audio and vision libraries (PyTorch, MLX models) trail new Python releases, so
  the project pins **Python 3.12** with `uv`.
- `ffmpeg` is not installed yet: `brew install ffmpeg` is part of Task 1.
- Apple M5, so Parakeet runs on the Mac GPU through MLX.
- Models for the Claude calls: `claude-opus-5-5` ($4 / $20 per million tokens in / out) and
  `claude-sonnet-5-5` ($2 / $10). The Design's "Opus vs Sonnet" comparison uses these two.
- NFR-5: every part gets its licence written down in `docs/licences.md` before it is installed.

## 6. How the build will go

The plan is `docs/superpowers/plans/2026-11-25-video-analyser-delivery-1.md`. It has 29 small tasks
in three parts. Each task ends with something you can run and look at, and stops for your go-ahead
before the next. Each part ends with one comparison on the hand-labelled clips and a report of 5
pages at most in `docs/reports/`:

- Part 1, Measure (Tasks 1-13): the local tools and `merge`; every frame vs 1 frame per second.
- Part 2, Describe (Tasks 14-21): Claude and `timeline.json`; architecture A vs B, and
  first-middle-last vs one frame per second.
- Part 3, Compare with Gemini (Tasks 22-29): the server and four screens; our analyser vs Gemini on
  the four criteria of Research v2.
