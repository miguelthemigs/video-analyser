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
