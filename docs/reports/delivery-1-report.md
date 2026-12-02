# Video Analyser: Delivery 1 Report

Parts 1 and 2 built, tested and compared. Part 3 is next. Every number here was computed by code
against answers that code also built; nobody labelled a clip by hand and no AI scored an AI. The
rules are the ones in `5 - Video Analyser Grading`, and each expectation was committed before
its run (`docs/reports/expectations.md`).

## At a glance

| Part | We compared | Winner by the rule | Why (quality vs price) |
|---|---|---|---|
| 1 | Cuts on **every frame** vs **1 frame per second** | **Every frame** | won 26 of 26 clips (mean F1 0.94 vs 0.08); costs nothing extra: it runs locally in 0.2 s |
| 2 | Same run **twice** (noise) | – | identical scores on all 9 clips, so the 5-point margin stands |
| 2 | **B** (one call per shot) vs **A** (one call) | **A, by price: goes to the owner** | A won no clip and B won 3, but 3 is not enough to be "clear"; A is 34% cheaper |
| 2 | **3 chosen frames** vs **1 frame per second** | **3 chosen frames** | 1 fps fails 14% of shots (no frame at all), over the 5% limit |
| 2 | **Every frame** to Claude vs 3 chosen frames | **3 chosen frames** | same quality at 1.6× the price |
| 2 | **Sonnet** vs **Opus** for the shots | **Sonnet, by price** | Opus never lost and won 4 clips (+6 points on average), not "clear" on 9 clips; Sonnet is 46% cheaper |
| 3 | Our analyser vs **Gemini** | next step | – |

Claude spent **$9.94 of the $15 budget** on 47 real runs. Part 1 cost nothing.

**How to read a verdict.** Per clip, one option wins if its score is at least 5 points higher; a
smaller gap is a tie. An option is *clearly better* only if it wins enough clips that luck is an
unlikely explanation (for example 8 of 9, or 18 of 26). If nobody is clearly better, the cheaper
option wins. The verdicts below are from that rule alone.

## What was built, and how

- **One command:** `va analyse <video>` turns a video of up to 60 s into `runs/<id>/timeline.json`:
  shots, transcript with frame times, music/effects/silences/loudness/beats, each shot described by
  Claude, and a summary. Every step writes its own file; every Claude call logs tokens, cost and time.
- **Pipeline:** LangGraph. `prepare` (constant frame rate, refuses > 60 s) → ffmpeg, Parakeet,
  PANNs and librosa **at the same time** → `merge` (shots are the spine) → `frames` (first, middle,
  last per shot, near-duplicates removed with SigLIP 2) → **one Claude call per shot, all in
  parallel** → `summary` → `end`. The frame number is the only clock; Claude never writes a time.
- **Checks in code:** every Claude answer is a fixed form (Pydantic). A wrong shot id or an empty
  field is asked once more; a second failure marks the shot `failed` and the run goes on.
- **Tests:** 81 automatic tests (fakes for Claude: tests never call the paid API).
- **Lab:** a test-set builder that cuts real open-licence footage into clips **at known frames**, and
  writes the answers next to each clip: cuts, every word's start frame, effects, silences, beats,
  burned-in texts, who speaks per shot, and a few content checks (a title card with *N* squares of
  one colour; "Hi, I'm Sofia" in the voiceover; four people in the room view). Then a scorer and the
  decision rule, both pure code.

**The test set (35 clips, 20 s each).**

| Type | Built from | What it stresses |
|---|---|---|
| Podcast × 8 | a real 4-person meeting (AMI corpus, CC BY 4.0) with its hand-made word times, cut between its close-up and room cameras | real speech, few cuts, who speaks |
| Action × 8 | five single-take sports clips (Wikimedia Commons, CC BY-SA), cut into 21-24 shots, 10-17 of them under 1 s | many very short shots, fast motion |
| Animation × 8 | Big Buck Bunny (Blender Foundation, CC BY 3.0), cut-free stretches re-cut into 12-16 shots | drawn pictures, music, a voiceover |
| Gates × 11 | cut-length sweep, zero-cut takes, flash, pan, fade, dissolve, timed words, speech over music, sounds, 29.97 fps | one known weakness each |

