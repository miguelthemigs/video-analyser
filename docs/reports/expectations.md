# Expectations, written before each comparison runs

The commit date of each section is the proof that it came before the numbers. The rules and the
numbers they are judged by are in `docs/evaluation/grading.md` (the proposed values are used as they
stand; the owner has not changed any).

## Part 1: Measure (committed before any Part 1 run)

**Test set.** 35 clips built by code (`clips/testset/`, truth files next to them): 8 podcast clips
(AMI meeting ES2002a, cut between its cameras), 8 action montages, 8 animation montages (Big Buck
Bunny), and 11 gate clips (cut-length sweep, three zero-cut takes, a white flash, a pan, a fade, a
dissolve, timed words, speech over music, sounds/silences/clicks, a 29.97 fps clip). All 20 s.

**Comparison 1: cuts on every frame (EF) vs 1 frame per second (1fps).** Primary metric F1 at 2
frames, per clip, on the 26 clips with at least 3 cuts.

| | Expected |
|---|---|
| Winner | EF, clearly (it should win every clip that has cuts) |
| EF F1 at 2 frames | about 0.9 (podcast and sweep near 1.0; action lower: fast motion and similar-looking water shots) |
| 1fps F1 at 2 frames | about 0.1: a cut is reported at the next sampled frame, so only cuts that fall within 2 frames before a sample can be accurate (3 in 25) |
| 1fps median error of found cuts | about 12 frames (half a second) |
| 1fps found at all (within 1 s) | action about 0.5 (often two cuts in one second), animation about 0.8, podcast about 0.95 |
| Short shots (< 1 s) that 1fps never sees | about half of them |
| EF time | well under the 30 s cap per clip |

**Gates (pass marks from the grading document).**

| Gate | Pass mark | Expected |
|---|---|---|
| Zero-cut clips: at most 1 false cut each | ≤ 1 | one take and pan pass; **the white flash fails** (scdet sees two big changes) |
| Dissolve found (within half the transition + 2 frames) | recall ≥ 0.5 | **fails or barely passes**: scdet is built for hard cuts |
| Words on clean computer speech | WER ≤ 0.05, ≥ 90% of starts within 3 frames | WER passes; starts about 85-95% (Parakeet times come in 2-frame steps) |
| Words on the AMI meeting | WER ≤ 0.30, ≥ 80% of starts within 5 frames | around the line: WER 0.2-0.35 (overlapping talk, "um", "uh-huh") |
| Invented words over music or silence | ≤ 1 per minute | passes |
| Effects found (within 1 s) | ≥ 0.7 | beeps found; the noise burst may be tagged or not |
| Silences (start and end within 5 frames) | ≥ 0.9 | the 0.5-2 s gaps pass; the 0.3 s gap sits on the detector's own limit and may be missed |
| Beats on the click track (F1 at 2 frames) | ≥ 0.9 | passes |
| 29.97 fps clip: cuts on the right frame | all within 2 frames | passes |

**What would surprise me.** 1fps winning any clip with cuts; EF missing cuts on the podcast; any
frame count of a run not matching its truth file.

## Part 2: Describe (committed before any Claude call)

