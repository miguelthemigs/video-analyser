# Video Analyser: How Results Are Graded

## 1. What this document is

Lee's question after reading the plan: *how can I actually see if this is better or not, and when
am I allowed to say so?* This document answers it before any code exists. It fixes, for every
comparison in the build:

- the question and the options;
- where the truth comes from;
- the metrics, with their formulas;
- the tolerances, in frames;
- the **decision rule**, written before the run, that names a winner, a tie or a loser, and says
  how quality is traded against cost and time.

Each comparison in Parts 1 and 2 fixes a piece of the architecture that the next part builds on. A
wrong grading rule would mean building on a wrong choice, so the rules are set now and do not change
after a result is seen.

Three rules hold all the way through.

1. **Nobody labels anything by hand.** Every truth comes from code (clips built with a known
   answer), from a public dataset labelled by others, or it is not needed at all (cost, time,
   failures, agreement between runs).
2. **No AI judges or scores another AI.** Every score is a yes/no rule or a number computed in code.
3. **The frame number is the only clock.** Tolerances are in frames; seconds are derived from them.

## 2. The grading rules that every comparison shares

### 2.1 Where the truth comes from

| Source | What it gives | Examples |
|---|---|---|
| **(a) Built by code** | The truth is known because code put it there: cut frames, word start frames, text on screen, sound placement, silence, fades. The recipe writes the truth file at the same time as the clip. | §3.3: colour cuts, a 12-frame shot, a dissolve, text burned in, TTS words placed at known frames, a click track |
| **(b) Public labelled datasets** | Labels made by the dataset's own annotators or aligners, never by the owner | AMI (words with times, who speaks), SHOT (cuts in short videos), AudioSet strong, Perception Test (sound and action segments) |
| **(c) No truth needed** | Numbers that are measured, not judged | cost, seconds, failed shots, images sent, tokens, schema validity, agreement between two runs |

The truth files keep the path the plan already uses (`labels/<clip>.json`), but they are written by
the clip builder or a dataset converter, never typed in. Each file records its source
(`"construction"` or `"dataset:<name>"`) and the frame count of the video it belongs to.

### 2.2 Tolerances

Every tolerance is a whole number of frames. **T** is the tolerance for "accurate" (edit-grade).
**W** is the window for "found at all".

| Event | T (accurate) | W (found) | T in seconds at 25 / 29.97 fps |
|---|---|---|---|
| Hard cut | 2 frames | 1 s (`round(fps)` frames) | 0.08 / 0.07 s |
| Dissolve or fade (truth = middle frame) | half the transition length + 2 | 1 s | depends on the transition |
| Word start | 5 frames (3 frames on TTS clips, where the truth is exact) | matched by the WER alignment | 0.20 / 0.17 s |
| Sound or music range start and end | 10 frames | the ranges overlap | 0.40 / 0.33 s |
| Silence range start and end | 5 frames | the ranges overlap | 0.20 / 0.17 s |
| Beat | 2 frames | — | 0.08 / 0.07 s |
| Text on screen | found in an output shot that covers at least half of the text's frames | same | — |
| Short shot (< 1 s) "seen" | an output shot overlaps at least half its frames | same | — |

Truth from a forced aligner (AMI, LibriSpeech) has its own error of about 1-2 frames. On those clips
a word-start difference under 3 frames between two systems means nothing.

### 2.3 Matching and the formulas

**Matching events in time** (cuts, word starts, range starts, beats). Take every pair of a truth
frame *t* and a found frame *f* with |f − t| ≤ W. Accept pairs in order of the smallest |f − t|
(earliest *t* first on a tie), each truth and each found item used at most once.

