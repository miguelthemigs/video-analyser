# Applied Research: The Video Analyser

@@version Version 2

**Focus:** how an orchestrated set of AI models and agents can turn a short video into one structured
timeline for editing support, and how far that comes compared with Gemini. {v2}

:::v2 Added in version 2, after feedback from Lee
## What changed in version 2

This is the second version of this research. The research itself is the same as in version 1: the
sources, the findings, the tool picks and the architecture did not change. What changed is the
research question, and how the comparison with Gemini is measured. Both changes come from two rounds
of feedback from my teacher Lee. Everything new is marked **v2** in this document, so it is clear what
was added and why.

| Version | Main research question |
|---------|------------------------|
| Version 1 | How can a set of AI agents understand a short video as well as Gemini does, built from scratch? |
| After feedback 1 | How can an orchestrated set of AI models and agents combine visual, audio, speech and text information into a structured timeline of a short video (up to 60 seconds) for editing support, and how does it compare to Gemini? |
| Version 2 (now) | How can an orchestrated set of AI models and agents combine visual, audio, speech, and text information into a structured timeline of a short video (up to 60 seconds) for editing support, and to what extent does its performance compare with Gemini's video understanding capabilities? |

**Feedback 1 from Lee.** The topic is relevant and interesting, but the question was too ambitious and
hard to evaluate. "As well as Gemini" is not clearly measurable, and "built from scratch" does not
show that I use existing AI models and tools. Lee advised me to focus on designing and evaluating a
multi-agent video understanding system that combines visual, audio, speech and text information into
a structured timeline for editing support, instead of replicating Gemini.

**What I did with it.** I agreed. "From scratch" never meant training my own model: it meant my own
orchestration of existing models (see the scope in §1). But the words made the project sound bigger
than it is, so I dropped them. I took Lee's framing and kept Gemini only as the reference I compare
against.

**Feedback 2 from Lee.** The new question was much stronger. It defines the approach (orchestrated AI
models and agents), the inputs (visual, audio, speech and text), the output (a structured timeline),
the scope (short videos up to 60 seconds) and an evaluation (a comparison with Gemini). One weakness
remained: "compare to Gemini" was still vague. It did not say whether I compare timeline
completeness, temporal accuracy, editing usefulness or overall video understanding. Lee advised
putting the criterion in the question or making it explicit in the research design, and recommended
a refined question.

**What I changed because of it.**

| Where | What changed | Why |
|-------|--------------|-----|
| Focus line | Rewritten around the new question | "Built from scratch" and "the way Gemini does" were the words Lee flagged (feedback 1) |
| §1, main research question | Lee's recommended version | Feedback 2 |
| §1, new part: how the comparison with Gemini is measured | Four criteria, what is measured for each, on which clips | Feedback 2: the comparison criteria had to be explicit |
| §1, methods table | Benchmark test (Lab) added | The comparison has to be measured, which desk research alone cannot do |
| §6, conclusions | One point on the second half of the question | The new question asks "to what extent", which is answered in the evaluation |
| §7, learning outcome | One point on using the feedback | It shows how the question was sharpened |
| §8, evaluation | Names the four criteria | So the plan tests exactly what the question asks |

Nothing else changed. The feedback was about how the question is framed and measured, not about the
results of the research.
:::

## 1. Why this research

Gemini takes a video and simply understands it: what is shown, what is said, what is heard, which
text appears, and when. I use it, but I do not know how it works, and I cannot change it. Claude, the
model I build with, cannot take a video or a sound file at all. It only sees pictures and text. Based
on feedback with Ruud we have brainstormed for me to create this project as my second individual
project.

So the question is whether I can build that understanding myself, from parts, and learn how a machine
"watches" a video along the way. The output has to be useful later: a timeline precise enough to
drive editing advice, and one day editing by Claude.

> **Main research question:** "How can an orchestrated set of AI models and agents combine visual, audio, speech, and text information into a structured timeline of a short video (up to 60 seconds) for editing support, and to what extent does its performance compare with Gemini's video understanding capabilities?"

@@note {v2} Changed in version 2 after feedback from Lee. See "What changed in version 2" for the earlier versions.

Three subquestions: what it means for a machine to watch a video (SQ1), which parts to build it from
(SQ2), and how to put those parts together into one analyser (SQ3).

**Scope, set before the research:**

- **Videos up to 60 seconds.** Ads, reels and single AI takes. Long videos need chunking and are a
  next step, not this research.
- **From scratch means my own orchestration, not training my own model.** Existing models are the
  parts; how they are split, ordered and merged is the work.
- **Media stays on my machine.** Only keyframe pictures and text go to Claude.
- **Desk research only.** Every claim comes from a source. Nothing is built in this sprint.

