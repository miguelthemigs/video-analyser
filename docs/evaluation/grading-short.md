# Video Analyser: How We Grade

The short version of `docs/evaluation/grading.md`. One page per part, one page for the rules that
hold everywhere, and a last page listing every test case, phase by phase. The numbers marked *proposed* still need the owner's OK, and they are fixed
before the first run.

**Three rules hold everywhere.** Nobody labels anything by hand: the right answers come from clips
built by code or from public labelled datasets. No AI grades another AI: every score is computed by
code. The frame number is the clock: "on time" means within a few frames.

## Part 1: Measure

**The question.** How much does Gemini's way of looking (1 frame a second) miss, compared with
looking at every frame? And are the measuring tools (cuts, speech, sounds, beats) good enough to
build on?

**Where the right answers come from.** Clips built by ffmpeg, where code places every cut, word,
sound, silence and beat at a known frame. For example: a shot of only 12 frames, a flash that is not
a cut, a dissolve, a word spoken at frame 140. Plus real clips from public datasets that already
have the answers (meetings with word times, short videos with their cuts marked).

**What we measure**

| What | In plain words | Good enough when (*proposed*) |
|---|---|---|
| Cuts found | of the real cuts, how many were found, and how many found cuts were fake | compared between the two options |
| Cut timing | how many frames off each found cut is | within 2 frames |
| Short shots seen | shots under 1 second that got at least one look | compared between the two options |
| Speech | words wrong per 100, and how close each word's start is | ≤ 5 wrong per 100 on clean speech, most starts within 3-5 frames |
| Invented words | words "heard" where there is only music or silence | at most 1 per minute |
| Sounds, silences, beats | found, and on time | most found, within a few frames |

**When is one better.** Every frame against 1 frame a second, clip by clip. Every frame wins when it
is clearly better on most clips (see page 4) and still takes at most 30 s per clip. Speech, sounds,
silences and beats are not a race: each has a pass mark, and if it fails, the backup tool from the
research is tried and graded the same way.

**Example (made-up numbers).** 11 clips with cuts. Every frame wins 10, 1 frame a second wins 0, one
tie. That is clearly better, at 12 s per clip, so every frame is kept. The report adds what 1 frame
a second never saw: 14 of 31 short shots.

**Cost.** Nothing. Part 1 uses no paid API.

<div class="page-break"></div>

## Part 2: Describe

**The question.** How should Claude describe the shots? Three choices, tested one at a time, each
building on the winner of the one before:

| Step | Compares | Asks |
|---|---|---|
| 1 | **A** (one call for the whole video) vs **B** (one call per shot) | Is one call per shot worth what it costs? |
| 2 | **First-middle-last frame** vs **1 frame a second** (then every frame on the fast clips) | Do three chosen frames beat sampling? |
| 3 | **Sonnet** vs **Opus** for the shot descriptions | Sonnet costs half and is faster. Does it describe worse? |

Before step 1, the same setup runs **twice with nothing changed**, to see how much Claude varies on
its own. A difference smaller than that is not counted as a difference.

**Where the right answers come from.** The clips are built so the answer is known: text burned into a
shot ("OPEN 24 HOURS"), a voice saying "Hi, I'm Anna", three red squares, a close-up camera vs a room
camera, music with nobody speaking. Code then checks the description against what it knows is there.

**What we measure: one description score per clip**, the average of:

| Check | Right when (checked by code) |
|---|---|
| Framing | the shot type matches the camera (close-up, medium, wide) |
| Speaker | who speaks matches what the clip was built with (on screen, voiceover, nobody) |
| Text on screen | the burned-in text appears in the right shot |
| Content checks | "red" and "three" in the shot with three red squares; "Anna" in the transcript and summary |

A shot Claude fails on scores zero. It is never left out, so failing never helps the average.
Alongside the score: cost, time, failed shots, images sent.

**When is one better.** The rule on page 4. In short: the winner must be clearly better on most
clips. If it is not, the **cheaper** option wins. A winner may cost up to twice as much; beyond that
it must win by a larger margin.

**Example (made-up numbers, Sonnet vs Opus).** 24 clips: Opus better on 6, Sonnet better on 2, tie on
16. 6 of 8 is not enough (7 needed), so there is no clear difference, and Sonnet wins because it
costs half ($0.31 vs $0.62 per clip).

**Cost.** About $60-100 for all of Part 2 (*proposed*); the real figure comes from the logs.

<div class="page-break"></div>

## Part 3: Our analyser vs Gemini

**The question.** To what extent does our analyser match Gemini? (The research question.)

**How.** Both get the same 24 clips. Both answers are turned into the same shape, and the same code
scores both against the right answers. Never one system against the other.

**The four criteria from the research.** Each one gets its own verdict: **ours better**, **no clear
difference**, or **Gemini better**. There is no single overall score.

| Criterion | In plain words | Pass mark (*proposed*) |
|---|---|---|
| Timeline completeness | of everything in the clip (cuts, words, text, sounds, music, short shots), how much was found | 85% |
| Temporal accuracy | of what was found, how much is on time (cuts within 2 frames, words within 5) | 80% |
| Editing usefulness | can an editor use the timeline? Code asks it five editing questions, such as "on which frame does word X start?", "which shots are shorter than 1 s?", "where does the music start?" | 80% right, no broken items |
| Overall understanding | did it get what is in the clip: the text, the name, the colour and count, who speaks, the shot type | 70% |

Plus **cost** and **time** per clip: one side is better if it needs at most 80% of the other's.

**The point system (from the meeting).** For every real event in a clip:

| Ours | Gemini | Point |
|---|---|---|
| found | missed | +1 ours |
| missed | found | +1 Gemini |
| both found, or both missed | | no point |