| Metric | Formula |
|---|---|
| True positives at T | TP_T = matched pairs with \|f − t\| ≤ T |
| Precision, recall | P_T = TP_T / \|found\|,  R_T = TP_T / \|truth\| |
| F1 | F1_T = 2·P_T·R_T / (P_T + R_T), and 0 when P_T + R_T = 0 |
| Empty cases | no truth and nothing found → F1 = 1; no truth but something found → F1 = 0 and the false count is reported; truth but nothing found → F1 = 0 |
| Frame error | e = f − t over pairs matched within W. Reported: median \|e\|, mean \|e\|, max \|e\|, and mean e (the bias: always late or always early) |
| Share accurate | (pairs with \|e\| ≤ T) / (pairs matched within W) |
| Word error rate | WER = (S + D + I) / N on normalised words (lowercase, punctuation removed except apostrophes; scripts write numbers as words). S, D, I from a Levenshtein alignment; N truth words |
| Word recall | H / N, where H is the number of correct words in that alignment |
| Word-start error | \|f_start − t_start\| over correct words that have a truth time; median, and share ≤ T |
| Invented words | found words whose start falls inside a truth range with no speech of 0.5 s or more |
| Field accuracy | right / scored, per field (framing, speaker). A shot with no truth for a field is not scored on it |
| Text recall | truth texts found / truth texts. Found means every normalised token of the truth text appears in the `text_on_screen` of a matching output shot |
| Invented text | output text strings that match no truth text in that shot |
| Probe recall | probes passed / probes (§3.5) |
| Description score D (one per clip) | the mean of framing accuracy, speaker accuracy, text recall and probe recall, using only the parts that have truth in that clip |
| Cost per clip | Σ over all calls (input tokens × price in + output tokens × price out), retries and the summary included. Also given per 60 s of video, so it can be held against NFR-4 |
| Seconds per clip | wall clock from the first step to `timeline.json` written. For Gemini: from upload start to answer written |
| Shot failure rate | failed shots / shots |
| Agreement between runs | share of shots where a field has the same value in two identical runs; \|D₁ − D₂\| per clip |

### 2.4 What "failed" counts as

- **A failed shot** (rejected twice) stays in the count and scores **zero** on every field, text and
  probe of that shot. It is never left out, or failing would raise the average.
- **A failed summary** scores zero on every summary probe.
- **A run that stops** (a tool error, a Gemini answer that fails the form twice) scores zero on every
  quality metric for that clip. Its cost and time still count, and it counts as one clip failure.
- **Architecture A leaving a shot out** after its retry: that shot is failed, as above.
- **An item with an impossible time** (end ≤ start, or outside the video) is dropped, counted in
  `invalid_items`, and never repaired.
- Retries are part of cost and time. A cheap option that needs many retries pays for them.

### 2.5 Deciding with few clips: the decision rule

Every comparison names **one primary metric** before it runs. Secondary metrics are reported but
cannot decide. Some fixed numbers apply to every comparison:

- **δ (the margin)** is the smallest per-clip difference that counts. It is 0.05 for shares and F1
  unless a comparison says otherwise.
- **Guard rails from NFR-4.** An option is out if its median cost is above $0.70 per 60 s of video,
  its median time is above 180 s per 60 s, its shot failure rate is above 5%, or it has more than
  one clip failure.

**The rule (option X against option Y, primary metric M, higher is better):**

1. Per clip, compute d = M(X) − M(Y). The clip is a **win for X** if d ≥ δ, a **win for Y** if
   d ≤ −δ, and a **tie** otherwise.
2. Let n = wins(X) + wins(Y), leaving ties out. X is **clearly better** if wins(X) reaches the number
   in the table below (a one-sided sign test at 5%) **and** the mean of d over all clips is above
   zero.
3. If X is clearly better and passes the guard rails, X wins if it costs at most 2× and takes at
   most 2× as long as Y. If it costs more than 2×, X wins only if the mean of d is at least 2δ.
   Otherwise Y wins.
4. If neither is clearly better, it is a **tie**. A tie goes to the cheaper option (median cost per
   clip). If the costs are within 10% of each other, it goes to the faster one; if both are within
   10%, it goes to the Design's default.

| Non-tied clips n | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 14 | 16 | 18 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Wins needed to be "clearly better" | 5 | 6 | 7 | 7 | 8 | 9 | 9 | 10 | 11 | 12 | 13 | 15 | 17 |

With 4 or fewer non-tied clips, no winner can be declared. Next to every verdict, the report also
gives the mean of d with a 95% bootstrap interval (10,000 resamples of whole clips, fixed seed). The
interval helps explain the result, but the decision is the sign test.

**A tie does not mean "equal".** It means no difference larger than δ showed up on these clips. The
report writes "no clear difference", never "the same".