**What the analyser must produce for one video** (the bar both Gemini and my version are held to):
a summary; a transcript with timestamps and speakers; a shot list (start, end, what is on screen,
framing, camera move, on-screen text); an audio track (music, sound effects, silence, loudness); and
one combined timeline that lines all of it up.

:::v2 Added in version 2, because Lee pointed out that "compare to Gemini" did not say what is compared
### How the comparison with Gemini is measured

Gemini and my analyser get the same clips and are asked for the same five outputs listed above. Both
are scored against the same hand labels. There is no ready benchmark for this: video benchmarks score
answers to multiple-choice questions, not a shot list or a timeline. So I set the criteria myself,
using the four that Lee named.

| Criterion | The question it answers | What is measured | Why it matters for editing |
|-----------|-------------------------|------------------|----------------------------|
| Timeline completeness | Does it find everything that is there? | The share of hand-labelled shots, spoken words, on-screen text and sounds that are in the output; for speech, the word error rate | An editor cannot cut what the timeline does not contain |
| Temporal accuracy | Are the times right? | How far each cut, word, text and sound is from its hand-labelled time, in frames and seconds, and the share that falls within a set tolerance | Gemini looks at one frame per second and places a cut only to within half a second (§2.1); an edit lands on one exact frame |
| Editing usefulness | Can an editing step use it directly? | Every item has a start, an end and an id; the output passes the timeline form check; a few editing tasks per clip ("find the shot where…", "trim the silence before…") done from the output alone, counted as right or wrong | The timeline is the contract with the editing step that comes later (§4.3, §8) |
| Overall video understanding | Does it understand what happens? | Questions per clip about who, what, where, what is said and the story, answered from the output alone and scored against the labels; the summary checked against the labels | This is Gemini's strength; it shows what splitting the work loses or gains |

Cost per clip and time per clip are measured for both as well.

**"To what extent" is answered per criterion.** The answer is not one score. For every criterion the
result says better, equal or worse than Gemini, by how much, with the numbers. My expectation from
this research: the analyser wins on temporal accuracy and on finding short events, because code
measures every frame and every sound sample (§2.2), and Gemini stays strong on overall understanding.
The evaluation tests that expectation; it does not assume it.

**When it is measured.** This research defines the criteria. The measuring happens in the evaluation
phase (§8): a benchmark test on 20–30 hand-labelled clips, with Gemini, architecture A and
architecture B. The tolerance and the pass mark for each criterion are set in the advice phase,
before testing, not after.
:::

### SQ1: What does it mean for a machine to "watch" a video, and what can code see without AI?

Gemini looks like it just understands a video, but that hides what happens: it looks at about one
frame per second, turns pictures and sound into tokens, and stamps the time on them. Whatever happens
between two frames, it never sees. Before I build my own, I need to know how it works and where it
fails. The other half is what plain code, like ffmpeg, can measure on every frame and every sound
sample with no AI at all. That splits the work into what code knows for certain and cheaply, and
what needs a model to interpret.

- **Literature study (Library):** how Gemini, Qwen-VL and GPT handle video, from their docs and papers
- **Available product analysis (Library):** Gemini, Twelve Labs
- **Best good and bad practices (Library):** what ffmpeg and signal processing can measure

*Success looks like:* a clear line between what code can measure and what needs AI, and a list of
what Gemini misses.

### SQ2: Which tools should the analyser be built from?

Building from scratch means picking a part for every job: cuts, camera movement, speech, music and
sound effects, on-screen text, and describing what is in the frame. Every job has several tools, and
they fail differently. One cut detector misses soft transitions; one speech model invents words over
music. One weak part breaks everything after it, so each pick has to rest on evidence, not
popularity.

- **Competitive analysis (Library):** the tools compared per job
- **Available product analysis (Library):** accuracy, speed, licence, whether it runs on my Mac
- **Best good and bad practices (Library):** known traps and abandoned tools

*Success looks like:* one pick per job with a reason and a runner-up, all able to run on my own
machine.

### SQ3: How should the parts and the agents work together in one analyser?

The hard part is not one tool. It is orchestration: what runs first, what runs at the same time, what
each agent hands to the next, and how everything lands on one timeline without losing its timing.
Others have already split video understanding up, and the AI Director research gave me the patterns.
The question is which split fits a 60-second video, and when it is worth letting an agent look
closer instead of looking at everything.

- **Literature study (Library):** published multi-agent video systems
- **Design pattern research (Library):** chaining, parallelisation, routing, evaluator-optimizer
- **SWOT analysis (Showroom):** the from-scratch analyser against Gemini

*Success looks like:* the ways to organise the agents compared, the best fit for a 60-second video
chosen, and everything landing on one timeline.

**Methods (DOT framework):**

