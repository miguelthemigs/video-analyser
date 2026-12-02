# Video Analyser: How We Grade

**What is being graded.** The Video Analyser turns a short video (up to 60 s) into one file,
`timeline.json`, that an AI editor can read: where every shot starts and ends, every spoken word
with its time, music, sound effects and silences, and a short description of each shot. Small
local tools *measure* (cuts, speech, sounds); Claude *describes* each shot. While building it we had
to choose between options, for example "look at every frame or one frame per second?" or "the
expensive model or the cheap one?". This document says how each choice is graded, so a choice is
made by numbers, not by impression.

**Three rules hold everywhere.**

1. **Nobody labels anything by hand.** The right answers come from test clips that code builds:
code cuts real footage at known frames, burns text in, places a voice saying known words, so
the answer is known before any tool runs.
2. **No AI grades another AI.** Every score is a yes/no rule or a number computed by code.
3. **The frame number is the clock.** A video is a sequence of frames (25 per second). "On time"
means within a few frames.

## Key words

| Word | Meaning |
|---|---|
| **Shot / cut** | A shot is one continuous camera take; a cut is the first frame of the next shot |
| **Truth** | The right answers for a test clip, written by the code that built it |
| **Tolerance** | How far off still counts as right: 2 frames (0.08 s) for a cut, 5 for a word |
| **F1** | One number for "found the right things, and nothing extra": 1.0 is perfect, 0 is nothing right |
| **D** | The description score of one clip: the share of description checks Claude got right |
| **A / B** | Two ways to call Claude: **A** one call for the whole video, **B** one call per shot |
| **1 fps** | Looking at one frame per second, as Gemini does by default |

## The decision rule

The same rule decides every comparison between two options, X and Y.

**1. Decide before looking.** Before a comparison runs, we commit the clips, the one number that
decides, and what we expect. Settings are tuned on practice clips, never on the test clips.

**2. Compare clip by clip.** On each clip, X **wins the clip** if its number is at least
**5 points** higher (0.05). A smaller gap is a **tie**.

**3. Clearly better needs enough wins.** Count only the clips somebody won. X is *clearly better*
if it wins so many that luck is an unlikely explanation (a sign test at 5%):

| Clips won by someone | 4 or fewer | 5 | 6 | 8 | 10 | 12 | 16 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|---|
| X must win at least | no verdict possible | 5 | 6 | 7 | 9 | 10 | 12 | 15 | 17 |

**4. Price and time.** A clearly better option may cost up to 2× and take up to 2× as long. Above
2× cost it must win by twice the margin. **If nobody is clearly better, the cheaper option
wins**; if costs are within 10%, the faster one.

**5. Guard rails.** An option is out, whatever its score, if it costs more than **$0.70** or takes
more than **3 minutes** per minute of video, or fails on more than **5% of shots**.

**6. Say it honestly.** A tie is written "no clear difference", never "the same". A few clips can
only show big, steady differences.

## What is measured

Each part asks one plain question. Every score is a number from 0 (all wrong) to 1 (all right),
computed per clip.

### Part 1: did the tools find things at the right moment?

**Example.** A test clip has a real cut at frame 50 (2.00 s).

| The tool reports | Counts as |
|---|---|
| a cut at frame 50, 51 or 52 | **right** (within 2 frames = 0.08 s) |
| a cut at frame 60 | **late**: found, but not right |
| nothing near frame 50 | **missed** |
| a cut where there is none | **false cut** |

**The deciding score is F1:** one number that drops for both misses and false cuts. Example: 10 real
cuts; the tool reports 10, of which 9 are right and 1 is false; F1 = 0.9.

The other tools only have to pass a mark (they are not compared with each other):

| Tool checks | Right when | Pass mark |
|---|---|---|
| Words heard | the words match ("7" and "seven" count as the same) | at most 5 wrong in 100 (clear voice); 30 in 100 (real meeting) |
| Word timing | a word that starts at frame 100 is found starting within a few frames of it | most words |
| Invented words | nothing is heard where nobody speaks | at most 1 per minute |
| Silences, sound effects, beats | each is found near the frame where it was placed | 90%, 70%, 90% |

### Part 2: did Claude describe each shot correctly?

Claude fills in a short form for every shot. Code compares the form with what was built into the clip.

**Example.** A shot is a title card with 3 red squares and the text "NEXT STOP", while a voiceover says
"Hi, I'm Sofia".

