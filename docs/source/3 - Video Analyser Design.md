# Video Analyser: Design

## 1. What this document is

The research said how a machine watches a video. The advice chose six tools and a simple workflow.
This design shows how it fits together and what the screens look like. It is a proof of concept
where learning is the priority, built as its own project in its own repo.

| Part | What it is | Its job |
|------|-----------|---------|
| ffmpeg | tool, no AI | cuts, fades, loudness, silence |
| Parakeet | AI model on the Mac | speech to words, with times |
| PANNs | AI model on the Mac | tags sounds: music, effects |
| librosa | library, no AI | beats and tempo |
| SigLIP 2 | AI model on the Mac | removes near-duplicate frames |
| Claude | Anthropic API | describes each shot, writes the summary |
| LangGraph | framework | runs the steps in order, and in parallel where it can |
| Code (Python) | not AI | merges, picks frames, checks, saves every step |

## 2. How it is built

```
┌──────────────────┐   video + models     ┌───────────────────────────────┐
│ Frontend         │ ───────────────────► │ Backend (Python, FastAPI)     │
│ React + Vite     │ ◄─────────────────── │   LangGraph pipeline          │
│ only shows       │   live step events,  │   the 6 parts + Claude        │
└──────────────────┘   timeline.json      └───────────────┬───────────────┘
                                                          │ every step saved
                                                          ▼
                                              runs/<run id>/  on this Mac
                                                          │ frames + text only
                                                          ▼
                                                    Anthropic API
```

- **The frontend only shows.** All logic lives in the Python backend, so the screen can change
  without touching the pipeline, and the pipeline can run without a screen.
- **Four routes:** start a run (`POST /runs`), follow it live (`GET /runs/{id}/events`, each
  finished LangGraph step sent as an event), list runs (`GET /runs`), open one (`GET /runs/{id}`).
- **The forms are written once,** in Python (Pydantic). The TypeScript types for React are
  generated from them, so the screen can never drift from the backend.
- **The video never leaves the Mac.** Only chosen frames and text go to Claude.

## 3. The workflow

```
                         START
                           │
      ┌───────────┬────────┴─────────┬───────────┐      4 at the same time
      ▼           ▼                  ▼           ▼
   ffmpeg      speech             sounds       beats
      └───────────┴────────┬─────────┴───────────┘      merge waits for all 4
                           ▼
                         merge
                           ▼
                         frames
                           │
          ┌────────────────┼────────────────┐           one Claude call per shot,
          ▼                ▼                ▼           all at the same time
   describe_shot    describe_shot    describe_shot
     (shot 1)         (shot 2)         (shot N)
          └────────────────┼────────────────┘           summary waits for every shot
                           ▼
                        summary
                           ▼
                    END → timeline.json
```

**The LangGraph ideas, as used here.**

| Idea | In this workflow |
|------|------------------|
| State | One shared record: the video, the four measurements, the shots, the descriptions, the summary |
| Node | One step, a plain Python function that returns only what it adds to the State |
| Edge | "After this, do that". Four edges out of START run the tools at once; four edges into merge make it wait |
| Conditional edge + `Send` | After frames, one `describe_shot` is sent per shot. No cuts means a list of one |
| Reducer | Collects the parallel shot answers into one list instead of overwriting each other |

**Every step.**

| Step | Kind | Takes | Gives | Saved as |
|------|------|-------|-------|----------|
| ffmpeg | code | video | cuts, fades, loudness every 100 ms, silent ranges | `ffmpeg.json` |
| speech | Parakeet | audio | words with times | `speech.json` |
| sounds | PANNs | audio | sound tags with times | `sounds.json` |
| beats | librosa | audio | beats, tempo | `beats.json` |
| merge | code | the 4 lists | frame clock, shots, every word, sound and beat placed in its shot, invented words dropped | `merged.json` |
| frames | code + SigLIP 2 | shots | first, middle, last frame per shot (one every 3 s for a shot over 10 s, max 20), duplicates removed | `frames/` |
| describe_shot × N | Claude | one shot: its frames, words, sounds | a filled shot form | `shots/shot-N.json` |
| summary | Claude | the whole timeline and all shot forms | summary, structure, locations | `summary.json` |
| end | code | the State | the final file | `timeline.json` |

A video without cuts is one shot, so it gets one `describe_shot` call. It is not cut into time
pieces, because a fixed time mark would break an action in the middle.

## 4. The forms