| Method | Strategy | Used for |
|--------|----------|----------|
| Literature study | Library | How models watch video (§2), multi-agent video systems (§4) |
| Available product analysis | Library | Gemini, Twelve Labs, Azure Video Indexer, AWS (§2, §4) |
| Best good and bad practices | Library | What ffmpeg can measure (§2), tool traps (§3) |
| Competitive analysis | Library | Tools compared per job (§3) |
| Design pattern research | Library | Workflow and agent patterns (§4) |
| SWOT analysis | Showroom | From-scratch analyser against Gemini (§5) |
| Benchmark test {v2} | Lab | The comparison with Gemini on the four criteria (§1, §8). Defined here, run in the evaluation phase |

## 2. How a machine watches a video (SQ1)

### 2.1 How Gemini does it

A language model only reads tokens, so every part of a video has to become tokens first.

- **Pictures become tokens.** A vision encoder cuts each frame into small square patches, and each
  patch becomes a token. Claude works the same way for images: one token per 28×28 pixel patch.
- **Sound becomes tokens.** The audio is turned into a spectrogram (a picture of sound energy over
  time) and encoded. Gemini spends 32 tokens per second of audio, mixed down to one channel.
- **Time is written in.** Gemini adds a timestamp every second and refers to moments as `MM:SS`.
  Qwen3-VL, an open model, does the same in plain text (`<3.0 seconds>` in front of each frame).
  It dropped a more complex approach because text labels worked better.

**The numbers.** Gemini samples **1 frame per second** by default, and you can set up to 24. On
Gemini 3 a frame costs 70 tokens, or 280 at high resolution, which Google says you need to read
small text. A 60-second clip comes to about 6,100 tokens: 60 frames plus audio.

**Why 1 fps.** It is a cost bet. A 60-second clip at 30 fps has 1,800 frames. Gemini keeps 60 of
them, 3.3%. Keeping every frame would cost about 126,000 visual tokens for one minute.

**Where it fails, by Google's own account.** The docs say 1 fps "may miss details in videos with
rapid motion or quick scene changes". Any shot shorter than a second can fall between two samples, and
a cut can only be placed to within half a second. Benchmarks from 2026 show models also fail at short
moments and at counting **even when the frames they saw covered the event** (Moment-Video,
RepProbe). More frames alone is not the fix.

**The others.** OpenAI's API takes no video: its own cookbook samples frames and runs Whisper
separately, which is exactly the from-scratch approach. Twelve Labs sells video understanding as a
product but does not document how it is built. Google itself added an opt-in "agentic" mode that reads
the transcript first and loads only the footage it needs, but recommends the normal mode for clips
under five minutes.

**Contradictions I found.** Google's pages disagree on tokens per frame (66/258 or 70/280), on the
audio bitrate (1 or 16 kbps) and on the maximum length. I use the Gemini 3 figures and flag the rest.

### 2.2 What code can measure without any AI

ffmpeg and basic signal processing look at **every** frame and **every** sound sample, deterministically
and almost for free.

| What | Tool | What it gives |
|------|------|---------------|
| Cuts | ffmpeg `scdet`, `select=scene` | A change score per frame; the exact frame of a hard cut |
| Fades, black, freezes | `blackdetect`, `freezedetect`, brightness curve | Start and end of each, to the frame |
| Brightness, colour | `signalstats` | Brightness, saturation and hue per frame |
| Motion | Optical flow (OpenCV), codec motion vectors | How much moves and in which direction; whole-picture movement means a camera move |
| Sharpness | Laplacian variance | Focus pulls, blur, the sharpest frame in a shot |
| Loudness | `ebur128` | Loudness every 100 ms, in the broadcast standard (LUFS) |
| Silence | `silencedetect` | Every silent range |
| Rhythm | librosa onsets and beat tracking | Hits, beats, tempo; whether cuts land on the beat |
| Sound as a picture | `showspectrum` | A spectrogram image that Claude can look at |

The defaults are built for long TV, not ads: `silencedetect` and `blackdetect` ignore anything under
two seconds unless that is lowered.

**What code knows for certain:** duration, frame rate, every cut, fade and freeze, how much motion
there is, brightness and colour over time, loudness, silence, beats, and from those, the pacing.

**What needs a model:** who is on screen, what they do, why, emotion, brand, reading text, what is
said, whether a sound is a siren or a synth, and the story.

**What this means.** Code and models are not competitors; they see different things. Gemini sees
meaning at one frame per second. ffmpeg sees every frame and every sample but no meaning. A
from-scratch analyser can have both: measure everything cheaply first, then send the model only the
frames the measurements point to, each labelled with its time, the way Gemini and Qwen do. That
also covers Gemini's weak spots (fast cuts, exact timing, loudness) by construction.

## 3. The building blocks (SQ2)

For every job I compared the available tools on accuracy, speed, whether they run on a Mac, output
and licence.

