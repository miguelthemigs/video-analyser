# Video Analyser: where the planning stands

## 1. What we have

| # | Document | In this repo | Status |
|---|---|---|---|
| 1 | Video Analyser Research | `docs/source/1 - Video Analyser Research.pdf` | Final (24 Nov version, with the sharper research question) |
| 2 | Video Analyser Requirements | `docs/source/2 - Video Analyser Requirements.pdf` | Final (the generic version, no ad wording, camera movement dropped) |
| 3 | Video Analyser Design | `docs/source/3 - Video Analyser Design.pdf` | Final, the most recent; the authority where the three disagree |
| – | Screen mockups from the Design | `docs/screens/1-4 *.png` | Example data only |

Older drafts were left out on purpose: `Video_Analyser_Research.pdf` (22 Nov, first draft),
`Video Analyser Part 1 - Research.pdf` (22 Nov, older question) and `Video Analyser Requirements and
Advice.pdf` in Downloads (the ad-flavoured draft that still mentioned ads and camera movement).

## 2. The thread from research to design

1. **Research** asked how a set of AI models and agents can combine picture, sound, speech and text
   into one timeline of a short video, and how that compares with Gemini. It found 14 candidate
   tools and two ways to organise them, and chose a fixed workflow: code measures, Claude describes.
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
- The video stays on the Mac. Only chosen frames and text go to the Anthropic API.

## 3. Where the documents disagree, and what the plan does

| # | Disagreement | Plan follows | Needs your OK? |
|---|---|---|---|
| 1 | Requirements FR-13: "No screen in this delivery". Design: FastAPI + React, four screens. | Design, but the command line comes first (Tasks 1-13), so FR-13 is still met before any screen is built. | No |
| 2 | Requirements §11: "Frames sent to the API are deleted after the run". Design: frames are saved in `runs/<id>/frames/` and shown on the Result screen. | Keep frames in the run folder (it never leaves the Mac and is git-ignored); add `--delete-frames` as a later option only if you want it. | **Yes** |
| 3 | Design lists "cuts, fades" from ffmpeg but never says if a fade is a shot border. | Shot borders are hard cuts (`scdet`) only. Fades and black ranges are kept in the timeline as events. A fade between two scenes still shows a cut where the new picture starts. | **Yes** |
| 4 | Design has no step that checks the video before measuring. A phone video often has a variable frame rate, which breaks "frame number is the only clock". | Add a small `prepare` step before the four tools: check length ≤ 60 s, convert to a constant frame rate, pull out one audio file. It is code, not AI. | **Yes** (it is a node the Design does not show) |
| 5 | Design says what happens when a shot answer fails, but not when the summary fails. | Same rule: one retry, then the summary is marked `failed` and `timeline.json` is still written. | **Yes** |
| 6 | The Past runs screen has a "Compare 2 runs" button, but no compare screen was designed. | Build the compare view last, as two shot tables side by side. | No |

## 4. Open decisions carried over from the Requirements

- **Test set and pass mark** (Requirements §10): how many clips, and what counts as a pass. Set before
  testing, not after. This plan builds the analyser; the Gemini comparison is the next plan.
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

The plan is `docs/superpowers/plans/2026-11-25-video-analyser-delivery-1.md`. It has 17 small tasks.
Each one ends with something you can run and look at, and stops for your go-ahead before the next.
Tasks 1-13 give the command line (video in, `timeline.json` out). Tasks 14-17 add the server and the
four screens.