**Budget.** $15 in total (the owner's limit). That buys about 9 test clips per comparison: 3
podcast, 3 action, 3 animation (seeds 00-02), 20 s each. With 9 clips a winner needs 8 of 9
non-tied clips (or 5 of 5, 6 of 6, 7 of 8): only big, steady differences can show.

**Primary metric.** The description score D per clip (grading §2.3): the mean of framing accuracy
(podcast only, from the camera), speaker accuracy, on-screen text found, and the probes (colour and
count of the squares on the title card, the voiceover name in transcript and summary, four people in
the room view). A failed shot scores zero. Everything is checked by code.

**Change made before any Part 2 run:** the name probes accept the usual spellings (Sofia/Sophia,
Tomas/Thomas, Lucas/Lukas, Anna/Ana/Ann, Maria/Mariah, Daniel/Danielle), because speech-to-text may
write either; the truth hash was re-frozen (`labels/testset-manifest.json`, `truth_hash_part2`).

| Step | Comparison | Expected |
|---|---|---|
| N | B (Opus, first-middle-last) run twice, nothing changed | D differs by less than 0.05 on most clips; δ stays 0.05 |
| 2.1 | A (one call) vs B (one call per shot) | B a little better on the action clips (about 20 shots in one call), equal on the podcast (5-7 shots). Not enough for "clearly better" on 9 clips. A is cheaper, so **the rule may pick A**; that would go to the owner before the Design changes (grading §5.2). |
| 2.2 | 1 fps vs first-middle-last | 1 fps leaves about a third of the action shots and a quarter of the animation shots with no frame, so they fail: **first-middle-last clearly better** on action and animation, tie on podcast |
| 2.2b | every frame vs the winner, on the 2-3 fast clips only | no clear difference at several times the images and cost: the winner stays |
| 2.3 | Sonnet vs Opus for the shot calls (summary stays Opus) | no clear difference; Sonnet costs half, so **Sonnet wins the tie**; its failure rate within 2 points of Opus |

**Levels I expect for B with Opus.** Speaker right on about 85% of scored shots (the voiceover is
given as text per shot, which helps); burned-in text found about 90%; the squares' colour about 95%
and their count about 85%; the name about 80% (it depends on Parakeet spelling it); people in the
room view about 50% (the people are small at 352x288). Cost about $0.3-0.5 per action clip (20+
calls) and under $0.10 per podcast clip.

**What would surprise me.** A beating B on the action clips; Sonnet clearly worse than Opus; any
shot failing twice for a reason other than "no frame".

## Part 2 re-run on harder clips (committed before any of its runs)

**Why.** The first Part 2 run was near its ceiling (B scored 0.95-1.0 everywhere), so A vs B and
Sonnet vs Opus ended "no clear difference" and went to the cheaper option. The owner asked for a
re-run on harder clips and for me to make the decision.

**The harder clips** (`clips/testset-hard/`, 9 clips of 15 s: action, animation, podcast, seeds
10-12): two title cards per montage (2-5 squares, six colours), two lower-third texts, and on every
action footage shot a **content check from the source** (the bike take must be described with
"bike/biker/…", the surf take with "surf/wave/…", the skate takes with "skate/ramp/…", the kite
take with "kite/windsurf/…"). Podcast: the speaker's role (from AMI's metadata) under every
close-up after the first; who speaks is **not scored on wide room shots** (people a few pixels
tall; the first run showed this label is debatable). Truth hash: `truth_hash_hard` in
`labels/testset-manifest.json`.

**Runs.** B (Opus, per shot), A (Opus, one call), B-Sonnet (Sonnet shots, Opus summary), first-
middle-last frames, effort medium. Budget: what is left of the $15 (about $4.90).

**Decision rule, fixed now.** The same rule (δ = 0.05, sign test, cost, guard rails), applied to
**all 18 clips** (the 9 first-run clips and the 9 hard clips, each paired clip by clip). The hard
set alone is reported too.

| Comparison | Expected on the hard clips | Expected verdict on 18 clips |
|---|---|---|
| A vs B | B better on action (16 content checks per clip in one call is where A should slip), tie on podcast and animation | B wins 3-6 clips, A 0-1: **possibly still not "clear"**; if not clear, A on price |
| Sonnet vs Opus | Opus better on counts (5 squares) and content | Opus wins 5-8 clips: **likely "clearly better"**; at less than 2× the price, Opus stays |

**How I will decide as the owner.** I follow the rule. If the rule picks the cheaper option only
because too few clips differ, but every clip that differs favours the other option, I will say so
and still take the rule's answer unless that option breaks a guard rail.

### Addendum: A with Sonnet (committed before its runs)