| Job | Pick | Why | Runner-up |
|-----|------|-----|-----------|
| Cuts | **TransNetV2**, on the CPU | Highest published scores (BBC 96.2, RAI 93.9 F1) and the only one built for dissolves | PySceneDetect AdaptiveDetector as a cross-check |
| Camera movement | **Optical flow + a global motion fit** (OpenCV), then Claude names the move | The only approach that actually measures motion | RAFT optical flow |
| Speech on/off | **Silero VAD** | Tiny and fast; the first defence against invented words | pyannote segmentation |
| Speech to text | **Parakeet-TDT-0.6B-v3** (parakeet-mlx) | Lower error than Whisper (about 6.3% vs 7.8% WER), word timestamps, 25 languages, runs on the Mac GPU | **mlx-whisper large-v3-turbo** for other languages |
| Who speaks | **pyannote community-1** | Best open result; runs offline after one download | — |
| Sound effects | **PANNs CNN14 + CLAP** | PANNs tags 527 sound classes over time; CLAP adds my own labels ("whoosh", "riser") | BEATs |
| Music | **Beat This!** for beats, **Demucs** (optional) to split voice from music | Modern and maintained; a clean voice track helps speech-to-text | librosa |
| Loudness, silence | **ffmpeg `ebur128` + `silencedetect`** | Broadcast standard, every 100 ms | librosa RMS |
| On-screen text | **Apple Vision** (via ocrmac), corrected by Claude | Native, about 0.13–0.2 s per frame, gives boxes and timing | PaddleOCR PP-OCRv6 |
| Which frames | **One per shot (plus first and last for long shots), duplicates removed with SigLIP 2** | Matches the shot list | One per second |
| Understanding frames | **Claude** | Best reasoning; only pictures leave the Mac | Qwen3-VL running locally |
| Shot size | **Apple Vision face boxes** | Face height against frame height gives close-up, medium or wide | MediaPipe |

**What I learned while comparing:**

- **Cut detectors are tuned for film, not ads.** PySceneDetect's normal detectors find only 26% and
  14% of fades. Its default also merges any two cuts closer than 15 frames, half a second, which
  silently hides fast ad cuts.
- **The Mac GPU is not always safe.** TransNetV2 on Apple's GPU found 66 scenes where the CPU found
  108 in the same video.
- **No tool names camera moves well.** On a 2026 benchmark the best closed model scores 43 out of 100
  on camera motion, and a single still has no motion at all. Motion has to be measured in code;
  the model only puts a name on the numbers.
- **Speech models invent words over music and silence.** Whisper's own model card warns about it, and
  one study says voice detection alone does not remove it all (abstract only). Ads have music beds and
  silent end cards, so voice detection, a split voice track and dropping words outside speech are
  all needed.
- **Many popular tools are traps.** The original Demucs repo is archived, madmom has not had a release
  since 2018 and its models are non-commercial, YAMNet breaks on Keras 3, and YOLO11 is AGPL.
- **Claude got more expensive per picture than I assumed.** The old rule (width × height ÷ 750) is
  out of date. A 1080p frame now costs 2,691 tokens and a 720p frame 1,196, and above 20 pictures in
  one request a stricter size limit applies. That makes choosing frames carefully matter.

**Estimated cost for one 60-second clip:** all local parts together about 1–2 minutes (3 with
Demucs) at no cost, then Claude on 15–30 frames for about $0.15–0.35. These are estimates from
published speeds and prices, not measurements.

**What this means.** Every job has a good local tool, but none of them can be used blindly: the
defaults are set for long TV, and some fail quietly on a Mac. The pattern from SQ1 holds here too:
measuring tools (cuts, motion, loudness, OCR timing) do the exact work, and Claude interprets their
output instead of guessing it. I am not using all of them, but I need to choose which ones are the
most important to use.

## 4. How others split the work (SQ3)

### 4.1 Research systems and industry

| System | How it works | Lesson |
|--------|--------------|--------|
| Socratic Models (2022) | Separate models talk to each other through text | Text can glue specialist models together |
| MM-VID (Microsoft, 2023) | Vision, audio and speech tools plus GPT-4V write a "script" of the video | The closest ancestor of this project (abstract only) |
| LLoVi (2023) | Caption short clips, then an LLM reasons over the captions | Captions alone go surprisingly far on questions |
| VideoAgent (Stanford, 2024) | An LLM picks which frames to look at, about 8 per video | A few well-chosen frames can beat many |
| VideoAgent (memory, 2024) | A structured memory of events and objects that the LLM queries | A table beats prose |
| VideoTree (2024) | Keyframes organised as scene, shot, frame | Hierarchy is a good index |
| Video-RAG (2024) | Speech, on-screen text and detected objects added next to the frames | Improves even a native model on clips under 2 minutes: 80.7 to 82.8 |
| Deep Video Discovery (2025) | An agent loop with search and inspect tools, capped at 15 steps | Wins on hour-long video (74.2 vs 57.1), but fails by stopping early or looping |
| LAVE (2026) | Measures what is lost when tools hand over text only | Keep the pictures reachable |
| Azure Video Indexer | 30+ specialist models write one time-stamped insights file; a Prompt Content API cuts it into sections per scene for an LLM | The industrial version of this project |
| AWS Media2Cloud | A fixed workflow; cheap filters (perceptual hash, sharpness) choose frames, Claude describes them | Cheap code decides what the expensive model sees |