```python
class State(TypedDict):
    video: str
    cuts: list; words: list; sounds: list; beats: list     # the 4 measurements
    shots: list                                            # made by merge, filled by frames
    described: Annotated[list, operator.add]               # parallel answers, collected
    summary: dict

class ShotDescription(BaseModel):                          # what Claude fills per shot
    shot_id: int                                           # given by code, only repeated
    location: str                                          # where: "kitchen, morning light"
    subjects: str                                          # who and what
    action: str                                            # what happens
    framing: Literal["close-up", "medium", "wide"]
    text_on_screen: list[str]
    speaker: Literal["voiceover", "on-screen person", "nobody"]
```

```
timeline.json
  video        file, length, frame rate
  summary      a few sentences
  structure    beginning / middle / end → shot ids
  locations    "kitchen" → shots 1, 2, 3
  shots[]      id, start, end (from code) + ShotDescription + status ok / failed
  transcript   every word with its time and shot, flagged if it crosses a cut
  audio        music and effect ranges, silences, loudness every 100 ms, beats, tempo
  run          per step: model, tokens, cost, time
```

Claude never writes a time. Every time in the file comes from frame numbers in code.

## 5. Checks: when something is wrong

| Check | Example | What happens |
|-------|---------|--------------|
| The shot answer fits the form | an empty `action`, a framing not on the list | That shot is asked once more. If it fails again, it is marked `failed` and the run continues |
| The shot id exists | an answer about shot 7 of 5 | Same: one retry, then `failed` |
| A word falls in a silent range | "thanks" during the silent end | Dropped in merge: Parakeet probably made it up |
| A word crosses a cut | a sentence spoken over cut 2 → 3 | Kept in both shots and flagged |
| A tool fails | a broken video file | The run stops and shows which step failed and why |

No AI judges another AI. Every check is a yes/no rule in code.

## 6. The screens

The look is **Console & Tape**: the analyser as a studio recording console. Each step is a channel
strip with a meter that fills when it is done, and the result reads like a track sheet of the tape.
Dark navy panels, flat hairline rules, green only for what is live or can be pressed, amber for a
retry or a failure. Video frames are the only pictures. All content shown is example data.

![New analysis: drop a video, choose the model for the shot calls and the summary, press Analyse.](Main.png)

![Steps as they run: banks read left to right; strips in one bank run at the same time. Shot 3 is running, shot 5 is retrying.](Running.png)

![Result: the video, the summary, structure and locations, the track sheet on one time scale, the shots and the transcript.](Result.png)

![Past runs: two runs of the same video ticked to compare models.](Runs.png)

## 7. Design decisions

| Decision | Chosen | Why | Not chosen |
|----------|--------|-----|------------|
| Language | Python backend, separate React frontend | Every tool is Python; logic stays out of the screen | TypeScript calling Python scripts |
| Orchestration | LangGraph | The graph matches the workflow; live steps built in; an industry tool to learn | Plain Python async; a hand-built runner |
| Splitting | By shot; no cuts is one call | Cuts are natural borders; Azure and AWS split by shot too | Fixed 5-second pieces |
| Frames | Own step after merge | One job per step, easier to follow | Inside merge |
| Models | A setting per call type | Compare Opus everywhere with Sonnet shots + Opus summary later | One fixed model |
| Rejected answer | Retry once, then mark failed | One bad shot does not lose the clip | Stop the run; no retry |
| Output | `timeline.json` only | The one file Claude reads | Captions and editing-software exports |
| Look | Console & Tape | Shows the parallel steps as strips; not a generic tool | Waveform monitor, departure board, standard dev tool |

## 8. Learning outcome: Design

- **Code where exactness is needed, AI where judgement is needed.** Code measures, merges, picks
  frames, checks and saves; Claude only describes and summarises (§3, §5).
- **Fixed forms, so code can check without an AI.** Claude fills a form with closed lists; a wrong
  answer is caught by a rule, not by another model (§4, §5).
- **Decided together, changed by discussion.** Splitting by time was dropped for splitting by shot,
  camera movement was dropped, frames became their own step, and two visual styles were replaced
  before the final one (§3, §6, §7).
- **Built for learning.** Each LangGraph idea maps to one visible part of the workflow, and every
  step is saved as a file, so a run can be followed step by step (§3).

*Made with Claude Code (Claude Opus 5.5) at my direction. Based on Video Analyser Research and Video
Analyser Requirements.*