| Claude's form says | What code checks | Right? |
|---|---|---|
| subjects: "three red squares on a dark background" | the word "red" and the word "three" (or "3") | ✓ |
| text on screen: "NEXT STOP" | the burned-in text, word for word | ✓ |
| speaker: "voiceover" | the clip was built with a voiceover here | ✓ |
| (transcript and summary) | the name "Sofia" (or "Sophia") appears | ✓ |

Other checks: **framing** (a close-up camera must be called "close-up" or "medium", the room camera
"wide") and **content** on action shots (the bike footage must be described with "bike", "biker"…).

**The deciding score is D**, the average of the clip's four sub-scores: the share of shots with the
right framing, the share with the right speaker, the share of texts found, and the share of content
checks passed (only the ones the clip has). Example: speaker right on 20 of 21 shots (0.95), 2 of 2
texts (1.0), 3 of 3 content checks (1.0): D = (0.95 + 1.0 + 1.0) / 3 = 0.98. A shot Claude failed
counts as wrong on all its checks.

### Part 3 (next): our analyser or Gemini?

Both outputs are scored by the same code, against the same answers, on four questions from the
research:

| Criterion | The plain question | Example |
|---|---|---|
| Completeness | how much of what is in the clip was found? | 18 of the 20 cuts, words and texts → 0.9 |
| Temporal accuracy | of what was found, how much is at the right moment? | 15 of those 18 within the tolerance → 0.83 |
| Editing usefulness | could an editor work from it? Code asks five editing questions | "on which frame does the word 'harbour' start?" is answered within 5 frames |
| Understanding | did it get what is in the clip? | the content checks of Part 2 |

Plus cost and time. A **point system** shows where they differ: +1 to a system for every real thing
only it found, −1 for everything it made up. It explains the verdict; the clip-by-clip rule decides it.

## The test clips

Built by code from open-licence footage, so the truth is known by construction.

| Type | Built from | Stresses |
|---|---|---|
| Podcast | a real 4-person meeting (AMI corpus) with its word times, cut between its cameras | real speech, few cuts, who speaks |
| Action | five single-take sports clips (Wikimedia), cut into 15-24 shots, many under 1 s | very short shots, fast motion |
| Animation | Big Buck Bunny, re-cut into 9-16 shots, with a voiceover | drawn pictures, music |
| Gates | one known weakness each: fades, dissolves, flashes, timed words, sounds, 29.97 fps | the measuring tools' limits |

Part 1 used 35 clips (free). Part 2 used 9 clips, then 9 harder ones (more content checks), within a
$15 budget.

## Who checks what

No person and no AI decides a result. **Code** builds the answers, **code** scores, **code** applies
the rule, and **git** keeps the proof of order. The owner approves the decisions and can re-run every
check with one command: `uv run va lab audit`.

| Rule | Enforced by | Where |
|---|---|---|
| Nobody labels by hand | the test-clip builder writes each clip's answers at the moment it builds the clip | `analyser/lab/build.py` |
| The answers are not changed later | their fingerprint (hash) is committed; the audit recomputes it | `labels/testset-manifest.json`, `va lab audit` |
| Decide before looking | each expectation is committed to git first; the audit checks that every run started after that commit | `docs/reports/expectations.md`, `va lab audit` |
| No AI grades another AI | the scorer is plain code that compares outputs with the answers; no model is called while scoring | `analyser/lab/score.py` |
| Claude can only answer in a fixed form | its answer must fit a form with closed lists (e.g. framing is close-up, medium or wide); code checks it, asks once more, then marks it failed | `analyser/forms.py`, `analyser/steps/describe_*.py` |
| The decision rule | code counts wins, runs the sign test, weighs price and applies the guard rails | `analyser/lab/decide.py` |
| Tuning only on practice clips | thresholds are set on separate practice clips; the value and its source are written in the code | `clips/dev`, `analyser/steps/sounds.py` |
| Cost and budget | every Claude call logs tokens, images and cost; the runner stops at the budget | `run.json` of every run |
| The scorer itself is right | 87 automatic tests on cases with a known answer; they never call a paid API | `uv run pytest` |

**The audit on 2 Dec 2026 passed:** answers unchanged; all 7 comparisons (128 runs, 3 result files)
started after their expectation was committed; Claude cost logged $15.03.

**What this cannot prevent.** The same agent (Claude Code, at the owner's direction) wrote the
expectations, the code and the reports, so the safeguards are the git history and the audit, which
anyone can re-run. For three comparisons the audit can only use the time a result file was last
written, which proves less than a run's start time. Departures from the plan are listed in the
results document rather than hidden: a 5-clip check of TransNetV2 before its expectation, guard
rails added to the decision script after the first runs, and 3 cents over budget.