### 4.3 The merge problem

Every tool reports time its own way. To land on one timeline:

- **One clock: the frame number.** Seconds and timecode are derived from it, so cuts and words line up
  exactly. AWS stores milliseconds, timecode and frame index for every interval.
- **Shots are the spine.** Everything else (words, text, sounds, descriptions) is attached to the
  shot it falls in, in code. A word spoken across a cut belongs to both shots and is flagged.
- **The model never writes a timestamp.** It refers to ids that code created. It is the same rule as
  the Prompt Coach: never trust a model for an offset.
- **Exports editors understand.** JSON for agents, WebVTT for captions, OpenTimelineIO for editing
  software. LLM editors in research (LAVE, Cassette-Editor) work on clip ids and time ranges, not on
  video, so this timeline is the contract with the editing step that comes later.


### 4.4 Two ways to organise the work

Claude can't watch a video. It only sees pictures and text. So every option starts with the same
step: code goes through the video and builds one timeline. It records where each shot starts and
ends, what is said, what text appears and how loud the sound is. No AI is used yet.

The two options differ only in the next step: how the frames and the timeline are sent to Claude.

Take a 30-second ad with 8 shots as the example.

**A. Everything in one message**

One Claude call gets the frames from all 8 shots plus the whole timeline, and writes everything in
one go. It's like giving one person the whole film and asking for the full report.

- **Good:** the simplest option, and the cheapest at about $0.21 per clip.
- **Bad:** with many pictures in one message, the later shots get thinner descriptions. If the one
  answer is bad, the whole run is lost, and there is no second look.

**B. One message per shot**

Each shot gets its own Claude call, with 3 frames plus that shot's part of the timeline. All 8 calls
run at the same time. Each call fills in the same fixed fields, like framing, camera move and shot
type, so all the shots are described in the same words. Then one last Claude call reads all 8
descriptions and writes the summary. It also catches what a single shot can't see, like the same
product showing up in shot 3 and shot 8. Finally, code checks the result, and any shot that fails
gets one second look. It's like 8 people each watching one scene, and an editor then writing the
summary.

```
video → code measures everything → one timeline
      → one Claude per shot, all at the same time
      → one Claude writes the summary
      → code checks it → one second look at shots that failed
```

**1. What we send Claude**

- 3 pictures from that one shot: the start, the middle and the end.
- What code already measured for that shot: when it starts and ends, what is said, any text on
  screen, and how the camera moves.

**2. What we ask Claude**

Fill in the same short form for this shot:

- What's in the picture?
- Is it close-up, medium or wide?
- What's the camera doing?
- What are the light and colour like?
- What happens in the shot?

**3. What comes back**

The filled-in form for that shot.

- **Good:** every shot gets full attention, and because the calls run at the same time it is still
  fast.
- **Bad:** it costs more, about $0.45–0.70 per clip.

**Patterns used** (the same as in the AI Director research):

| Pattern | Use in the analyser |
|---------|--------------------|
| Parallelisation | All measurements at once; all shot calls at once |
| Prompt chaining | Measure → merge → describe shots → summarise |
| Evaluator-optimizer | Code checks the output; at most one re-look |
| Routing | A flagged shot goes back only to its own shot call |
| Orchestrator-workers | Skipped for now: the steps of a 60-second analysis are known in advance |

**What this means:** The literature points to the same shape the AI Director ended up with: a fixed
route in code, specialists working in parallel, one structured record in the middle, and a capped
check at the end. An agent that wanders is the exciting option, but for a 60-second video the
evidence says it costs more and wins nothing.

## 5. SWOT: a from-scratch analyser against Gemini

| Strength | Weakness |
|----------|----------|
| Sees every frame and every sample: exact cuts, motion, loudness, beats | Many parts to install, maintain and keep in sync |
| Timestamps come from code, so they can be checked | Claude cannot hear: everything audio depends on the speech and sound tools |
| Each step is visible and replaceable | More expensive per clip than Gemini ($0.45–0.70 against about 6,100 Gemini tokens) |
| Output is a timeline an editor can act on, not prose | Several parts are dormant projects or have licence traps |

## 6. Conclusions

This research answers the main question in three steps.

**Watching is two different jobs.** Code measures every frame and every sample exactly; a model
interprets a few frames. Gemini only does the second, at one frame per second, and admits it misses
fast cuts. A from-scratch analyser can do both.

