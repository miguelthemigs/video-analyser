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

**Part 1: Measure (local tools, no cost).**

| What | Number | Right when |
|---|---|---|
| Cuts | F1 at 2 frames (the deciding number) | a found cut is within 2 frames of a real one |
| Short shots | shots under 1 s that were seen at all | at least one looked-at frame falls inside |
| Speech | word error rate (WER); share of word starts on time | words match ("7" = "seven", UK = US spelling); start within 3-5 frames |
| Invented words | words found where nothing is said that match no real word | at most 1 per minute |
| Silences, effects, beats | found, and start/end on time | within 5-10 frames |

**Part 2: Describe (Claude).** The deciding number is **D per clip**: the mean of the parts the clip
has truth for. Each part is a check by code on Claude's fixed form:

| Check | Right when |
|---|---|
| Framing | the shot type matches the camera (close-up camera → close-up or medium; room camera → wide) |
| Speaker | "on-screen person", "voiceover" or "nobody" matches how the clip was built |
| Text on screen | the burned-in text appears in that shot's answer |
| Content | e.g. a title card with 3 red squares → "red" and "three"; the bike take → "bike"; the voiceover's name in the transcript |

A shot Claude fails on scores zero. It is never left out, so failing never helps.

**Part 3: Our analyser vs Gemini (next).** Four criteria from the research, each with its own
verdict: **completeness** (how much of what is in the clip was found), **temporal accuracy** (how
much of it is on time), **editing usefulness** (code asks five editing questions, such as "on which
frame does word X start?"), **understanding** (the content checks), plus cost and time. A point
system shows *where* they differ: +1 for each real event only one system found, −1 for each thing
a system made up. Same matching, same tolerance for both.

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