Anything **made up** (a fake cut, an invented word or text) is −1 for the system that made it. The
points explain *where* one system is better. The clip-by-clip rule on page 4 decides the verdict.

**Example (made-up numbers).** Cuts over 24 clips: ours found 251 that Gemini missed, Gemini found 9
that ours missed. On time: ours better on 18 clips, Gemini on 2, 4 ties, so **ours is better** on
temporal accuracy. Understanding: 7 vs 9 with 8 ties, so **no clear difference**. Cost: $0.31 vs
$0.05, so **Gemini is better on cost**.

<div class="page-break"></div>

## Overall: the rules for every comparison

**1. Decide before looking.** Before each comparison, we commit: which clips, which single number
decides, the margins, and what we expect to happen. After that, nothing changes. Settings are tuned
on practice clips only, never on the test clips.

**2. Compare clip by clip.**

- For each clip, compare the deciding number of option X and option Y.
- X **wins the clip** if it is at least 5 points better (*proposed*). Smaller is a **tie**.
- Count only the clips somebody won. X is **clearly better** if it wins enough of them that luck is
  an unlikely explanation:

| Clips won by someone | 5 | 6 | 8 | 10 | 12 | 16 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|
| X must win at least | 5 | 6 | 7 | 9 | 10 | 12 | 15 | 17 |

- With 4 or fewer, nothing can be decided.

**3. Weigh it against cost and time.** A clear winner may cost up to 2× and take up to 2× as long.
More than that, it must win by twice the margin. If nobody is clearly better, the **cheaper** one
wins; if costs are within 10%, the **faster** one; if that is close too, the Design's choice.

**4. Hard limits.** An option is out if it costs more than $0.70 or takes more than 3 minutes per
minute of video (NFR-4), or fails on more than 5% of shots.

**5. Say it honestly.** A tie is written as "no clear difference", never "the same". With 24 clips we
can see big, steady differences, not small ones. Synthetic clips are cleaner than real life. Results
hold only for the exact model versions tested.

**The test set.** 24 test clips, of two types (*proposed*):

| Podcast (12) | Fast-cut action (12) |
|---|---|
| talking heads, little cutting: real meeting recordings switched between cameras, plus clips built with a computer voice | a montage cut by code from action footage, with many shots under 1 s, sound effects and music; plus 2 single takes with no cuts at all |

**Extra: the Mistral embedding test.** Reference clips with a known property (what is shown, a camera
move, a colour look). Does the closest match share it? Scored by code, against SigLIP 2 (already in
the stack) and a simple colour/motion measure.

**To confirm before the first run:** the margins (5 points), the tolerances (2 frames for cuts, 5 for
words), the clip counts, the pass marks in Part 3, and the two video types.

<div class="page-break"></div>

## Summary: every test case, phase by phase

<div class="compact" markdown="1">

**While we build, every task.** Each piece gets automatic tests on tiny clips built by code, and
they run on every change. They never call a paid API. A piece is done only when its tests pass.

**Phase 1: Measure** (tested while the measuring tools are built, then Comparison 1)

| Test case | What it checks |
|---|---|
| Hard cuts between colours | each cut found on the right frame |
| Very short shots (1 to 40 frames) | which short shots are found, and which 1 frame a second never sees |
| One long take, a white flash, a slow pan | no fake cuts where there is no edit |
| A fade and a dissolve | found, and marked as a fade, not missed |
| Words placed at known frames (computer voice) | the right words, each starting on the right frame |
| Speech over music, music with nobody speaking | no invented words |
| Sound effects, silences of 0.3 to 2 s | found, start and end on time |
| A click track at 120 beats a minute | beats on the right frames |
| A clip at 29.97 frames a second | the frame clock stays right on odd frame rates |
| Real meeting recordings | speech on real voices, not only a computer voice |
| **Comparison 1** | every frame vs 1 frame a second, on cuts |

**Phase 2: Describe** (tested while Claude's steps are built, then Comparison 2)

| Test case | What it checks |
|---|---|
| The same setup run twice | how much Claude varies on its own (the noise) |
| Text burned into one shot ("OPEN 24 HOURS") | the text lands in the right shot |
| A voice saying "Hi, I'm Anna" | the name is in the transcript and the summary |
| Three red squares | the colour and the count are right |
| A close-up camera vs a room camera | the shot type is right |
| On-screen speaker, voiceover, nobody speaking | the speaker is right |
| A video with many shots | whether one call for all shots gets thinner on the later ones |
| Shots under 1 second | whether each shot still gets a frame to look at |
| A shot Claude answers badly twice | it is marked failed, scores zero, and the run still finishes |
| **Comparison 2** | A vs B, then 3 chosen frames vs 1 frame a second, then Sonnet vs Opus |

**Phase 3: Final test against Gemini** (Comparison 3)

| Test case | What it checks |
|---|---|
| All 24 test clips through both systems | the four criteria, each with its own verdict |
| Five editing questions per clip (a word's start frame, the shots under 1 s, the first shot with some text, the silence before a word, where the music starts) | whether an editor could use the timeline |
| Every real event: found by whom | the point system, and anything made up |
| Six clips run twice on each system | the noise, before any verdict |
| Cost and time per clip | which one is cheaper and faster |

**Extra: Mistral embeddings** (a side test, after Part 2)

| Test case | What it checks |
|---|---|
| Reference clips: what is shown, a camera move, a colour look | does the closest match share the property? |
| A zoom in vs the same zoom out | does it notice the order of the frames? |
| The same clips through SigLIP 2 and a simple colour/motion measure | does Mistral add anything over what we already have? |

</div>