## Part 1: Measure (no Claude, $0)

**We compared:** cut detection on **every frame** against the same detector on **1 frame per second**
(Gemini's way of looking). **Deciding number:** F1 at 2 frames per clip (a found cut counts only if
it is within 2 frames of a real one).

<div class="diagram">FIG:cuts-action-02</div>

*One action clip (`action-02`, 21 shots). Every frame finds 20 of 21 cuts on the exact frame. At
1 frame per second, most cuts are found late or merged with the next one, and 5 of its 12 shots
under 1 s are never seen at all (yellow).*

| | Podcast | Action | Animation |
|---|---|---|---|
| Real cuts | 41 | 173 | 104 |
| **Every frame:** cuts on the right frame (±2) | **41 (100%)** | **157 (91%)**, 10 false | **96 (92%)**, 0 false |
| **1 fps:** cuts on the right frame (±2) | 3 (7%) | 5 (3%) | 12 (12%) |
| 1 fps: cuts found at all (within 1 s) | 40 (98%) | 34 (20%) | 55 (53%) |
| 1 fps: typical error of a found cut | 14.5 frames (0.6 s) | 8.5 frames | 9 frames |
| Shots under 1 s that 1 fps never sees | – (none) | 40 of 107 | 11 of 37 |

**Verdict: every frame, clearly.** It won **26 of 26** clips with cuts (18 needed), by a mean of
**+0.86 F1** (95% interval +0.81 to +0.90), at 0.2 s per clip, far under the 30 s cap. Expected:
yes, but 1 fps did even worse than I expected on action (it finds only 1 cut in 5 at all, because
2-3 cuts often fall inside one second).

**The gates** (pass marks from the grading document, judged as committed):

| Gate | Result | |
|---|---|---|
| No false cuts on one take, a still room, a pan | 0, 0, 0 | ✅ |
| 29.97 fps clip: found cuts on the exact frame | 3 of 3 exact, bias 0 frames | ✅ clock holds (2 false cuts on whip pans, 1 miss) |
| White flash (2 frames) | 2 false cuts | ❌ expected |
| Fade through black; dissolve | neither found | ❌ expected: scdet only sees hard cuts |
| 1-frame shot in the sweep | missed | ❌ |
| Words, AMI meeting (WER ≤ 0.30; ≥ 80% of starts within 5 frames) | WER 0.24 (0.18-0.39); 96% within 5 | ✅ (2 of 8 clips above 0.30) |
| Words, computer voice (WER ≤ 0.05; ≥ 90% within 3 frames) | WER 0.08; 73% within 3 | ❌ see below |
| Invented words (≤ 1 per minute) | 3.7 per minute as scored | ❌ as scored, but none were invented (below) |
| Silences 0.3-2 s (start and end within 5 frames) | 4 of 4 on the gate, 8 of 8 in action clips | ✅ |
| Effects found (≥ 70%) | 1 of 3 on the gate, 2 of 15 in action clips | ❌ |
| Beats on a click track (F1 ≥ 0.9) | 0.94 on action clips, 0.67 on the gate | ❌ on the gate |

**What I learned in Part 1.**

1. **Sampling, not intelligence, is what 1 fps loses.** On the podcast (cuts every 3-5 s) 1 fps
   still finds 98% of cuts, only half a second late. On action montages it finds 20%, and a third of
   the short shots simply never exist for it. The editing question "where exactly is the cut?" can
   only be answered by looking at every frame.
2. **Parakeet starts the first word of a sentence about 6 frames (0.25 s) early, every time.** All
   "invented" words were that first word, landing in the silence just before the voice. The rule as
   written counts it; the fix (count only words the alignment cannot match) is for Part 3.
3. **Written forms cost WER.** Of 3 errors on the clean voice, two are "Seven" → "7" and "harbour" →
   "Harbor". The scorer was not changed after seeing this; it is a fix to make before the next run.
4. **scdet is a hard-cut detector.** Fades, dissolves and 1-frame shots are where it fails; the
   research's fallback (TransNetV2) is the next thing to compare.
5. **The default thresholds of PANNs miss short synthetic effects**; they are to be tuned on
   practice clips only, never on the test clips.
