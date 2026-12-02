# Video Analyser: Results and Decisions

**In one paragraph.** The Video Analyser turns a short video into `timeline.json`: shots, words
with their times, sounds, and a description of each shot. We built it, then settled every design
choice by a measured comparison, graded by code against test clips whose answers were known in
advance (see *How We Grade*). This document gives each comparison, its result, and the decision
taken. Parts 1 and 2 are done, with three follow-ups (a new cut detector, scorer fixes, and an
embedding proof of concept); Part 3 (comparing with Gemini) is next.

## The decisions

| Choice | Decision | Why, in one line |
|---|---|---|
| How cuts are found | **Every frame, on the Mac** | won 26 of 26 clips against 1 frame per second, and costs nothing |
| Which cut detector | **TransNetV2** (replaces ffmpeg scdet) | clearly better on 26 clips: no false cuts, finds dissolves; free, 3 s per clip |
| Which frames Claude sees | **First, middle and last of each shot** (near-duplicates removed) | 1 per second left 14% of shots unseen; every frame cost 1.6× for the same quality |
| How Claude is called | **A: one call for the whole video** | no clear quality difference on 18 clips, 31% cheaper |
| Which model describes shots | **Sonnet** | no clear quality difference on 18 clips, 44% cheaper |
| Which model writes the summary | **Opus** (unchanged) | not compared |
| Embeddings for reference matching | **Not adopted** | at chance on camera moves; a measurement did far better |
| Quality mode | **B + Opus** kept as an option (`--arch b --shot-model claude-opus-5-5`) | the few clips that did differ all favoured it |

**The result of these choices**, on the same 17 clips:

| | Old default (B + Opus) | **New default (A + Sonnet)** |
|---|---|---|
| Quality D (mean) | 0.987 | 0.932 |
| Claude cost per minute of video (median) | $0.68 | **$0.27** (−60%) |
| Cost per minute, fast-cut action | $1.29 (over the $0.70 limit) | **$0.46** (under) |
| Time per 20 s clip | 14 s | 20 s |

Total Claude spend for all comparisons: **$15.03 for 91 runs** (3 cents over the $15 budget: the
budget guard checks before each run, so the last run went past it).

## Part 1: Measure (local tools, $0)

**Compared:** finding cuts by looking at **every frame** vs **1 frame per second** (how Gemini
looks), on 26 clips with cuts. **Deciding number:** F1 at 2 frames.

<div class="diagram">FIG:cuts-action-02</div>

*One action clip with 21 shots. Every frame finds 20 of 21 cuts on the exact frame. At 1 frame per
second most cuts are late or merged, and 5 of the 12 shots under 1 s are never seen (yellow).*

| | Podcast | Action | Animation |
|---|---|---|---|
| Every frame: cuts on the right frame | **41 of 41** | **157 of 173** | **96 of 104** |
| 1 fps: cuts on the right frame | 3 of 41 | 5 of 173 | 12 of 104 |
| 1 fps: cuts found at all (within 1 s) | 40 of 41 | 34 of 173 | 55 of 104 |
| Shots under 1 s that 1 fps never sees | – | 40 of 107 | 11 of 37 |

**Verdict: every frame, clearly** (26 wins of 26, 18 needed; mean F1 0.94 vs 0.08). Price is not a
trade-off here: it runs on the Mac in 0.2 s per clip.

**The measuring tools' own checks.** Passed: no false cuts on single takes and pans; the frame
clock exact on a 29.97 fps clip; silences of 0.3-2 s; speech on the real meeting (word error rate
0.24, 96% of words on time). Failed: fades, dissolves and 1-frame shots (the cut detector sees hard
cuts only); a white flash counted as two cuts; short sound effects (found 3 of 18); one click track.

**Follow-up 1: a better cut detector.** The research's fallback, **TransNetV2** (a small learned
model, MIT licence, default threshold, untuned), against scdet on the same 26 clips:

| | TransNetV2 | scdet |
|---|---|---|
| Action: cuts on the right frame | **168 of 173, 0 false** | 157 of 173, 10 false |
| Podcast; animation | 41 of 41; 96 of 104 | the same |
| Dissolve; fade; white flash | **found**; found (8 frames late); **no false cut** | missed; missed; 2 false cuts |
| Time per 20 s clip | 3.2 s | 0.2 s |

