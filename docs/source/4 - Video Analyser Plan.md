# Video Analyser: The Plan

## 1. What this document is

The design says what the analyser is. This plan says how it gets built and what we learn on the
way. It is the short version of the full plan (`docs/superpowers/plans/2026-11-25-video-analyser-delivery-1.md`,
29 tasks).

The build is split into **three parts**. Each part builds one piece, then tests one idea with a
measured comparison, and ends with a short report. Learning is the priority, so every part asks one
question and answers it with numbers, not with an impression.

| Part | Builds | Compares | The question |
|------|--------|----------|--------------|
| **1. Measure** | The tools that measure the video: cuts, sound, speech, beats | **Every frame vs 1 frame per second** | How much does Gemini's way of looking (1 frame a second) miss? |
| **2. Describe** | Claude describes each shot and writes the summary | **A vs B**, and **first-middle-last vs 1 frame per second** | Is one Claude call per shot worth the cost? Do three chosen frames beat one every second? |
| **3. Compare with Gemini** | The four screens, and a Gemini run on the same clips | **Our analyser vs Gemini** | To what extent does it match Gemini? (the research question) |

**The report.** Every part ends with the same four sections:

## 3. Part 1: Measure (tasks 1-13, costs nothing)

**What gets built.** The project, a check on the video (`prepare`: max 60 s, fixed frame rate), then
four tools that run at the same time: ffmpeg (cuts, fades, loudness, silence), Parakeet (speech to
words), PANNs (music and sound effects) and librosa (beats). `merge` puts it all on one timeline with
the shots as the spine. Then the hand labels, the scoring, and a 1 fps simulation.

**The comparison: every frame vs 1 frame per second.** Our analyser looks at every frame. Gemini looks
at one frame per second. Part 1 runs the same cut detection on both and scores them against the labels.

An example from the test clips: red until frame 37, green for half a second, blue from frame 49.

| | Cuts found | Error | The green shot |
|---|---|---|---|
| Every frame | 37 and 49 | 0 frames | seen |
| 1 frame per second (frames 0, 25, 50, 75) | only one, at 50 | 1 frame late; the cut at 37 is missed | never seen |

**What I learn.** How many cuts and short shots 1 fps misses, how many frames it is off, and how
exact the speech times are (word error rate and timing). No Claude in this part, so no cost.

## 4. Part 2: Describe (tasks 14-21, about $1-2 per clip)

**What gets built.** Frames are picked per shot and cleaned of near-duplicates (SigLIP 2). Claude
fills a fixed form per shot (location, subjects, action, framing, text on screen, speaker), code checks
it (one retry, then `failed`), Claude writes the summary, and `timeline.json` is saved. Then the
scoring of the descriptions against the shot labels.

**The comparison: three runs per clip, one change at a time.**

| Run | How Claude is called | Which frames | It shows |
|-----|----------------------|--------------|----------|
| **B** | one call per shot, all at once | first, middle, last | the design: the baseline |
| **A** | one call for the whole video | first, middle, last | what splitting per shot is worth |
| **B-1fps** | one call per shot, all at once | one frame per second | whether choosing frames beats sampling them |

Each run is scored on framing, speaker, on-screen text, the words a good description must contain,
failed shots, images sent, tokens, cost and time.

**What I learn.** Whether per-shot calls give better descriptions than one big call (the research
expects A's later shots to get thinner), what that costs, and how many shots get no frame at all
at 1 fps.

## 5. Part 3: Compare with Gemini (tasks 22-29)

**What gets built.** The backend server and the four screens in the Console & Tape look: new analysis,
steps as they run, the result, and past runs with a compare view. Then a Gemini runner that sends the
same clip to Gemini and asks for the same five outputs, and one scoring that works for both.

**The comparison: our analyser vs Gemini** on the four criteria of the research (version 2):

| Criterion | Question | Measured by |
|-----------|----------|-------------|
| Timeline completeness | Does it find everything? | Share of labelled cuts, words, texts and sounds found |
| Temporal accuracy | Are the times right? | Frames off, and share within the tolerance |
| Editing usefulness | Can an editing step use it? | Every item valid (start, end, inside the video); edit tasks done from the output alone |
| Overall understanding | Does it get what happens? | Questions about who, what, where and the story, answered from the output alone |

Plus cost and time per clip. Before any Gemini run I decide the number of clips, the tolerances and a
pass mark per criterion. The answer is given per criterion: better, equal or worse, and by how much.

**One exception to "the video never leaves the Mac".** For this comparison only, the labelled test
clips are sent to Gemini (paid tier), after its data terms are checked. Nothing else ever is.

## 6. The rules that hold all the way

- **The frame number is the only clock.** Seconds come from it. Claude never writes a time.
- **Code measures, Claude describes.** Code does what must be exact; Claude only fills forms.
- **Every check is a yes/no rule in code.** No AI judges or scores another AI.
- **Everything is saved.** Every step writes its file; every API call logs model, tokens, cost, time.
- **Tests never call a paid API.** A real run is always my press.

## 7. All 29 tasks

| Part 1: Measure | Part 2: Describe | Part 3: Compare with Gemini |
|---|---|---|
| 1 Project and test clips | 14 Claude forms and calls | 22 Server and live steps |
| 2 Forms and frame clock | 15 Frames, two rules | 23 Screens 1 and 2 |
| 3 `prepare` | 16 Architecture B: per shot | 24 Screen 3: result |
| 4 ffmpeg | 17 Architecture A: one call | 25 Screen 4: past runs, compare |
| 5 Speech (Parakeet) | 18 Summary | 26 Gemini runner |
| 6 Sounds (PANNs) | 19 `timeline.json`, first real run | 27 One scoring for both |
| 7 Beats (librosa) | 20 Scoring the descriptions | 28 Test set and pass marks |
| 8 The graph, 4 tools at once | **21 Comparison 2 + Report 2** | **29 Comparison 3 + Report 3** |
| 9 `merge` | | |
| 10 Hand labels | | |
| 11 Scoring | | |
| 12 1 fps simulation | | |
| **13 Comparison 1 + Report 1** | | |

## 8. Still to decide

| What | When | Starting point |
|------|------|----------------|
| Tolerances | Task 10, before any score | cut ±2 frames, word start ±5, sound range ±10 |
| How many clips for Gemini | Task 28 | the research says 20-30 |
| Pass mark per criterion | Task 28, before any Gemini run | open |
| Which Gemini model | Task 26 | the current Gemini Pro |

*Made with Claude Code (Claude Opus 5.5) at my direction. A summary of the implementation plan, based
on Video Analyser Research, Requirements and Design.*