6. **The test set itself had a bug that the checks caught.** Joining shots from different sources
   restarted ffmpeg's frame counter at each join, so a burned-in text landed on the wrong shot. A
   frame-count check per clip and a look at contact sheets found it before any comparison ran.

## Part 2: Describe (Claude, $9.94)

**Set-up.** 9 clips (3 podcast, 3 action, 3 animation; 121 shots). Every run measures, picks
frames, calls Claude and writes `timeline.json`. **Deciding number:** the description score **D**
per clip: the share right of framing (podcast), who speaks, the burned-in texts, and the content
checks (colour and count of the squares, the voiceover name, four people in the room view). One
thing changes per comparison; effort is "medium" everywhere.

<div class="diagram">FIG:price-quality</div>

*Quality against price. Up and left is better. The design point (B, Opus, 3 frames) is the best
quality, and the most expensive one that stays inside the cost limit. Every-frame is not drawn
(2 action clips only): same quality as B at $2.06 per minute.*

**Step N. The same run twice.** Same settings, same clips: **D was identical on all 9 clips**. The
words Claude writes differ, but the checks give the same answer. So the 5-point margin stays.

**Step 2.1. B (one Claude call per shot) vs A (one call for the whole video).**

| | B: per shot | A: one call |
|---|---|---|
| Quality D (mean) | **0.987** | 0.947 |
| Clips won | **3** (all podcast) | 0 |
| Speaker right | **109/116** | 103/116 |
| Cost per clip (median) | $0.23 | **$0.16** (−34%) |
| Time per clip | **15 s** (parallel) | 24 s (one long call) |
| Later shots "thinner" (Research §4.4)? | – | no: the same on the action clips |

**By the rule: A**, because only 3 clips differ (5 are needed for a winner) and A is cheaper.
The 3 losses are all the same kind: A called the people in the wide room shots "voiceover"
because they are a few pixels tall. The grading says a win for A changes the Design, so **this
goes to the owner**. My advice: B never lost a clip, and with a near-perfect score on most clips
this test cannot separate them; re-run it on 9 harder clips (about $4) before changing the design.

**Step 2.2. Which frames Claude sees: first-middle-last vs 1 per second.**

| | 3 chosen frames | 1 per second |
|---|---|---|
| Shots with no frame at all | **0** | 17 of 121 (all under 1 s) |
| Quality D (mean) | **0.987** | 0.967 |
| Images sent | 201 | 124 |
| Cost per clip | $0.23 | **$0.19** (−17%) |

**Winner: 3 chosen frames.** 1 fps is out: 14% of its shots fail (the limit is 5%). D alone barely
moves (−0.02), because one undescribed shot is a small part of a clip's score. That is why the
failure limit exists.

**Step 2.2b. Every frame to Claude (2 action clips).** 2.4× the images after duplicates were removed
(183 vs 77), **the same D (0.969), 1.6× the cost** ($2.06 vs $1.29 per minute). **Winner: 3
chosen frames.** More frames of the same shot add nothing to these forms.

**Step 2.3. Sonnet vs Opus for the shot calls** (summary stays Opus).

| | Opus | Sonnet |
|---|---|---|
| Quality D (mean) | **0.987** | 0.928 |
| Clips won | **4** | 0 |
| Mean difference | +0.058 (95% interval +0.01 to +0.11) | |
| Cost per clip (median) | $0.23 | **$0.12** (−46%) |
| Action clips, cost per minute | $1.28 (over the $0.70 limit) | **$0.68** (under) |
| Failed shots | 0 | 0 |

**By the rule: Sonnet**, on price: Opus never lost a clip and averages 6 points higher, but 4
clips is one short of the 5 needed. **Price against quality:** Sonnet saves about $0.11 per 20 s
for about 6 points of D. It is also the only setting that keeps fast-cut action under the NFR-4
cost limit.

**What I learned in Part 2.**

1. **Price and quality point the same way everywhere except one place.** Fewer, better-chosen
   frames (3 per shot) beat both fewer (1 fps: shots go missing) and more (every frame: same
   quality, higher price). The only real trade is the model: Opus is better, Sonnet is half the price.