**Every part exists, but none can be used blindly.** The picks are TransNetV2, optical flow, Silero
VAD with Parakeet, pyannote, PANNs with CLAP, Beat This!, ffmpeg loudness, Apple Vision OCR, and
Claude on one frame per shot. Their defaults are tuned for long TV and some fail quietly on a Mac. I
will re-analyse all tools and see if they are necessary as well.

**The architecture is a fixed workflow, not a free agent.** Code measures and merges everything into
one timeline with the shots as its spine. Claude describes every shot in parallel, one call writes
the summary, code checks the result, and there is at most one re-look. The model never writes a
time; it refers to ids that code made.

:::v2 Added in version 2, because the new question asks "to what extent"
**How far it compares with Gemini is answered by measuring.** This research answers how the analyser
is built. How it compares with Gemini can only be answered with numbers, on the four criteria in §1:
timeline completeness, temporal accuracy, editing usefulness and overall video understanding. The
research gives reasons to expect the analyser to be stronger on timing and on short events, and
Gemini on overall understanding. The evaluation in §8 tests that.
:::

## 7. Learning outcome: Analysing

**I placed the problem before solving it.** I tied the analyser to a gap I actually have: Claude
cannot see video, and I could not explain how Gemini can (§1).

**I took the reference apart instead of copying it.** I worked out how Gemini samples, what it costs,
and where its own docs say it fails (§2).

**I weighed several kinds of source.** Vendor docs, papers, benchmarks, repos and industry systems,
and I flagged where they disagree: Google's token numbers, vendor-only speed claims, and scores that
cannot be compared across benchmarks (§2, §3).

**I questioned the tools I am going to use.** Defaults that hide fast cuts, a Mac GPU that gives
wrong results, archived projects and licence traps (§3).

**The analysis turns into requirements.** Each conclusion becomes a numbered requirement in the
requirements and advice document.

:::v2 Added in version 2
**I used feedback to sharpen the question.** Lee's feedback showed that "as well as Gemini" could not
be measured and that "built from scratch" was misleading. I rewrote the question twice, and made the
comparison with Gemini explicit with four criteria (§1).
:::

## 8. Next steps: the implementation plan

This research is the first phase of a loop that runs twice, once for each delivery: first the
analyser, then editing with Claude. Every phase ends with one result, and the next phase starts only
after that result is approved.

| Phase | Delivery 1: the analyser | Delivery 2: editing with Claude |
|-------|--------------------------|---------------------------------|
| Analysis | This paper ✓ | New research: how can Claude turn the timeline into edit advice, and then into an edit? |
| Advice | Turn §6 into numbered requirements. Choose B, with A as the baseline. Choose how Claude runs: API, subscription or local Qwen3-VL. Set the pass mark before testing. | Advice only, or advice and edit? Which edits are allowed (trim, reorder, captions, loudness)? Nothing renders without approval. |
| Design | C4 diagram, timeline fields, what each agent takes in and gives back, checks | Advice and edits point only to shot ids that exist, checked in code |
| Realisation | Small steps, each checked on one clip: frame clock → ffmpeg measurements → cuts → motion → speech → sound → on-screen text → merge → frame choice → shot agents → summary → checks → export | Advice agent → checks → approval → edit list → render with ffmpeg → captions and loudness → run the analyser on the result |
| Evaluation | Gemini, A and B on 20–30 hand-labelled clips: cuts, transcript, text, sounds, questions, cost, time. {v2} Scored on the four criteria in §1: timeline completeness, temporal accuracy, editing usefulness and overall video understanding. | Claude's advice against a human editor's notes; blind test of the edit against the original |

## Sources

Checked 21 November 2026 unless dated otherwise. Papers marked "abstract only" were not read in
full.

**Gemini and other video models**

- Google, "Video understanding", Gemini API docs · https://aistudio.google.com/docs/video-understanding
- Google, "Audio understanding", Gemini API docs · https://aistudio.google.com/docs/audio
- Google, "Media resolution", Gemini API docs · https://aistudio.google.com/docs/media-resolution
- Google Cloud, "Video understanding", Vertex AI docs · https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/video-understanding
- Gemini Team, "Gemini 2.5" technical report, 7 Jul 2025 (partly read) · https://arxiv.org/abs/2507.06261
- Google Developers Blog, "Advancing the frontier of video understanding with Gemini 2.5", 9 May 2025 · https://developers.googleblog.com/en/gemini-2-5-video-understanding/
- Bai et al., "Qwen2.5-VL Technical Report", 19 Feb 2025 · https://arxiv.org/abs/2502.13923
- Qwen Team, "Qwen3-VL Technical Report", Nov 2025 (partly read) · https://arxiv.org/abs/2511.21631
- Qwen Team, "Qwen2.5-Omni Technical Report", 26 Mar 2025 · https://arxiv.org/abs/2503.20215
- Dosovitskiy et al., "An Image is Worth 16x16 Words", 2020 (abstract only) · https://arxiv.org/abs/2010.11929
- OpenAI Cookbook, "Introduction to GPT-4o and GPT-4o mini" · https://developers.openai.com/cookbook/examples/gpt4o/introduction_to_gpt4o
- OpenAI, "Images and vision", API docs · https://developers.openai.com/api/docs/guides/images-vision
- Twelve Labs, "Models", "Pegasus", "Marengo" · https://docs.twelvelabs.io/docs/concepts/models
- Twelve Labs, "Pegasus-1 Technical Report", 23 Apr 2024 · https://arxiv.org/abs/2404.14687
- Anthropic, "Vision", Claude docs · https://platform.claude.com/docs/en/build-with-claude/vision
- Anthropic, "Pricing", Claude docs · https://platform.claude.com/docs/en/about-claude/pricing

