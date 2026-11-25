# Video Analyser: Requirements and Advice

## 1. What this is

These are the advice and requirements for Delivery 1 of the video analyser: a **proof of concept** that takes a video of up to 60 seconds and produces one JSON timeline that Claude can read. It is built from open parts and Claude, joined by my own code.

**Learning is the priority.** The architecture stays small enough that I can explain every step. No agent loops, no planner, no extra parts "just in case". Every requirement traces back to the research paper *Video Analyser Research* ([R§n]).

## 2. Stakeholders

- **Me, as owner.** I choose the clip, run the analyser, read the timeline and label the test clips.
- **Fontys assessor.** Judges whether each choice traces back to the research and whether I can explain how it works.
- **The editing step (Delivery 2).** Claude will read this timeline to give editing advice. The JSON is the contract with that step.

## 3. Constraints

These are facts from the research, not choices.

- Claude takes pictures and text only. It cannot take a video or a sound file. [R§1, R§2.1]
- Videos are 60 seconds at most. [R§1]
- Media stays on my Mac. Only chosen frames and text go to Claude. [R§1]
- Pictures are expensive: a 1080p frame costs about 2,691 tokens and a 720p frame about 1,196. Frames must be chosen, not dumped. [R§3]
- Models miss short moments even when they saw the frames, so exact timing must come from code. [R§2.1]
- Tool defaults are tuned for long TV: silence and black detection ignore anything under two seconds unless the threshold is lowered. [R§2.2, R§3]
- Agent loops only pay off on long video. For 60 seconds, a fixed workflow wins. [R§4.2]

## 4. The advice: the tools, from 14 to 6

| Job | Research pick | Decision | Why |
|---|---|---|---|
| Cuts and fades | TransNetV2 | **ffmpeg** (`scdet`, `blackdetect`) | Already needed; finds hard cuts and fades exactly. TransNetV2 is the fallback if the test shows missed dissolves. |
| Loudness, silence | ffmpeg | **ffmpeg** (`ebur128`, `silencedetect`) | Free, exact, broadcast standard. |
| Speech to text | Parakeet + Whisper | **Parakeet** only | 25 European languages, word timestamps, invents fewer words than Whisper. |
| Speech on/off | Silero VAD | Dropped | Words that fall in silent ranges are dropped in code. Silero comes back if the test shows invented words. |
| Who speaks | pyannote | Dropped | Short videos rarely have more than one or two voices; Claude labels voiceover or on-screen speaker. |
| Sound effects | PANNs + CLAP | **PANNs** only | One model tags music, speech and effects over time. These are Claude's ears. |
| Music | Beat This! + Demucs | **librosa** | Beats, tempo and hits in one library; Demucs is archived. |
| Duplicate frames | SigLIP 2 | **SigLIP 2** | Removes near-identical frames before they are paid for. |
| Camera movement | Optical flow | Dropped | Not needed: the analyser describes what is in the video, not how it was filmed. |
| On-screen text | Apple Vision OCR | Dropped | Claude reads it from the frames it already gets; text usually stays up for longer than a moment. |
| Shot size | Apple Vision faces | Dropped | Close-up, medium or wide is easy for Claude to name. |
| Understanding frames | Claude | **Claude**, via the API | Repeatable runs, tokens and cost logged per clip. |

**Kept: ffmpeg, Parakeet, PANNs, librosa, SigLIP 2 and Claude.** The rule for keeping a tool: it does something Claude cannot do (hear, measure exact time) or saves money on every clip.

## 5. The advice: the workflow

```
video
  │
  ▼
1 MEASURE (code, in parallel)
  ffmpeg: cuts, fades, loudness, silence
  Parakeet: words with times     PANNs: sound tags     librosa: beats
  │
  ▼
2 MERGE (code) → one timeline, frame number as the clock
  │
  ▼
3 SHOTS? (code: were any cuts found?)
  │
  ├─ yes ─► one Claude call per shot, in parallel
  │           ├─► Claude: shot 1 ┐
  │           ├─► Claude: shot 2 │  in parallel
  │           └─► Claude: shot N ┘
  │
  └─ no ──► one Claude call for the whole video (not split)
  │
  frames per shot: first, middle, last; a long shot one every 3 s (max 20)
  SigLIP 2 removes duplicates before anything is sent
  │
  ▼
4 SUMMARY: one Claude call reads the whole timeline
  │
  ▼
timeline.json
```

**Why this shape.**

- **A fixed chain in code, not an agent.** For 60 seconds every step is known in advance. The planner agent is kept for later, as a question mode. [R§4.2, R§4.4]
- **Parallel where nothing depends on anything else:** the measurements, and the shot calls. [R§4.4]
- **Split by shot, as the industry does.** Azure Video Indexer and AWS Media2Cloud both hand the model one shot or scene at a time. [R§4.1]
- **A video without cuts is not split.** Code first checks whether there are shots. If there are none, the whole video is one shot and goes to Claude in one call. Cutting it into time pieces would break it in the middle of an action: one call would see an action start, the next would see it end, and neither would understand it. A cut is a natural border; a 5-second mark is not.
- **One structured timeline in the middle, with shots as the spine.** Every system that works has one. [R§4.2, R§4.3]
- **Pictures stay reachable.** Each shot call sees its frames, not only text. [R§4.2]
- **Code owns time.** Claude never writes a timestamp; it refers to shot ids that code made. [R§4.3]
- **No re-look loop yet.** First see where it actually fails, then decide whether a check is worth building.

