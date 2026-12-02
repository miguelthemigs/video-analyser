# Video Analyser: How We Grade

After reviewing the plan, Ruud asked one question: *how will you know that one option is better
than another?* This document is the answer. It fixes how every choice is graded, before anything is
built, so decisions are made by numbers and not by impression.

**The analyser** turns a short video (up to 60 s) into one file an AI editor can read: shots, words
with their times, sounds, and a description of each shot. Local tools measure; Claude describes.

## The three rules

| Rule | What it means |
|---|---|
| **Nobody labels by hand** | Code builds the test clips from real footage, at known frames, so the right answers are known before any tool runs |
| **No AI grades AI** | Every score is computed by code, against those answers |
| **The frame is the clock** | A video has 25 frames per second; "on time" means within a few frames |

## The test clips

| Type | Built from | Stresses |
|---|---|---|
| Podcast | a real 4-person meeting (AMI corpus), cut between its cameras | real speech, who speaks |
| Action | five single-take sports clips, cut into 15-24 shots | very short shots, fast motion |
| Animation | Big Buck Bunny, re-cut, with a voiceover | drawn pictures, music |
| Gates | fades, dissolves, flashes, timed words, sounds | the tools' known weak spots |

## Key words

| Word | Meaning |
|---|---|
| **Shot / cut** | A shot is one continuous take; a cut is the first frame of the next shot |
| **F1** | One score for "found the right things, and nothing extra" (1 = perfect) |
| **D** | One score for "Claude described the shots correctly" (1 = perfect) |
| **A / B** | Calling Claude once for the whole video (A) or once per shot (B) |
| **1 fps** | Looking at one frame per second, as Gemini does |

## How a choice is decided

| Step | Rule |
|---|---|
| **1. Commit first** | The expectation is written and committed to git before anything runs |
| **2. Clip by clip** | An option wins a clip if it scores at least 5 points (out of 100) higher; less is a tie |
| **3. Enough wins** | It is *clearly better* only if it wins enough clips that luck is unlikely: 8 of 9, 18 of 26. Fewer than 5 differing clips: no verdict |
| **4. Price** | A clear winner may cost up to 2×. **No clear winner: the cheaper option wins** |
| **5. Limits** | Out, whatever the score, above $0.70 or 3 minutes per minute of video, or with more than 5% of shots failed |

## What is measured

### Part 1: did the tools find things at the right moment?

Example: the clip has a real cut at frame 50.

| The tool reports | Counts as |
|---|---|
| a cut at frame 50, 51 or 52 | **right** |
| a cut at frame 60 | **late** |
| nothing | **missed** |
| a cut where there is none | **false** |

**Deciding score: F1.** It drops for misses and for false cuts: 9 right and 1 false out of 10 → 0.9.
Speech, sounds and beats must pass a mark (e.g. at most 5 wrong words in 100).

### Part 2: did Claude describe each shot correctly?

Example: a title card with 3 red squares and the text "NEXT STOP", over a voiceover "Hi, I'm Sofia".

| Claude must say | Checked by code |
|---|---|
| "red" and "three" | colour and count |
| "NEXT STOP" | the text, word for word |
| "voiceover" | who speaks |
| "Sofia" in the transcript | the name |

**Deciding score: D**, the share of checks right per clip (framing, speaker, text, content).
A shot Claude failed on counts as wrong.

### Part 3 (next): our analyser or Gemini?

Both are scored by the same code, against the same answers.

| Criterion | Question |
|---|---|
| Completeness | How much of what is in the clip was found? |
| Temporal accuracy | How much of it is at the right moment? |
| Editing usefulness | Can an editor work from it? (e.g. "on which frame does *harbour* start?") |
| Understanding | Did it get what is in the clip? |

<div class="page-break"></div>

## Who checks what

| Rule | Checked by |
|---|---|
| The answers are not changed | Their fingerprint is committed to git; the audit recomputes it |
| The expectation came first | The audit compares each run's start time with the commit time |
| No AI grading | The scorer is plain code; no model is called while scoring |
| The decision | Code counts the wins, applies the price rule and the limits |
| The budget | Every Claude call logs its cost; the runner stops at the budget |

Anyone can re-run every check with `uv run va lab audit`. On 2 Dec 2026 it **passed**: 7 comparisons,
128 runs, $15.03 spent. Limit: Claude Code wrote the code and the reports, so git and the audit are the
safeguards; departures from the plan are listed in *Results and Decisions*.
