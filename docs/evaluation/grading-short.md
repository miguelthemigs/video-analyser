# Video Analyser: How We Grade

After reviewing the plan, Ruud asked one question: *how will you know that one option is better
than another?* This document is the answer. It fixes how every choice is graded, before anything is
built, so decisions are made by numbers and not by impression.

**The analyser** turns a short video (up to 60 s) into one file an AI editor can read: shots, words
with their times, sounds, and a description of each shot. Local tools measure; Claude describes.

## TL;DR: how it works, in 4 steps

1. **We make the test videos** from real footage, and write down everything we put in (cuts, texts,
   words). That list is the **answer key**.
2. **The analyser watches the video** and writes down what it finds.
3. **A simple program compares the two lists** and gives a grade out of 10.
4. **Two options take the same test.** The higher grade wins; if the grades are about the same,
   the cheaper one wins.

**Where do the answers come from?** From us, not from an AI. A real video has no answer key unless
someone writes one, so we build each test clip: a program cuts real footage at chosen moments, puts
text on top, and adds a voice saying known words. Because it did all of that, it knows exactly
what is in the clip. The AI tools are the students; they never see the answer key.

Anyone can re-check the whole process with one command: `uv run va lab audit`.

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
| Real (labelled) | BBC Planet Earth (cuts labelled by the BBC dataset's authors) and Perception Test phone videos (sounds labelled by DeepMind) | real footage; answers from the datasets, not from us |

## Key words

| Word | Meaning |
|---|---|
| **Shot / cut** | A shot is one continuous take; a cut is the first frame of the next shot |
| **Grade** | Every clip gets a grade from 0 to 10, like a school grade: 10 = all right, 0 = all wrong |
| **A / B** | Calling Claude once for the whole video (A) or once per shot (B) |
| **1 fps** | Looking at one frame per second, as Gemini does |

## How a choice is decided

| Step | Rule |
|---|---|
| **1. Commit first** | The expectation is written and committed to git before anything runs |
| **2. Clip by clip** | An option wins a clip if its grade is at least 0.5 higher (e.g. 9.0 vs 8.5); less is a tie |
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

**Cut grade (0-10).** Misses and false cuts both lower it: 9 right and 1 false out of 10 → **9.0**.
Speech, sounds and beats must pass a mark (e.g. at most 5 wrong words in 100).

### Part 2: did Claude describe each shot correctly?

Example: a title card with 3 red squares and the text "NEXT STOP", over a voiceover "Hi, I'm Sofia".

| Claude must say | Checked by code |
|---|---|
| "red" and "three" | colour and count |
| "NEXT STOP" | the text, word for word |
| "voiceover" | who speaks |
| "Sofia" in the transcript | the name |

**Description grade (0-10)**: the share of checks right (framing, speaker, text, content). All right → **10**;
9 of 10 right → **9.0**. A shot Claude failed on counts as wrong.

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

Anyone can re-run every check with `uv run va lab audit`. On 2 Dec 2026 it **passed**: 8 comparisons,
172 runs, $16.45 on Claude and $0.91 on Gemini. Limit: Claude Code wrote the code and the reports, so git and the audit are the
safeguards; departures from the plan are listed in *How It Was Built*.

<div class="page-break"></div>

## How the grader works: one real clip, start to finish

The grader is a small program that works like a teacher with an answer sheet. It never watches the
video. It only puts two lists side by side: **the answer sheet** (written by the code that built the
clip) and **the analyser's answers**, and counts what matches.

**The clip:** `action-02`, 20 seconds of sports footage, cut into 22 shots (12 of them shorter than
a second). Somewhere in it: a title card with **two red squares** and the text **NEXT STOP**, a
surf shot with the text **EXIT 4**, and a voice saying **"Hi, I'm Maria, and this is the north
beach."**

**Step 1: we build the clip, so we know the answers.** Nobody watches the clip afterwards. The
builder program makes every part of it, and writes down each thing at the moment it does it:

| What the builder does | So it knows |
|---|---|
| Takes 28 frames of the kitesurf video, then glues on 13 frames of the bike video | there is a **cut at frame 28** |
| Draws **2 red squares** and the text "NEXT STOP" on frames 194 to 224 | the card, its colour, count and text |
| Makes a computer voice say "Hi" and pastes it in starting at frame 177 | **"Hi" starts at frame 177** |

In code it is just this (`analyser/lab/build.py`, simplified):

```python
for piece in pieces:                       # e.g. 28 frames of kitesurf, 13 of bike, ...
    if frame > 0:
        answer_key.cuts.append(frame)      # the cut is exactly where we glue
    glue(piece)
    frame += piece.length
draw_text("NEXT STOP", frames=(194, 224))
answer_key.texts.append(("NEXT STOP", 194, 224))
paste_voice("Hi", at_frame=177)
answer_key.words.append(("Hi", 177))
```

(For the podcast clips the words were written down by the researchers who published the AMI meeting
recordings; we use their list.) The result is the answer key (`clips/testset/action-02.json`,
shortened):

```json
{ "cuts":  [28, 41, 57, 91, 108, "... 21 in total"],
  "texts": [{"text": "NEXT STOP", "start_frame": 194, "end_frame": 224},
            {"text": "EXIT 4",    "start_frame": 347, "end_frame": 390}],
  "words": [{"text": "Hi", "start_frame": 177}, {"text": "I'm", "start_frame": 189}, "..."],
  "probes": [{"kind": "colour", "groups": [["red"]],      "start_frame": 194},
             {"kind": "count",  "groups": [["two", "2"]], "start_frame": 194}] }
```

**Step 2: the analyser runs**, without seeing the answer sheet, and writes its own file
(`timeline.json`, shortened):

```json
{ "shots": [ "...",
    { "shot_id": 11, "start_frame": 194, "end_frame": 224,
      "description": {
        "subjects": "two red squares above white bold text on a dark background",
        "text_on_screen": ["NEXT STOP"], "speaker": "voiceover" } } ] }
```

**Step 3: the grader marks the cuts.** It takes each real cut and looks for the analyser's nearest
cut. If it is within 2 frames, it is right. The heart of it (`analyser/lab/score.py`, simplified):

```python
for real in answer_key.cuts:                     # e.g. real cut at frame 50
    nearest = closest(analyser.cuts, real)        # analyser said 51
    if abs(nearest - real) <= 2:  right += 1      # 1 frame off -> right
    else:                         missed += 1
false = [c for c in analyser.cuts                 # analyser cuts with no real cut nearby
         if abs(closest(answer_key.cuts, c) - c) > 2]
grade = 10 * f1(right, missed, false)             # 19 right, 2 missed, 0 false -> 9.5
```

| | Result |
|---|---|
| Real cuts | 21 |
| Found on the right frame | 19 |
| Missed | 2 (both between two similar shots) |
| False cuts | 0 |
| **Cut grade** | **9.5 / 10** |

**Step 4: the grader marks Claude's descriptions.** It finds the analyser's shot that covers the
title card, cleans the text (lower case, no punctuation) and looks for the required words:

```python
shot = the_shot_that_overlaps_most(analyser.shots, start=194, end=224)
text = clean(shot.subjects)          # "two red squares above white bold text ..."
"red" in text                        # True -> ✓
"two" in text or "2" in text         # True -> ✓
```

What Claude wrote there:

> *"two red squares above white bold text on a dark background" · text: "NEXT STOP" · speaker: voiceover*

| Question on the answer sheet | Claude's answer | Mark |
|---|---|---|
| Colour of the squares: red? | "red" | ✓ |
| How many: two? | "two" | ✓ |
| Text on the card: NEXT STOP? | "NEXT STOP" | ✓ |
| Text on the surf shot: EXIT 4? | "EXIT 4" | ✓ |
| The name Maria in the transcript? | "Hi I'm Maria…" | ✓ |
| Who speaks, in each of 21 shots | right in 19 | 2 ✗ |

Each kind of question gets its own score (texts 2/2, content 3/3, speaker 19/21), and the grade is
their average: **Description grade = 9.7 / 10.** Cost of this clip: $0.15.

**Step 5: decide.** The same is done for the other option on the same clip, and on every other clip.
Then the decision rule counts who won each clip (see *How a choice is decided*).