**Verdict: TransNetV2, clearly** (6 clip wins, 0 losses, 20 ties; both free and fast). I expected
it to be slightly worse on hard cuts; it was better. It is now the pipeline's cut step. (While
checking the wrapper I ran it on 5 of the clips before committing the expectation; the expectation
says so.)

**Follow-up 2: fixing what the checks got wrong.** Three fixes, each committed before re-scoring:
the word check now treats "7" as "seven" and "Harbor" as "harbour"; a word counts as "invented"
only if it matches no real word; the sound threshold was tuned on 6 practice clips (0.10, was 0.30).
Re-scoring then showed a real bug: merge dropped a word whose middle fell in a silence, and the
speech model stretches a sentence's last word into the silence after it. Now a word is dropped only
when at least 80% of it is silent.

| Check | First score | After the fixes |
|---|---|---|
| Computer voice, word error rate (≤ 0.05) | 0.079 | **0.040** ✅ |
| Invented words (≤ 1 per minute) | 17 words | **0** ✅ |
| Real meeting, word error rate | 0.244 | **0.212** |
| Sound effects found (≥ 70%) | 3 of 18 | 8 of 18 (44%) ❌ |

## Part 2: Describe (Claude)

Each comparison changed one thing. **Deciding number:** D, the share of description checks right
per clip (framing, who speaks, burned-in text, content such as "3 red squares" or "a bike").

<div class="diagram">FIG:price-quality</div>

*Price against quality on the same 17 clips (1 frame/s: the first 9 only). Up and left is better.
The cheaper settings sit lower, but on too few clips to be "clearly" worse. B + Opus costs $1.29 per
minute on fast-cut action, over the limit; A + Sonnet costs $0.46.*

| # | We compared | Clips (won / won / tie) | Cost per clip | Verdict by the rule |
|---|---|---|---|---|
| 1 | The same run twice | identical D on 9 of 9 | – | Claude is stable; the 5-point margin stands |
| 2 | 3 frames vs **1 per second** | 0 / 0 / 9 | $0.23 vs $0.19 | **3 frames**: 1 per second fails 14% of shots (limit 5%) |
| 3 | 3 frames vs **every frame** (2 action clips) | 0 / 0 / 2 | $0.43 vs $0.69 | **3 frames**: same quality, 1.6× the price |
| 4 | **B** (per shot) vs **A** (one call), 18 clips | B 3 / A 0 / 15 | $0.21 vs $0.14 | **A**: no clear difference, cheaper |
| 5 | **Opus** vs **Sonnet** (with B), 18 clips | Opus 4 / 0 / 14 | $0.21 vs $0.12 | **Sonnet**: no clear difference, cheaper |
| 6 | **A + Opus** vs **A + Sonnet**, 17 clips | Opus 2 / 0 / 15 | $0.15 vs $0.08 | **Sonnet**: no clear difference, cheaper |

**How 4-6 were decided.** The first 9 clips were too easy: the old default scored 0.95-1.0 on all
of them, so nothing could separate. We built 9 harder clips (two title cards with up to 5 squares,
more texts, and a content check on every action shot, such as "the bike take must be described as
a bike") and committed to deciding on all 18 together. The harder clips **also** ended in ties: all
settings passed almost every check. Every clip that did differ favoured Opus or B, but never enough
clips to pass the 5-win line, so by the rule the cheaper option wins. Comparison 6 checked the
combination before adopting it, as the grading order requires.

**Where the cheap setting is weaker.** Against the old default it makes 13 more mistakes over 17
clips. 9 are on the podcast's wide room shots: who speaks there, and counting the four people (a few
pixels tall at 352×288). The other 4 are on action clips: 3 speaker labels and 1 content check.

## Follow-up 3: Mistral embeddings (proof of concept, local, $0)