On 18 clips the rule picked A over B and Sonnet over Opus, each against the B + Opus baseline. The
grading order (§5.1) says each step builds on the winner before it, so the last check is **A + Opus
vs A + Sonnet**. It runs on the 9 first-run clips first (that is where A and Sonnet differed), then
the 9 hard clips, inside the $1.34 left; the runner stops at the budget. Same rule. Expected: no
clear difference; Sonnet wins on price; if A + Sonnet breaks a guard rail or loses clearly, the
setting stays A + Opus.

## Part 1 re-scored with the fixes (committed before re-scoring)

**What changes.** (1) Scorer v2: numbers and UK/US spellings are normalised on both sides
("7" = "seven", "Harbor" = "harbour"); a word is "invented" only if it starts where nothing is said
**and** matches no real word. (2) The sound threshold is 0.10 instead of 0.30, tuned on 6 practice
clips (`clips/dev`, seeds 100-105, never the test clips): 12 of 16 practice effects found, no false
tags. Same test clips, same truth hash; only the sounds step is re-run (local, free).

| Gate | As first scored | Expected now |
|---|---|---|
| Computer voice WER ≤ 0.05 | 0.17 on the word gate, 0.08 on the montages | word gate about 0.06 ("old" → "O" stays wrong, so **still a narrow fail**); montages about 0.02 |
| Invented words ≤ 1 per minute | 3.7 per minute | **0** (they were all real first words, early) |
| Effects found ≥ 70% | 3 of 18 | about 60-75%; may pass |
| AMI meeting WER ≤ 0.30 | 0.24 | about the same (a few numbers in the meeting) |

## TransNetV2 vs scdet (committed before the full run)

**Why.** Part 1's failed gates (fades, dissolves, a 1-frame shot, a white flash) are where the
research names TransNetV2 as the fallback. transnetv2-pytorch 1.0.5 (MIT, weights in the package),
default threshold 0.5, **not tuned**. Same 35 test clips, same truth.

**Disclosure.** While checking the wrapper I ran it on 5 clips (sweep, fade, dissolve, flash,
action-02): it found the dissolve (95 vs 94), ignored the flash, placed the fade's cut 8 frames
late, and missed 2 of 21 cuts in action-02 and 2 of 12 in the sweep. The expectation below is
written knowing that.

**Deciding number:** F1 at 2 frames on the 26 clips with at least 3 cuts, the rule as always
(time: both local and free; cap 30 s per clip).

| | Expected |
|---|---|
| Montages (hard cuts) | slightly below scdet (it misses some cuts between similar shots); **no clear difference or scdet better** |
| Gates | TransNetV2 better: dissolve found, flash ignored; fade found but late; the 1-frame shot maybe |
| Decision | scdet stays the main detector for hard cuts; TransNetV2 is added only if it wins clearly |

## Mistral Multimodal Embed proof of concept (committed before any embedding run)

**Question** (from `docs/research/mistral-embeddings.md` §5): on clips whose property is known from
code, does Mistral's video embedder find a reference with the same property better than SigLIP 2
(already in the stack), and does it see movement that an average over frames cannot?

**Model.** `mistralai/Mistral-Multimodal-Embed-1B` (Apache 2.0), run locally on the CPU, 16 evenly
spaced frames per clip, $0. Loaded with `trust_remote_code` (the model code ships with the weights,
as the model card says).

**Deviations from the research note, decided now:** (1) the content set uses our own sources
instead of UCF101 (a 6.5 GB download with an unclear licence): 6 classes known by provenance (bike,
surf, skate, kite, cartoon, meeting), 5 clips of 4 s each; references are all other clips, so
segments of the same take can match each other, which makes this set **easy**. (2) The 10 photos
for the camera and colour sets are stills from our footage (5 action takes, Big Buck Bunny), not
public-domain photos. Camera: static, pan left, pan right, zoom in, zoom out (50 clips). Colour:
neutral, black and white, sepia, warm, cool, high contrast (60 clips). Leave one photo out.