**Where video models fail**

- Liu et al., "Moment-Video", Jun 2026, rev. 14 Oct 2026 (abstract only) · https://arxiv.org/abs/2606.02522
- Khoshnoodi and Bargal, "RepProbe", 13 Oct 2026 (abstract only) · https://arxiv.org/abs/2610.18844
- "Improving LLM Video Understanding with 16 Frames Per Second" (F-16), ICML 2025 (abstract only) · https://arxiv.org/abs/2503.13956
- Zhang et al., "TimeLens", Dec 2025 (abstract only) · https://arxiv.org/abs/2512.14698
- Fu et al., "Video-MME" and leaderboard · https://video-mme.github.io/home_page.html

**Measuring without AI**

- FFmpeg, "Filters documentation" (`scdet`, `select`, `signalstats`, `blackdetect`, `freezedetect`, `ebur128`, `silencedetect`, `showspectrum`) · https://ffmpeg.org/ffmpeg-filters.html
- FFmpeg source, `f_select.c` and `vf_scdet.c` · https://github.com/FFmpeg/FFmpeg/tree/master/libavfilter
- OpenCV 4.x, optical flow and Laplacian (headers) · https://github.com/opencv/opencv
- librosa source (onsets, beat tracking, spectral features) · https://github.com/librosa/librosa
- Pech-Pacheco et al., "Diatom autofocusing in brightfield microscopy", ICPR 2000 (abstract only)

**Building blocks**

- PySceneDetect, detector docs, benchmark and releases (v0.7.3, 8 Nov 2026) · https://www.scenedetect.com/docs/latest/api/detectors.html · https://github.com/Breakthrough/PySceneDetect
- Souček and Lokoč, "TransNet V2", 2020 (abstract only) and repo · https://arxiv.org/abs/2008.04838 · https://github.com/soCzech/TransNetV2
- `transnetv2-pytorch` 1.0.5 (Mac GPU inconsistency), 1 Jun 2025 · https://pypi.org/project/transnetv2-pytorch/
- Lin et al., "CameraBench", NeurIPS 2025 (abstract only) and project page · https://linzhiqiu.github.io/papers/camerabench/
- "CamChoreo", 11 Aug 2026 (abstract only) · https://arxiv.org/abs/2608.10932
- OpenAI, Whisper large-v3-turbo model card · https://huggingface.co/openai/whisper-large-v3-turbo
- Radford et al., "Robust Speech Recognition via Large-Scale Weak Supervision", 2022 (abstract only) · https://arxiv.org/abs/2212.04356
- NVIDIA, Parakeet-TDT-0.6B-v3 model card, 14 Aug 2025 · https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3
- parakeet-mlx · https://github.com/senstella/parakeet-mlx
- mlx-examples, Whisper · https://github.com/ml-explore/mlx-examples/tree/main/whisper
- faster-whisper and CTranslate2 changelog (Mac GPU from 10 Nov 2026) · https://github.com/SYSTRAN/faster-whisper · https://github.com/OpenNMT/CTranslate2
- Bain et al., "WhisperX", INTERSPEECH 2023 (abstract only) · https://arxiv.org/abs/2303.00747
- Rousso et al., "A Comparison of Modern ASR Methods for Forced Alignment", 2024 · https://arxiv.org/abs/2406.19363
- Bill Mill, "mlx_whisper vs. whisper.cpp benchmark", Jan 2026 · https://notes.billmill.org/dev_blog/2026/01/updated_my_mlx_whisper_vs._whisper.cpp_benchmark.html
- Barański et al., "Whisper ASR Hallucinations Induced by Non-Speech Audio", 2025 (abstract only) · https://arxiv.org/abs/2501.11378
- "Calm-Whisper", 2025 (abstract only) · https://arxiv.org/abs/2505.12969
- Silero VAD · https://github.com/snakers4/silero-vad
- pyannote `speaker-diarization-community-1` model card · https://huggingface.co/pyannote/speaker-diarization-community-1
- YAMNet README (Keras 2 requirement) · https://github.com/tensorflow/models/tree/master/research/audioset/yamnet
- Kong et al., "PANNs", 2019 (abstract only) and `panns_inference` · https://arxiv.org/abs/1912.10211 · https://github.com/qiuqiangkong/panns_inference
- Chen et al., "BEATs", 2022 (abstract only) · https://arxiv.org/abs/2212.09058
- LAION-AI, CLAP · https://github.com/LAION-AI/CLAP
- Demucs (archived 1 Jan 2025) · https://github.com/facebookresearch/demucs
- Foscarin, Schlüter and Widmer, "Beat This!", ISMIR 2024 (abstract only) and repo · https://github.com/CPJKU/beat_this
- ocrmac (Apple Vision OCR) · https://github.com/straussmaximilian/ocrmac
- PaddleOCR 3.7 and PP-OCRv6 (vendor) · https://github.com/PaddlePaddle/PaddleOCR · https://huggingface.co/blog/PaddlePaddle/pp-ocrv6
- Qwen3-VL-8B-Instruct model card · https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct
- SigLIP 2, Hugging Face blog, 21 Feb 2025 · https://huggingface.co/blog/siglip2
- Ultralytics YOLO11 docs (AGPL) · https://docs.ultralytics.com/models/yolo11/
- PyPI and GitHub APIs, for versions, licences and archive status of every tool named · https://pypi.org · https://api.github.com