**The idea (from the supervisor).** Turn a video into a vector, keep reference clips (a wanted camera
move, a colour look) in a store, and find the closest reference for a new clip. **Tested:**
Mistral Multimodal Embed (video vectors from 16 frames) against SigLIP 2 (already in the analyser)
and against a plain measurement with no AI. 140 clips built by code with known properties; each
clip is matched against references made from *other* pictures, so a match must come from the
property, not the picture. P@1 = how often the closest reference has the same property.

| Property (classes) | Mistral video | Mistral image average | SigLIP 2 | Measurement, no AI |
|---|---|---|---|---|
| Content: bike, surf, skate, kite, cartoon, meeting (6) | 1.00 | 1.00 | 1.00 | – |
| Camera move: static, pans, zoom in/out (5) | 0.32 | 0.30 | 0.28 | **0.88** (optical flow) |
| Zoom in vs zoom out (order test) | 0.50 | 0.60 | 0.50 | **1.00** |
| Colour look: b&w, sepia, warm, cool… (6) | 0.65 | **0.90** | 0.68 | 0.83 (histogram) |

**Verdict against the committed pass marks: 3 of 4 fail.** Content is too easy to separate (all
1.00); camera movement is at chance for every embedding, including Mistral's video vector, which
was built to see frame order; on colour the video vector loses to a histogram. Speed passes (1.5 s per
clip). **Decision: not adopted.** For "does this clip have the camera move or look I want?", a
measurement does it better: optical flow for movement, a histogram (or Mistral's image average) for
colour. Embeddings stay a candidate for one thing only: searching a library of past runs by content.

## What we learned

1. **What 1 fps loses is sampling, not intelligence.** It still finds 98% of the podcast's cuts
   (half a second late) but only 20% of the action cuts. Measuring every frame locally is free; we
   pay only for the 3 frames per shot Claude sees.
2. **More frames is not better.** Every frame cost 1.6× for no gain; 1 per second dropped shots.
   Three chosen frames per shot is the right point on the price-quality curve.
3. **Cost follows the number of shots, not the length.** A 20 s action clip with 22 shots cost
   $0.42 with B + Opus, a podcast $0.06. A + Sonnet brings every type under the limit.
4. **Claude believes the measurements it is given.** On the first 9 clips, 5 of the old default's 7 speaker errors came
   from the speech model starting a sentence's first word 0.25 s early, so the word was given to the
   shot before, and Claude called that shot "voiceover".
5. **Measure before you embed.** A plain optical-flow measurement told camera moves apart 88% of the
   time and zoom direction every time; every embedding, Mistral's video vector included, was at
   chance. Embeddings describe *what* is in a picture, not *how* it was filmed.
6. **A test must be hard enough to separate.** Even the harder clips were mostly solved by every
   setting. "Not shown to be worse" is all 18 clips can say; harder checks (small objects, counts,
   small text, actions) are needed before trusting the cheap setting on difficult footage.

## Problems found along the way

| Problem | What was done |
|---|---|
| Joining shots from different sources restarted ffmpeg's frame counter, so texts landed on the wrong shot | caught by a frame-count check and contact sheets before any comparison; fixed |
| The cut detector missed a red→green cut (same brightness) | a real limit, noted |
| The speech model writes "7" for "seven" and starts first words early; the "invented words" check counted those | reported as scored; scorer fixes listed for Part 3 |
| Sending every frame to the frame extractor ran ffmpeg out of memory | frames are now selected as ranges |
| Merge threw away real first and last words (the speech model's timing at sentence edges) | a word is dropped only when ≥ 80% of it is silent |
| My first Part 2 decision script left out the guard rails | added before deciding; it changed one verdict (1 per second is out) |

## Next: Part 3

1. **Gemini Pro** on the same clips, graded on the four criteria (completeness, temporal accuracy,
   editing usefulness, understanding) and the point system; our side runs the new default. Needs a
   new Claude budget for our side and the owner's go.
2. Harder description checks (small objects, counts, small text, actions) before trusting the cheap
   setting on difficult footage.
3. Silero VAD for speech edges; sound effects are still under their gate.
4. If reference matching (camera move, look) is wanted, build it on measurements (optical flow,
   colour histogram), not embeddings.
5. The server and the four screens.