2. **The test is near its ceiling.** The design setting scores 0.95-1.0 on every clip, so most
   comparisons end in a tie and the rule gives them to the cheaper option. The verdicts for A and
   Sonnet are "not shown to be worse", not "as good". The probes need to be harder (more content
   checks per shot, objects in real footage) before Part 3.
3. **Fast-cut video breaks the cost limit.** With Opus and one call per shot, a 20 s action clip
   with 21-24 shots costs $0.42 ($1.28 per minute, the limit is $0.70). Podcasts cost $0.06.
   Cost follows the number of shots, not the length.
4. **Claude trusts the measurements it is given.** 5 of B's 7 speaker errors are shots at the edge
   of the voiceover: Parakeet starts the first word early or lets the last one run on, the word is
   given to the neighbouring shot, and Claude calls that shot "voiceover". A measurement error
   becomes a description error. (The other two: a skater on screen while the voice talks was called
   "on-screen person", and a 5-frame shot right after the voice was called "voiceover".)
5. **Truth built by code has blind spots.** In wide room shots the "right" speaker label is
   debatable; A and Sonnet both chose "voiceover" there.
6. **Stable.** The same run twice gave the same scores on every clip; no shot failed in any of the
   47 runs except for missing frames under 1 fps.

## Part 3: Compare with Gemini (next)

Built and ready to reuse: the test set with its truth, the scorer, the decision rule, and the
cost and time logs. Next, in this order:

1. **Owner decisions first:** A or B (step 2.1), Sonnet or Opus (step 2.3). The rule's picks are
   A and Sonnet; my advice is to re-run both on 9 harder clips first (about $4).
2. **Fixes found in Parts 1-2,** before any new comparison: numbers and spellings in the WER
   normaliser; "invented" counts only words that match nothing; PANNs thresholds tuned on practice
   clips; harder description checks; a clearer speaker rule for wide shots.
3. **Gemini runner (Gemini Pro at its default settings, the owner's choice),** with the same five
   outputs; both systems go through one scoring shape and the **four criteria** of Research v2
   (completeness, temporal accuracy, editing usefulness, understanding), plus the point system.
4. **Mistral Multimodal Embed** proof of concept (local, $0; `docs/research/mistral-embeddings.md`).
5. **TransNetV2** against scdet on fades, dissolves and 1-frame shots (Part 1's failed gates).
6. The **server and four screens** (Console & Tape), last.

## Decisions I made along the way

| Decision | Why |
|---|---|
| Truth built by code from open-licence footage (AMI, Wikimedia, Big Buck Bunny) | the owner does not hand-label; real pictures and real speech, but cuts, texts and voices at known frames |
| Three video types: podcast, action, animation | the owner's request; they stress speech, short shots and drawn pictures |
| Part 2 on 9 clips, every-frame on 2 | the $15 budget; 47 runs cost $9.94 |
| The grading's proposed numbers used as they stand (±2 frames, 5-point margin, 5% failure limit) | the owner had not changed them; nothing was tuned after a result |
| Name checks accept common spellings (Sofia/Sophia) | added and committed before any Claude call |
| No server-side model fallback | a silent model switch would spoil the model comparison |
| Guard rails added to the Part 2 decision script after the runs | they were in the grading document from the start; my first script left them out. It changed one verdict (1 fps) |
| Part 3 left as the next step | the owner's choice |

## Problems found, and what was done

| Problem | Fix |
|---|---|
| Homebrew belongs to another macOS user; `brew install ffmpeg` failed | ffmpeg 9.1 from conda-forge in `~/.local` |
| scdet missed a red→green cut (same brightness) | test colours with different brightness; a real limit to remember |
| Joined shots restarted ffmpeg's frame counter, so texts landed on the wrong shot | same colour tags on every shot; texts burned per shot; frame count checked per clip |
| librosa tempo came out 117.5 for 120 BPM | tempo from the mean beat interval |
| Every-frame extraction ran ffmpeg out of memory | runs of frames selected as ranges |
| Parakeet's early first word; "7" vs "seven" | reported as found; scorer fixes listed for Part 3 |
| My first Part 2 decision script left out the grading's guard rails | added before writing up; it changed the 1 fps verdict |