**Methods:** C-video (Mistral video vector), C-mean (mean of Mistral image vectors over the same
16 frames), S-mean (mean of SigLIP 2 image vectors), and a measured baseline without AI (colour:
HSV histogram; movement: optical flow over time, OpenCV Farnebäck).

**Pass marks (as proposed in the research note):**

| Claim | Passes if | Expected |
|---|---|---|
| Better for content | C-video P@1 ≥ 0.80 **and** ≥ S-mean + 0.05 | P@1 near 1.0 for all methods (easy set): **fails the +0.05 margin** |
| Sees movement | camera P@1 (C-video) ≥ 0.60 and zoom order test ≥ 0.80 | **partly**: order test above the image means, P@1 around 0.5 |
| Beats measurement for looks | C-video colour P@1 ≥ histogram P@1 | **fails**: the histogram wins on colour |
| Fast enough | ≤ 3 s per 16-frame clip on the M5 CPU | about 1-3 s: passes |

**Decision rule (from the note):** only content passes → worth a later "search past runs" feature,
nothing more; movement and colour pass → the supervisor's reference-matching idea has support;
S-mean equals C-video everywhere → SigLIP 2 already covers it.

## Part 3: our analyser vs Gemini, and real labelled videos (committed before any Part 3 run)

**Budget (owner, 2 Dec):** $10 in total: Claude at most $5, Gemini at most $5. Each runner stops
at its cap.

**Systems.** Ours: the new default (TransNetV2 cuts, A + Sonnet shots, Opus summary). Gemini:
`gemini-4-carbon` (the flagship; the "Pro" name is gone), default settings (1 frame per second),
asked for the same outputs as ours (shots with times and the same form, every spoken word with its
start time, sounds, summary), times in seconds, converted to frames by code.

**Clips.**
- 18 built clips (the 9 Part 2 clips and the 9 harder ones): all four criteria.
- 8 real windows from BBC Planet Earth (episodes 1 and 2; 20 s windows starting at frames 5000,
  20000, 40000, 60000 of each): cuts only, answers = the dataset's human shot labels.
- 8 real Perception Test phone videos (single takes): no false cuts on all 8; sounds on the 2 that
  have sound labels.
- Gemini sees all 34; ours runs on all 34 (Claude only on the 18 built clips; real clips are scored
  on cuts and sounds, which are local).

**Criteria (per clip, grade 0-10), decided one by one with the usual rule:** completeness (share of
real things found within 1 s), temporal accuracy (share of found things within tolerance),
editing usefulness (valid items, shots tile the video, three editing questions answered by code),
understanding (the description grade). Plus cost and time. Points: +1 per real cut only one system
found, −1 per invented cut.

| Criterion | Expected |
|---|---|
| Completeness | **ours clearly better** on cuts (1 frame per second misses short shots); words close; Gemini may find more sounds |
| Temporal accuracy | **ours clearly better** (Gemini's cuts land on whole seconds) |
| Editing usefulness | **ours better** (frame-exact items; Gemini's word times are coarser) |
| Understanding | **no clear difference** or Gemini slightly better (it sees the whole video) |
| Cost | Gemini cheaper per clip |
| Real Planet Earth cuts | TransNetV2 ≥ 9 / 10; Gemini 2-5 / 10 |
| Perception Test false cuts | ours 0-1 in total; Gemini may invent a few |

### Change before any Part 3 run: fewer real clips (owner, 2 Dec)

The owner's call: the real clips are the same style, so 2 of each are enough. Real clips:
`pe-01-60000`, `pe-02-20000` (Planet Earth, 4 cuts each) and `pt-9253`, `pt-8241` (Perception Test,
the two with sound labels). They are a **reality check, reported clip by clip; they do not decide a
verdict** (4 clips cannot pass the 5-win line). Verdicts come from the 18 built clips. Budget cap
lowered to **$8: Claude at most $3, Gemini at most $5**.