**Noise floor.** Claude and Gemini do not answer the same way twice. Before the first comparison in
Part 2, and on 6 clips per system in Part 3, the baseline is run twice with nothing changed. If two
identical runs already differ by at least δ on more than a quarter of the clips, δ is raised to the
75th percentile of those differences. Code computes this before any comparison starts. Part 1 is
deterministic, so its noise is zero.

### 2.6 Expectation first, truth frozen, no tuning on the test set

- **The expectation is committed before the run.** It goes in section 2 of the report, as the plan
  already says, with these items: the clip list and the hash of its truth files, the primary metric,
  δ, T and W, the predicted winner, and a predicted range for the main numbers. Every run records
  its start time and git commit in `run.json`. The scorer refuses a run that started before the
  expectation commit, and refuses truth files whose hash differs from the committed one.
- **Dev and test are kept apart.** Thresholds (scdet, silence, PANNs, the SigLIP cut-off) are tuned
  only on the dev clips (the recipes in §3.3, built with dev seeds). Comparisons run only on the
  test clips: the same recipes with fresh seeds, plus the dataset clips. Nothing is tuned on a test
  clip.
- **One primary metric per comparison.** About 15 decisions are made at 5% each. If there were no
  real differences anywhere, about one "clear win" would still appear by chance. Fixing the primary
  metric beforehand stops that one from being picked out afterwards.

## 3. The test set

### 3.1 Two video types

| Type | What it tests | Built from |
|---|---|---|
| **Podcast** (talking heads, little cutting) | words and their timing, who speaks, long takes, false cuts on a still scene, summary and topic | AMI Meeting Corpus video and audio, cut between cameras at known frames; synthetic composites with TTS speech |
| **Fast-cut action montage** (recommended second type) | many shots under 1 s, cuts during heavy motion, sound effects and music, short text | single-take first-person or action footage, cut by code into shots of 0.2-2 s at known frames, with sound effects and a beat track placed at known frames |

**Why a montage rather than raw GoPro.** A raw GoPro file is usually one long take. It tests false
cuts during heavy motion, but it has almost no shots to find, so it cannot show the main expected
weakness of 1 fps: short shots. A montage cut by code from single-take action footage tests both
motion and short shots, and its cuts are known by construction. Two raw single-take clips stay in
the set as zero-cut tests: a camera file with no edit has no cuts by provenance.

### 3.2 How many clips

| Set | Podcast | Fast-paced | Use |
|---|---|---|---|
| Dev (recipes in §3.3, dev seeds) | ~8 | ~8 | `pytest`, threshold tuning. Never in a comparison |
| **Test** | **12** | **12** | every comparison in Parts 1-3 |