## 6. Functional requirements

**Measure**

- **FR-1.** The frame number is the only clock. Seconds are derived from it. [R§4.3]
- **FR-2.** ffmpeg finds cuts, fades, loudness every 100 ms and silent ranges, with thresholds lowered for short events. [R§2.2, R§3]
- **FR-3.** Parakeet transcribes speech with word timestamps. Words inside silent ranges are dropped. [R§3]
- **FR-4.** PANNs tags sounds over time; librosa finds beats and tempo. [R§3]
- **FR-5.** All measurements run in parallel. [R§4.4]

**Merge and choose frames**

- **FR-6.** Code merges everything into one timeline. Every word, sound and beat is attached to the shot it falls in; a word spoken across a cut belongs to both and is flagged. [R§4.3]
- **FR-7.** Code first checks whether there are shots. With cuts, each shot is analysed on its own, in parallel. Without cuts, the whole video is one shot and is not split. [R§4.1]
- **FR-8.** A shot gets its first, middle and last frame; a shot longer than 10 seconds gets one frame every 3 seconds instead, at most 20. SigLIP 2 removes near-duplicates, and frames are resized before sending. [R§3]

**Describe**

- **FR-9.** One Claude call per shot, all in parallel. It gets the frames plus that shot's words, sounds and numbers, and fills fixed fields: what is on screen, what happens, framing (from a closed list), on-screen text, and who speaks. [R§4.4]
- **FR-10.** One Claude call reads the whole timeline and writes the summary and the structure (beginning, middle, end). It also joins what one shot cannot see alone, like the same person in shot 3 and shot 9. [R§4.4]
- **FR-11.** Claude never writes a time. Code rejects an answer that names a shot that does not exist or leaves a field empty. [R§4.3]

**Output**

- **FR-12.** One file, `timeline.json`: summary, transcript with times, shot list (start, end, on screen, framing, text), and audio (music, effects, silence, loudness, beats). [R§1]
- **FR-13.** One command runs it: video in, `timeline.json` out. No screen in this delivery.

## 7. Non-functional requirements

- **NFR-1.** Code where exactness is needed (time, cuts, loudness, merge, split); Claude where meaning is needed. [R§2.2]
- **NFR-2.** Every step writes its output to a file, and every Claude call logs model, tokens, cost and time, so a run can be followed step by step. This is where the learning becomes visible.
- **NFR-3.** All local parts run on my Mac. Only frames and text go to the Anthropic API. [R§1]
- **NFR-4.** One 60-second clip takes under 3 minutes and costs under $0.70. These are estimates from the research, checked in the test. [R§3, R§4.4]
- **NFR-5.** Each part is licence-checked before it is installed. The code lives in its own repo, made when realisation starts. [R§3, R§8]

## 8. Trade-offs

| Choice | What it costs | What it gives |
|---|---|---|
| 6 tools instead of 14 | No dissolves, no exact text timing, no camera moves, no measured speakers | Less to install and understand; every kept tool does what Claude cannot |
| Fixed chain, not an agent | Cannot decide to look closer | Predictable, repeatable, cheaper on 60 s |
| No re-look loop | No self-correction | Simpler; the test shows first whether one is needed |
| Split by shot only; a no-cut video is one call | A long single take runs in one call, not in parallel | No extra splitting rule; the same as Azure and AWS |
| JSON only | No captions file, no editing-software export | One contract; the rest are conversions for later |
| API, not subscription | Costs money per clip | Repeatable runs, with tokens and cost logged |

## 9. What "done" means

- One command turns a clip of up to 60 seconds into a `timeline.json` with all five parts: summary, transcript, shot list, audio and the merged timeline.
- Every time in the file comes from code, and every cut ffmpeg found is a shot in it.
- The log shows the measurements and the shot calls running in parallel, not one after another.
- A video with no cuts runs as one shot, in one call.
- It is compared with Gemini on hand-labelled clips.
- A short write-up: what worked, what failed, and which dropped tool I missed.

## 10. Open decisions

- **Test set and pass mark:** how many clips, and what counts as a pass. Set before testing, not after.
- **Fallbacks, only if the test asks for them:** TransNetV2 for missed dissolves, Silero for invented words, Apple Vision OCR for short text, a re-look loop for badly described shots, and splitting a long take by time if one call describes it too thinly.

## 11. Ethics and risk

- Test clips are my own or public videos, used only for analysis. Frames sent to the API are deleted after the run.
- Without voice detection, Parakeet may invent words over music. The test checks for this, and Silero is the fix.

## 12. Learning outcome: Advising

- Every requirement traces back to the research ([R§n]), so the advice can be checked against its source.
- I cut the toolset from 14 to 6 and gave each cut a reason and a fallback, instead of keeping everything the research found.
- The trade-offs say what each choice costs, not only why it was made.
- The advice says what not to build: no agent loop, no planner, no re-look loop, no extra exports, each with a reason.
- The scope matches the goal: a proof of concept I can fully explain, not the most complete system.

*Made with Claude Code (Claude Opus 5.5) at my direction. Based on the research document Video Analyser Research.*