**Multi-agent video systems**

- Anthropic, "Building effective agents", 19 Dec 2024 · https://www.anthropic.com/engineering/building-effective-agents
- Tang et al., "Video Understanding with Large Language Models: A Survey", rev. Nov 2025 (abstract only) · https://arxiv.org/abs/2312.17432
- Zeng et al., "Socratic Models", 2022 (abstract only) · https://arxiv.org/abs/2204.00598
- Lin et al., "MM-VID", 30 Oct 2023 (abstract only) · https://arxiv.org/abs/2310.19773
- Zhang et al., "LLoVi", EMNLP 2024 (abstract only) · https://arxiv.org/abs/2312.17235
- Wang et al., "VideoAgent: Long-form Video Understanding with LLM as Agent", Mar 2024 (abstract only) · https://arxiv.org/abs/2403.10517
- Fan et al., "VideoAgent: A Memory-augmented Multimodal Agent", ECCV 2024 (abstract only) · https://arxiv.org/abs/2403.11481
- Wang et al., "VideoTree", CVPR 2025 (abstract only) · https://arxiv.org/abs/2405.19209
- Ma et al., "DrVideo", 2024 (abstract only) · https://arxiv.org/abs/2406.12846
- Luo et al., "Video-RAG", NeurIPS 2025 · https://arxiv.org/abs/2411.13093
- Zhang et al., "Deep Video Discovery", NeurIPS 2025 · https://arxiv.org/abs/2505.18079
- Zhang et al., "LLaVA-Video: Video Instruction Tuning with Synthetic Data", 2024 (results table) · https://arxiv.org/abs/2410.02713
- Wang et al., "LAVE: Latent Visual Evidence-Enhanced Planning", Aug 2026 (abstract only) · https://arxiv.org/abs/2608.07585
- Cai et al., "Caption-once, Frames-on-Demand", EMNLP 2026 (abstract only) · https://arxiv.org/abs/2609.11899

**Industry systems**

- Microsoft, "Azure AI Video Indexer insights overview", updated Jun 2026 · https://learn.microsoft.com/en-us/azure/azure-video-indexer/insights-overview
- Microsoft, "Scene, shot, and keyframe detection insights", 14 Jul 2026 · https://learn.microsoft.com/en-us/azure/azure-video-indexer/scene-shot-keyframe-detection-insight
- Microsoft, "Azure AI Video Indexer with LLM prompts", 25 Aug 2026 · https://learn.microsoft.com/en-us/azure/azure-video-indexer/prompt-overview
- AWS, "Bedrock Data Automation: Videos" · https://docs.aws.amazon.com/bedrock/latest/userguide/bda-ouput-video.html
- AWS Solutions, "Media2Cloud on AWS" (V4) · https://github.com/aws-solutions/media2cloud-on-aws

**Timelines and editing**

- W3C, "WebVTT", Candidate Recommendation Draft, 20 May 2026 · https://www.w3.org/TR/webvtt1/
- OpenTimelineIO, "Timeline Structure" and "Adapters" · https://opentimelineio.readthedocs.io
- Descript Help, "Edit like a doc" · https://help.descript.com/getting-started/edit-like-a-doc
- Wang et al., "LAVE: LLM-Powered Agent Assistance for Video Editing", IUI 2024 · https://arxiv.org/abs/2402.10294
- Zeng and Zhong, "Cassette-Editor", Oct 2026 (abstract only) · https://arxiv.org/abs/2610.37690