The 12 podcast clips are 8 AMI camera-switch clips of 30-60 s (2 of them one room-view take with no
cuts) and 4 synthetic composites. The 12 fast-paced clips are 8 code-built montages of 15-30 s, 2 raw
single takes (zero cuts) and 2 real short-form videos from the SHOT test split (real editing, with
the dataset's cut labels), if its licence allows.

24 test clips is inside the 20-30 of Research v2. Per type (12 clips), a clear win needs 10 of 12
non-tied clips. Part 2 costs are estimated at roughly $60-100 in total for all runs (B twice, A,
B-1fps, B-Sonnet on 24 clips, every-frame on the 12 fast clips). The real figure comes from the logs.

### 3.3 Clip recipes (ffmpeg, truth written by the builder)

Synthetic clips are 25 fps, so one frame is exactly 40 ms and audio delays are whole milliseconds.
Two recipes are also built at 30000/1001 fps to test the clock.

| Recipe | How (ffmpeg) | Truth it writes |
|---|---|---|
| R1 Hard cuts | `color` sources, `trim=start_frame:end_frame`, `concat` | cut frames |
| R2 Cut-length sweep | shots of 1, 2, 3, 5, 8, 12, 20, 40 frames in seeded random order | cuts, short shots |
| R3 One take | `testsrc2`, 60 s, no edit | zero cuts |
| R4 Flash, no cut | `drawbox` white over full frame, `enable='between(n,a,a+1)'` | zero cuts (false-cut test) |
| R5 Pan, no cut | `crop` moving over a large still (`x='n*8'`) or `zoompan` | zero cuts |
| R6 Fade | `fade=t=out:start_frame=a:nb_frames=k`, then fade in | black range, fade frames |
| R7 Dissolve | `xfade=transition=dissolve:duration=0.48:offset=…` | cut at the middle frame, transition length |
| R8 Text | `drawtext=text='OPEN 24 HOURS':enable='between(n,a,b)'`, at a cut and in mid-shot | text, its frames, its shot |
| R9 Timed words | `say -o` one word per file, `silenceremove` start at −50 dB, `adelay=<ms>`, `amix` | every word and its start frame (exact by construction) |
| R10 Natural speech | `say` on a full script, laid on a picture | words for WER only (no times) |
| R11 Speech over music | R9 plus a CC music bed at −12 dB, with music-only stretches | words, music range, no-speech ranges (invented-word test) |
| R12 Sound effects | FSD50K CC0/CC-BY clips placed with `adelay` | effect ranges (start, and end at −40 dB) |
| R13 Silences | gaps of 0.3, 0.5, 1 and 2 s between sounds | silence ranges |
| R14 Click track | `aevalsrc` pulses at 120 BPM | beat frames |
| R15 Podcast composite | AMI close-up and room cameras, switched at known frames to the active speaker; AMI headset mix as audio; lower-third `drawtext` | cuts, words (AMI times), speaker per shot, framing set per camera, text |
| R16 Action montage | single-take action clips, `trim` + `concat` with seeded shot lengths of 0.2-2 s, at least 3 shots under 1 s; R12 effects, R14 beat, R8 text | cuts, short shots, effects, beats, text, probes |
| R17 Known content | `color` backgrounds with `drawbox` shapes in a known colour and count, R8 text, R9 sentences such as "Hi, I'm Anna" | probes: colour, count, name, text |

**Source footage must contain no cuts of its own**, or the truth is wrong. Raw camera files are
single takes by provenance. Dataset clips are cut only inside a labelled single shot. If neither is
available, a source is dropped when scdet at a very low threshold finds anything in it. This filter
removes footage that would give scdet false cuts, so it favours scdet. The report says so.

### 3.4 Public datasets (licences to be checked in `docs/licences.md` before download)

| Dataset | What it can be the truth for | Licence as found (to verify) | Source |
|---|---|---|---|
| **AMI Meeting Corpus** | real talking heads: words with times (forced alignment), who speaks when, close-up and room cameras | signals, transcripts and some annotations CC BY 4.0 (changed from an older CC BY-NC-SA 2.5); the video licence is not stated separately | groups.inf.ed.ac.uk/ami/download |
| **SHOT** (AutoShot, CVPR-W 2023) | cuts in real short-form videos: 853 videos, 11,606 shots; the test split has 200 videos checked more carefully | no licence found; the videos come from a short-video platform | github.com/wentaozhu/AutoShot |
| ClipShots | cuts and gradual transitions in YouTube/Weibo clips | no licence found | github.com/Tangshitao/ClipShots |
| RAI dataset (Baraldi et al.) | shot and scene borders in broadcast video | annotations public; video terms unclear | arXiv 1510.08893 |
| **Perception Test** (DeepMind) | real videos with sound segments (16 classes), action segments, object names | CC BY 4.0 ("all other materials") | github.com/google-deepmind/perception_test |
| **AudioSet strong labels** | sound events with exact start and end | labels CC BY 4.0; the audio is on YouTube | research.google.com/audioset/download_strong.html |
| **FSD50K** | sound-effect clips to place in R12 | CC BY 4.0 as a whole; per-clip CC0/CC-BY/CC-BY-NC/Sampling+ (use CC0 and CC-BY only) | zenodo.org/records/4060432 |
| ESC-50 | 2,000 5-second sound clips in 50 classes | CC BY-NC (ESC-10 subset CC BY) | github.com/karolpiczak/ESC-50 |
| LibriSpeech + MFA alignments | read speech with word times, to place in clips | LibriSpeech CC BY 4.0; alignments listed as CC BY 4.0 | zenodo.org/records/2619474 |
| Scaper | builds sound scenes with event times known by construction | BSD-3-Clause | github.com/justinsalamon/scaper |
| **EPIC-KITCHENS-100** | first-person (head-mounted) single takes for R16, with verb and noun action segments | CC BY-NC 4.0 | epic-kitchens.github.io |
| MovieShots | shot scale (5 classes → close-up / medium / wide) | no licence found; footage is movie trailers | movienet.github.io |
| Pexels videos | single-take action footage for R16 | Pexels licence: free use and change, no resale as is | pexels.com/license |

Non-commercial (NC) licences are fine for a school proof of concept only if `docs/licences.md` says
so. Anything unclear goes to the owner.

### 3.5 Probes and edit tasks: understanding and editing, checked by code

Instead of questions answered by a person, each clip gets **probes** and **edit tasks**, made by
code from the recipe or the dataset's labels. Their word lists are committed with the truth files,
before any run.

| Probe | Where it comes from | Passes when (code) |
|---|---|---|
| Text probe | R8 text | the text's tokens are in the right shot's `text_on_screen` |
| Name probe | R17 "Hi, I'm Anna" | "anna" is in the transcript **and** in the summary |
| Colour / count probe | R17: three red squares | `subjects` of that shot contains "red" and one of {"three", "3"} |
| Content probe | dataset class with its listed variants (EPIC noun, Perception Test object) | `location + subjects + action` contains one listed variant |
| Speaker | built in: TTS over B-roll → voiceover; AMI active-speaker close-up → on-screen person; music only → nobody | the `speaker` field equals it. AMI shots that show a listener are not scored |
| Framing set | per camera: AMI close-up → {close-up, medium}; AMI room view → {wide}; a MovieShots label mapped to 3 classes | the `framing` field is in the set |
| Topic probe (weak) | the 3 most frequent content nouns of the truth transcript | the summary contains at least one |
| People count | AMI metadata: 4 participants in the room view | the room-view shot or the summary says four or 4 |

| Edit task (asked of every system's output) | Answered by code | Right when |
|---|---|---|
| E1 Start frame of word X (a word said once) | first output word equal to X | within T of the truth |
| E2 First frame of the shot showing text Z | start of the first output shot whose text contains Z | within T_cut of the truth shot start |
| E3 List the shots shorter than 1 s | output shots shorter than `fps` frames | each truth short shot is matched, and no listed shot is a non-short truth shot |
| E4 Trim point: end of the silence before word X | output silence ending last before X | within T_silence |
| E5 Where the music starts | first output music range | within T_range |

## 4. Part 1: Measure

### 4.1 Cut detection: every frame vs 1 frame per second

- **Question.** Does cut detection need every frame, or is Gemini-style 1 fps sampling enough?
- **Options.** EF: scdet on every frame. 1fps: the same scdet on one frame per second, with the cut
  placed at the first sample after it (plan Task 12).
- **Truth.** R1, R2, R6, R7, R15 and R16 cuts, plus SHOT and AMI clips; zero-cut clips R3, R4, R5 and
  the raw takes.
- **Primary metric.** F1 at T = 2 frames, per clip, on the test clips with at least 3 truth cuts.
- **Secondary.** F1 within W (found at all), median |e|, the share of truth short shots that contain
  no sample ("unseen"), false cuts on zero-cut clips, seconds per clip.
- **Decision.** The rule in §2.5 with δ = 0.05. Part 1 costs nothing, so the trade is on time: EF is
  kept if it is clearly better and cut detection takes at most 30 s per 60 s clip; on a tie, 1fps
  wins. Zero-cut clips are a gate: more than 1 false cut on any zero-cut clip sends the scdet
  threshold back to the dev set.

### 4.2 Speech timing (a gate, not a race)

- **Question.** Are Parakeet's word times good enough to be the clock for words?
- **Truth.** R9 and R11 (exact by construction), R10 (WER only), AMI clips (forced-aligned times).
- **Pass marks.** On TTS: WER ≤ 0.05 and at least 90% of word starts within T = 3. On AMI: WER ≤ 0.30
  and at least 80% within T = 5. Invented words: at most 1 per minute of music-only or silent
  stretches.
- **If a mark fails.** The matching fallback from `docs/analysis.md` §4 is tried, decided by the
  rule in §2.5. Example: Parakeet + Silero against Parakeet, primary metric invented words per
  minute (lower is better, δ = 1). It is accepted only if WER does not get worse by more than 0.02.

### 4.3 Other gates (reported, and each one names its fallback)

| Gate | Pass mark | If it fails |
|---|---|---|
| Dissolves found (R7, recall at T = half transition + 2) | ≥ 0.5 | compare TransNetV2 with scdet using the rule |
| Effects found (R12, recall within W) | ≥ 0.7 | report it; PANNs threshold tuned on dev |
| Silence ranges (R13, start and end within 5 frames) | ≥ 0.9 | tune `silencedetect` on dev |
| Beats (R14, F1 at T = 2) | ≥ 0.9 | report it |

### 4.4 Worked example (made-up numbers)

Eleven test clips have at least 3 cuts. Per clip, F1 at 2 frames:

| | Clips EF wins (d ≥ 0.05) | Clips 1fps wins | Ties | Mean d | Seconds per clip |
|---|---|---|---|---|---|
| EF vs 1fps | 10 | 0 | 1 | +0.61 | 12 vs 3 |

n = 10 non-tied clips; 9 wins are needed and EF has 10. The mean d is above zero, so EF is clearly
better. Its 12 s is under the 30 s cap, so **every frame is kept**. The report adds: 1fps never saw
14 of 31 short shots, and its median cut error was 11 frames.

## 5. Part 2: Describe

### 5.1 Order and what stays fixed

The comparisons run in this order. Each uses the winners of the ones before it, and only one thing
changes at a time. The effort setting is medium, and the summary model is Opus for every run.

| Step | Runs | Decides |
|---|---|---|
| N | B, first-middle-last, Opus, **twice** | the noise floor (§2.5), and agreement between runs |
| 2.1 | A vs B | the architecture |
| 2.2 | 1fps vs first-middle-last; then every frame vs the winner | the frame rule |
| 2.3 | Sonnet vs Opus for the shot calls | the shot model |

**Truth for descriptions.** Speaker, text and probes are built in (§3.5). Framing comes from the
camera's framing set or a dataset label; a shot with neither is not scored on framing.

### 5.2 Architecture A vs B

- **Question.** Is one call per shot worth its cost?
- **Primary metric.** Description score D per clip (§2.3).
- **Secondary.** "Thinning": D on the first third of shots minus D on the last third (Research §4.4
  expects A's later shots to be thinner); failed shots, images, tokens, cost, seconds.
- **Decision.** The rule in §2.5 with δ = 0.05. A tie goes to the cheaper option, which is expected
  to be A. If A wins or ties, the Design is the authority, so it is changed first, with the owner,
  before Part 2 goes on.

### 5.3 Frame rule: first-middle-last vs 1 fps vs every frame

- **Question.** Do three chosen frames beat one frame a second, and what would every frame add?
- **Options.** FML (the default), 1fps (plan Task 15), EF: every frame of the shot after SigLIP 2
  removes duplicates (≥ 0.95), capped at 30 per shot. EF runs only on the 12 fast clips (short
  shots), as the upper bound.
- **Primary metric.** D per clip. **Secondary.** Shots that got no frame (expected under 1fps),
  images, tokens, cost.
- **Decision.** Two pairwise rules: 1fps against FML on 24 clips, then EF against the winner on 12
  clips. EF can only become the default if it also passes the NFR-4 guard rails.

### 5.4 Sonnet vs Opus for the shot calls

- **Question.** Sonnet is half the price ($2/$10 against $4/$20 per million tokens) and faster. Does
  it describe less well?
- **Primary metric.** D per clip. **Secondary.** Each field on its own, invented text, failure rate,
  seconds.
- **Decision.** The rule in §2.5 with δ = 0.05, plus one extra guard: Sonnet's shot failure rate may
  not be more than 2 points above Opus's. Since Sonnet is cheaper, a tie goes to Sonnet. Opus stays
  only if it is clearly better.
- Summary Sonnet vs Opus is optional, on the summary probes, with the same rule.

### 5.5 Worked example (made-up numbers, step 2.3)

24 clips, δ = 0.05 (the noise run did not raise it).

| | Opus wins | Sonnet wins | Ties | Mean d (Opus − Sonnet) | Median cost | Failed shots |
|---|---|---|---|---|---|---|
| Opus vs Sonnet | 6 | 2 | 16 | +0.02 | $0.62 vs $0.31 | 2/310 vs 3/310 |

n = 8; 7 wins are needed and Opus has 6, so neither is clearly better: a tie. The failure guard holds
(1.0% against 0.6%). A tie goes to the cheaper option: **Sonnet for the shot calls**. If Opus had won
7 of the 8, it would be clearly better at exactly 2.0× the cost, which is allowed, and Opus would
stay.

## 6. Part 3: Our analyser vs Gemini

### 6.1 Setup

Both systems get the same 24 test clips and the same five outputs to fill: ours with the settings
that won Part 2, Gemini with the current Pro model at its defaults (1 fps). Both answers are turned
into the plan's `Scoreable` shape (Task 27): Gemini's seconds become frames with `to_frame`, and ids
are given by code for both. The same code then scores both. Gemini's speech comes as segments, so
only the first word of each segment has a time. Untimed words count for WER, not for timing, and
the report gives the number of timed words for each system.

### 6.2 The four criteria (one primary number per clip each)

| Criterion | Primary per-clip number | Parts |
|---|---|---|
| Timeline completeness | mean recall within W over the event types present | cuts, words (H/N), texts, sound and music ranges, short shots seen |
| Temporal accuracy | mean over types of the share accurate (\|e\| ≤ T among found events) | cuts, word starts, range starts, beats; median \|e\| reported |
| Editing usefulness | mean of: valid-item share, shots tile the video with no gap or overlap (1/0), edit tasks right (E1-E5) | §3.5 |
| Overall understanding | probe recall (all probes, framing set and speaker included) | §3.5 |

Plus median cost and seconds per clip. The verdict for each criterion uses the rule in §2.5 with
δ = 0.05: **ours better**, **no clear difference** or **Gemini better**. It comes with the mean
difference, its 95% interval, and the same split by video type. There is no cost tie-break and no
single overall score; Research v2 answers "to what extent" criterion by criterion. Cost and time are
"better" when one median is at most 0.8× the other.

**Pass marks** (absolute, for each system, proposed): completeness ≥ 0.85; temporal ≥ 0.80 accurate
with a median cut error ≤ 2 frames; editing: 100% valid items, tiling on every clip, edit tasks
≥ 0.80; understanding ≥ 0.70; cost ≤ $0.70 and time ≤ 180 s per 60 s (NFR-4).

### 6.3 The point system, made symmetric

The meeting's idea ("a point when one caught an event the other missed") is scored against the
truth, never system against system. For each truth event e, with the same matching and tolerance for
both systems:

| Ours | Gemini | Points |
|---|---|---|
| hit | miss | +1 ours |
| miss | hit | +1 Gemini |
| hit | hit | 0 (counted as "both") |
| miss | miss | 0 (counted as "neither") |

Inventing things costs a point too. Each found item that matches no truth (a false cut, an inserted
word, invented text) is −1 for the system that made it. So:
**points(X) = Σ_e [X hit, other missed] − extras(X)**. This is done twice: once within W
(completeness) and once within T (temporal), and per event type. The event-level check is McNemar's
exact test on b = ours-only and c = Gemini-only: p = 2 · P(Binomial(b + c, ½) ≤ min(b, c)). Events
in one clip are not independent (one bad clip moves many events), so the points explain the verdict
but do not decide it. The per-clip rule decides.

### 6.4 Worked example (made-up numbers)

Cuts, within T = 2 frames, over 24 clips: 412 truth cuts.

| | Both | Ours only | Gemini only | Neither | Extras ours | Extras Gemini | Points ours | Points Gemini |
|---|---|---|---|---|---|---|---|---|
| Cuts | 120 | 251 | 9 | 32 | 14 | 21 | 251 − 14 = 237 | 9 − 21 = −12 |

Temporal accuracy per clip: ours wins 18, Gemini wins 2, 4 ties. n = 20; 15 are needed, so **ours is
better**, by a mean of +0.41 (interval +0.30 to +0.52). Overall understanding: ours 7, Gemini 9, 8
ties. n = 16, 12 needed for either side: **no clear difference**. Cost: ours $0.31, Gemini $0.05 →
Gemini better on cost.

## 7. Extra: the Mistral multimodal embedding model (placeholder)

The research is in `docs/research/mistral-embeddings.md`. Mistral Multimodal Embed ("Clipstral")
has open weights (Apache 2.0), runs on the Mac, and embeds a video as 16 frames. Grading follows the
same habits as everything above:

- **Truth by construction or dataset.** Reference sets whose class is known: content (a labelled
  action dataset; licence to check), camera movement (ffmpeg `zoompan`/`crop` moves made from public
  photos), colour look (ffmpeg filters). Leave one photo out, so a match must come from the
  property, not the picture.
- **Measured in code.** P@1 and recall@3 (is a clip of the same class at rank 1, or in the top 3);
  same-vs-different separation (ROC AUC of cosine over same-class and different-class pairs, and the
  gap between their means); the order test (zoom in against zoom out); seconds per clip.
- **Against what.** SigLIP 2 frame average (already in the stack) and a measured baseline with no AI
  (a colour histogram, optical flow).
- **Decision.** The pass marks and rule are those in the research note (e.g. content: C-video P@1
  ≥ 0.80 and ≥ SigLIP 2 + 0.05). They are committed before the run like every other expectation.
  If it replaces SigLIP 2 for duplicate frames in Part 2, that swap is a separate comparison under
  §2.5, with D as the primary metric.
- Using Clipstral to check Claude's descriptions is not allowed: that would be an AI scoring an AI.

## 8. What this many clips can and cannot show

- **It can show** large, steady differences: a method that wins on at least 10 of 12 non-tied clips
  of one type, or 17 of 24.
- **It cannot show** small advantages. A real gain of 2-3 points in F1 or D will come out as "no
  clear difference". A tie is not proof that two options are equal.
- **It cannot generalise** past these two types: talking heads in English and code-built action
  montages. Synthetic clips are cleaner than real ones, so real-world numbers will be lower.
- **The truth has its own error.** Forced alignment is off by about 1-2 frames, and SHOT's own
  expert check found about 2% wrong labels. Differences smaller than that are not meaningful.
- **Models drift.** Gemini and Claude versions change. Each report names the exact model IDs and
  run dates, and a result holds only for them.
- **Many decisions, one chance error.** With about 15 decisions, one false "clear win" is possible
  by chance. Fixing one primary metric per comparison beforehand is what keeps this honest.

## 9. Open questions for the owner

These numbers were guessed and need your OK before the first expectation is committed.

1. **Tolerances:** cut T = 2 frames, word start T = 5 (3 on TTS), sound range T = 10, silence T = 5,
   beat T = 2, W = 1 s.
2. **Margin δ = 0.05** for every share and F1, and the noise-floor rule (raise δ to the 75th
   percentile if more than a quarter of clips differ by ≥ δ between identical runs).
3. **Clip counts:** 24 test clips (12 podcast, 12 fast-cut montage) and about 16 dev clips. Is the
   Part 2 spend of roughly $60-100 acceptable?
4. **The second video type:** a code-built fast-cut action montage (plus 2 raw single takes) instead
   of raw GoPro footage. OK?
5. **Cost and time trade:** a clear winner may cost up to 2× (more only with a margin of 2δ); ties go
   to the cheaper option. Does this hold for A vs B, where a tie would pick A and change the Design?
6. **Guard rails:** NFR-4 ($0.70 and 180 s per 60 s), shot failure rate ≤ 5%, at most one clip
   failure; Sonnet's failure rate at most 2 points above Opus's.
7. **The extras penalty in the point system:** −1 per invented item, the same weight as a miss.
8. **Part 1 gates:** TTS WER ≤ 0.05; AMI WER ≤ 0.30; ≤ 1 invented word per minute; dissolve
   recall ≥ 0.5; EF time cap of 30 s.
9. **Part 3 pass marks:** completeness 0.85, temporal 0.80, editing 0.80 with 100% valid items,
   understanding 0.70.
10. **The every-frame cap** of 30 frames per shot, and running EF only on the fast clips.
11. **Datasets:** AMI, SHOT, Perception Test, FSD50K (CC0/CC-BY only), EPIC-KITCHENS (non-commercial)
    and MovieShots (no licence found). Which ones go into `docs/licences.md` first?

*Made with Claude Code (Claude Opus 5.5) at my direction. Based on Video Analyser Research (v2),
Requirements, Design and Plan, and Lee's feedback on the plan.*
