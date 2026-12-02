# Video Analyser: Architecture

**What it is.** The Video Analyser takes a short video (up to 60 s) and writes one file,
`timeline.json`, that an AI editor can read: where each shot starts and ends, every spoken word with
its time, music, effects and silences, and a short description of each shot. Small tools on the Mac
*measure*; Claude *describes*. The frame number (25 per second) is the only clock.

This document shows how it is built at three zoom levels (the C4 model: **context** = who and what
it talks to, **containers** = the running pieces, **components** = the steps inside the pipeline),
then why each choice was made. "Measured" marks a choice settled by a graded comparison
(*How It Was Built*).

## 1. Context (C4 level 1)

<div class="diagram">
<svg viewBox="0 0 760 330" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif" font-size="12">
<defs><marker id="a1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#445"/></marker></defs>
<rect x="20" y="30" width="170" height="74" rx="8" fill="#0b3d66"/>
<text x="105" y="58" fill="#fff" text-anchor="middle" font-weight="bold">Owner / editor</text>
<text x="105" y="76" fill="#cfe" text-anchor="middle">[person]</text>
<text x="105" y="92" fill="#fff" text-anchor="middle" font-size="11">gives a video ≤ 60 s</text>
<rect x="270" y="110" width="220" height="100" rx="8" fill="#1f6fb2"/>
<text x="380" y="140" fill="#fff" text-anchor="middle" font-weight="bold" font-size="14">Video Analyser</text>
<text x="380" y="158" fill="#dff" text-anchor="middle">[software system, on the Mac]</text>
<text x="380" y="178" fill="#fff" text-anchor="middle" font-size="11">measures with local tools,</text>
<text x="380" y="193" fill="#fff" text-anchor="middle" font-size="11">writes runs/&lt;id&gt;/timeline.json</text>
<rect x="570" y="30" width="170" height="74" rx="8" fill="#6b7280"/>
<text x="655" y="56" fill="#fff" text-anchor="middle" font-weight="bold">Anthropic API</text>
<text x="655" y="74" fill="#eee" text-anchor="middle">[external]</text>
<text x="655" y="90" fill="#fff" text-anchor="middle" font-size="11">Claude Opus 5.5 / Sonnet 5.5</text>
<rect x="570" y="230" width="170" height="74" rx="8" fill="#6b7280"/>
<text x="655" y="256" fill="#fff" text-anchor="middle" font-weight="bold">Model hubs</text>
<text x="655" y="274" fill="#eee" text-anchor="middle">[external]</text>
<text x="655" y="290" fill="#fff" text-anchor="middle" font-size="11">Hugging Face, Zenodo</text>
<rect x="20" y="230" width="170" height="74" rx="8" fill="#fff" stroke="#888" stroke-dasharray="5 4"/>
<text x="105" y="254" fill="#333" text-anchor="middle" font-weight="bold">Gemini API</text>
<text x="105" y="272" fill="#666" text-anchor="middle">[comparison only]</text>
<text x="105" y="288" fill="#333" text-anchor="middle" font-size="11">the Part 3 comparison</text>
<line x1="190" y1="80" x2="268" y2="130" stroke="#445" stroke-width="1.5" marker-end="url(#a1)"/>
<text x="96" y="150" fill="#334" font-size="11">video in,</text><text x="96" y="164" fill="#334" font-size="11">timeline.json out</text>
<line x1="490" y1="130" x2="568" y2="80" stroke="#445" stroke-width="1.5" marker-end="url(#a1)"/>
<text x="500" y="128" fill="#334" font-size="11">frames + text →</text><text x="500" y="142" fill="#334" font-size="11">← shot forms, summary</text>
<line x1="568" y1="262" x2="492" y2="200" stroke="#445" stroke-width="1.5" marker-end="url(#a1)"/>
<text x="440" y="240" fill="#334" font-size="11">weights, first run only</text>
<line x1="270" y1="200" x2="192" y2="255" stroke="#888" stroke-width="1.5" stroke-dasharray="5 4" marker-end="url(#a1)"/>
</svg>
</div>

| Element | Role | Crosses the Mac's edge? |
|---|---|---|
| Owner / editor | Starts a run (`va analyse <video>`), reads `timeline.json` | – |
| Video Analyser | Measures cuts, speech, sounds and beats locally; asks Claude to describe each shot | – |
| Anthropic API | Fills one fixed form per shot, and the summary | yes: resized frames and text, never the video |
| Model hubs | Parakeet, PANNs and SigLIP 2 weights, downloaded once (TransNetV2 ships in its package) | download only |
| Gemini 4 Carbon | the Part 3 comparison only | yes: the 22 test clips, then deleted |

## 2. Containers (C4 level 2)

<div class="diagram">
<svg viewBox="0 0 760 360" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif" font-size="12">
<defs><marker id="a2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#445"/></marker></defs>
<rect x="8" y="8" width="744" height="344" rx="10" fill="#f3f7fb" stroke="#1f6fb2" stroke-dasharray="6 4"/>
<text x="20" y="28" fill="#1f6fb2" font-weight="bold">Video Analyser (the Mac)</text>
<rect x="24" y="44" width="150" height="62" rx="8" fill="#1f6fb2"/>
<text x="99" y="68" fill="#fff" text-anchor="middle" font-weight="bold">va (CLI)</text>
<text x="99" y="86" fill="#dff" text-anchor="middle" font-size="11">Python, argparse</text>
<rect x="220" y="44" width="250" height="110" rx="8" fill="#1f6fb2"/>
<text x="345" y="68" fill="#fff" text-anchor="middle" font-weight="bold">Pipeline (analyser)</text>
<text x="345" y="86" fill="#dff" text-anchor="middle" font-size="11">Python 3.12, LangGraph StateGraph,</text>
<text x="345" y="101" fill="#dff" text-anchor="middle" font-size="11">Pydantic forms, anthropic SDK</text>
<text x="345" y="124" fill="#fff" text-anchor="middle" font-size="11">steps, checks, retry, cost log</text>
<rect x="520" y="44" width="215" height="110" rx="8" fill="#2f855a"/>
<text x="627" y="66" fill="#fff" text-anchor="middle" font-weight="bold">Local tools</text>
<text x="627" y="84" fill="#e6ffe6" text-anchor="middle" font-size="11">ffmpeg 9.1 (cuts, silence, loudness)</text>
<text x="627" y="99" fill="#e6ffe6" text-anchor="middle" font-size="11">TransNetV2 · Parakeet (MLX, GPU)</text>
<text x="627" y="114" fill="#e6ffe6" text-anchor="middle" font-size="11">PANNs Cnn14 (PyTorch, CPU)</text>
<text x="627" y="129" fill="#e6ffe6" text-anchor="middle" font-size="11">librosa · SigLIP 2 (PyTorch)</text>
<rect x="220" y="200" width="250" height="70" rx="8" fill="#334155"/>
<text x="345" y="224" fill="#fff" text-anchor="middle" font-weight="bold">Run store</text>
<text x="345" y="242" fill="#e2e8f0" text-anchor="middle" font-size="11">runs/&lt;id&gt;/: one JSON per step, frames/,</text>
<text x="345" y="257" fill="#e2e8f0" text-anchor="middle" font-size="11">timeline.json, run.json (cost, time)</text>
<rect x="24" y="200" width="150" height="120" rx="8" fill="#7c3aed"/>
<text x="99" y="224" fill="#fff" text-anchor="middle" font-weight="bold">Lab</text>
<text x="99" y="242" fill="#f3e8ff" text-anchor="middle" font-size="11">analyser/lab</text>
<text x="99" y="262" fill="#fff" text-anchor="middle" font-size="11">clip builder + truth,</text>
<text x="99" y="277" fill="#fff" text-anchor="middle" font-size="11">scorer, decision rule,</text>
<text x="99" y="292" fill="#fff" text-anchor="middle" font-size="11">1 fps simulation</text>
<rect x="520" y="200" width="215" height="70" rx="8" fill="#fff" stroke="#888" stroke-dasharray="5 4"/>
<text x="627" y="224" fill="#333" text-anchor="middle" font-weight="bold">Server + screens</text>
<text x="627" y="242" fill="#666" text-anchor="middle" font-size="11">FastAPI + React, Console &amp; Tape</text>
<text x="627" y="257" fill="#666" text-anchor="middle" font-size="11">[not built yet]</text>
<line x1="174" y1="75" x2="218" y2="75" stroke="#445" stroke-width="1.5" marker-end="url(#a2)"/>
<line x1="470" y1="100" x2="518" y2="100" stroke="#445" stroke-width="1.5" marker-end="url(#a2)"/>
<text x="474" y="92" fill="#334" font-size="10">calls</text>
<line x1="345" y1="154" x2="345" y2="198" stroke="#445" stroke-width="1.5" marker-end="url(#a2)"/>
<text x="352" y="180" fill="#334" font-size="10">every step writes a file</text>
<line x1="174" y1="235" x2="218" y2="235" stroke="#445" stroke-width="1.5" marker-end="url(#a2)"/>
<text x="178" y="252" fill="#334" font-size="10">reads, scores</text>
<line x1="99" y1="200" x2="99" y2="108" stroke="#445" stroke-width="1.5" marker-end="url(#a2)"/>
<text x="104" y="160" fill="#334" font-size="10">runs clips</text>
<line x1="520" y1="235" x2="472" y2="235" stroke="#888" stroke-dasharray="5 4" stroke-width="1.5" marker-end="url(#a2)"/>
<text x="345" y="300" fill="#1f6fb2" text-anchor="middle" font-size="11">Pipeline → Anthropic API: chosen frames + text only (see C1)</text>
</svg>
</div>

| Container | Technology | Job |
|---|---|---|
| `va` | Python CLI | `va analyse <video>` with `--arch`, `--frames`, `--shot-model`, `--measure-only` |
| Pipeline | LangGraph, Pydantic, anthropic SDK | runs the steps in order and in parallel; checks every answer in code |
| Local tools | ffmpeg, Parakeet (MLX), PANNs, librosa, SigLIP 2 | everything that measures; no network after the first download |
| Run store | files | every step's output, frames, `timeline.json`, `run.json` with cost and time |
| Lab | Python | builds test clips whose truth is known, scores runs, applies the decision rule |
| Server + screens | FastAPI + React | not built yet (next step) |

## 3. Components of the pipeline (C4 level 3)

<div class="diagram">
<svg viewBox="0 0 760 390" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica, Arial, sans-serif" font-size="12">
<defs><marker id="a3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#445"/></marker></defs>
<g text-anchor="middle">
<rect x="315" y="10" width="130" height="36" rx="6" fill="#334155"/><text x="380" y="33" fill="#fff" font-weight="bold">prepare</text>
<rect x="10" y="80" width="138" height="46" rx="6" fill="#2f855a"/><text x="79" y="100" fill="#fff" font-weight="bold">cuts</text><text x="79" y="116" fill="#e6ffe6" font-size="10">TransNetV2: shot borders</text>
<rect x="160" y="80" width="138" height="46" rx="6" fill="#2f855a"/><text x="229" y="100" fill="#fff" font-weight="bold">ffmpeg</text><text x="229" y="116" fill="#e6ffe6" font-size="10">black · silence · LUFS</text>
<rect x="310" y="80" width="138" height="46" rx="6" fill="#2f855a"/><text x="379" y="100" fill="#fff" font-weight="bold">speech</text><text x="379" y="116" fill="#e6ffe6" font-size="10">Parakeet: words + frames</text>
<rect x="460" y="80" width="138" height="46" rx="6" fill="#2f855a"/><text x="529" y="100" fill="#fff" font-weight="bold">sounds</text><text x="529" y="116" fill="#e6ffe6" font-size="10">PANNs: music, effects</text>
<rect x="610" y="80" width="138" height="46" rx="6" fill="#2f855a"/><text x="679" y="100" fill="#fff" font-weight="bold">beats</text><text x="679" y="116" fill="#e6ffe6" font-size="10">librosa: beats, tempo</text>
<rect x="290" y="160" width="180" height="46" rx="6" fill="#334155"/><text x="380" y="180" fill="#fff" font-weight="bold">merge</text><text x="380" y="196" fill="#e2e8f0" font-size="10">shots = spine; words, sounds placed</text>
<rect x="290" y="232" width="180" height="46" rx="6" fill="#334155"/><text x="380" y="252" fill="#fff" font-weight="bold">frames</text><text x="380" y="268" fill="#e2e8f0" font-size="10">rule + SigLIP 2 de-duplication</text>
<rect x="60" y="306" width="125" height="40" rx="6" fill="#fff" stroke="#1f6fb2" stroke-dasharray="4 3"/><text x="122" y="331" fill="#1f6fb2" font-size="11">describe_shot 1</text>
<rect x="195" y="306" width="125" height="40" rx="6" fill="#fff" stroke="#1f6fb2" stroke-dasharray="4 3"/><text x="257" y="331" fill="#1f6fb2" font-size="11">describe_shot 2</text>
<rect x="330" y="306" width="125" height="40" rx="6" fill="#fff" stroke="#1f6fb2" stroke-dasharray="4 3"/><text x="392" y="331" fill="#1f6fb2" font-size="11">describe_shot N</text>
<rect x="520" y="306" width="125" height="40" rx="6" fill="#1f6fb2"/><text x="582" y="324" fill="#fff" font-size="11" font-weight="bold">describe_all</text><text x="582" y="338" fill="#dff" font-size="9">A, Sonnet (default)</text>
<rect x="660" y="232" width="90" height="46" rx="6" fill="#1f6fb2"/><text x="705" y="252" fill="#fff" font-weight="bold">summary</text><text x="705" y="268" fill="#dff" font-size="10">text only</text>
<rect x="660" y="330" width="90" height="40" rx="6" fill="#334155"/><text x="705" y="348" fill="#fff" font-weight="bold">end</text><text x="705" y="362" fill="#e2e8f0" font-size="9">timeline.json</text>
</g>
<g stroke="#445" stroke-width="1.3" fill="none" marker-end="url(#a3)">
<line x1="350" y1="46" x2="85" y2="78"/><line x1="365" y1="46" x2="232" y2="78"/><line x1="380" y1="46" x2="379" y2="78"/><line x1="395" y1="46" x2="525" y2="78"/><line x1="410" y1="46" x2="672" y2="78"/>
<line x1="79" y1="126" x2="305" y2="158"/><line x1="229" y1="126" x2="345" y2="158"/><line x1="379" y1="126" x2="380" y2="158"/><line x1="529" y1="126" x2="415" y2="158"/><line x1="679" y1="126" x2="455" y2="158"/>
<line x1="380" y1="206" x2="380" y2="230"/>
<line x1="330" y1="278" x2="125" y2="304" stroke-dasharray="4 3"/><line x1="360" y1="278" x2="258" y2="304" stroke-dasharray="4 3"/><line x1="390" y1="278" x2="392" y2="304" stroke-dasharray="4 3"/><line x1="440" y1="278" x2="575" y2="304"/>
<line x1="455" y1="320" x2="658" y2="262" stroke-dasharray="4 3"/><line x1="645" y1="315" x2="670" y2="280"/>
<line x1="705" y1="278" x2="705" y2="328"/>
</g>
<text x="460" y="26" fill="#2f855a" font-size="10">five at the same time; merge waits for all</text>
<text x="60" y="372" fill="#1f6fb2" font-size="10">dashed: B, one Claude call per shot in parallel (LangGraph Send), the quality mode with Opus</text>
</svg>
</div>

| Component | Kind | Takes → gives | Saved as |
|---|---|---|---|
| prepare | code | video → constant-frame-rate copy, mono 32 kHz audio, refuses > 60 s | `prepare.json` |
| cuts | TransNetV2 | video → shot borders, hard cuts and gradual transitions (threshold 0.5) | `cuts.json` |
| ffmpeg | code | black ranges, silences (−50 dB, 0.3 s), loudness every 100 ms; its own scdet cuts are logged for comparison | `ffmpeg.json` |
| speech | Parakeet | audio → words with start and end frames | `speech.json` |
| sounds | PANNs | audio → music and effect tags (speech labels left to Parakeet); threshold 0.10, tuned on practice clips | `sounds.json` |
| beats | librosa | audio → beat frames, tempo | `beats.json` |
| merge | code | the five → shots as the spine, each word, sound and beat placed in its shot; a word ≥ 80% inside silence is dropped | `merged.json` |
| frames | code + SigLIP 2 | per shot: the frames Claude sees, resized to fit 1280×720, near-duplicates (cosine ≥ 0.95) removed | `frames/`, `frames.json` |
| describe_all (default) | Claude Sonnet | every shot's frames, each labelled "Shot N", + what is said and heard per shot → one `ShotDescription` per shot; checked in code, one retry for the shots that failed, then `failed` | `shots/all.json`, `shots/shot-N.json` |
| describe_shot (quality mode) | Claude Opus | one call per shot, in parallel: the same form, the same checks | `shots/shot-N.json` |
| summary | Claude | all shot forms + transcript + sounds (text only) → summary, structure, locations | `summary.json` |
| end | code | the State → `timeline.json`, `run.json` | |

## 4. Design decisions, and what the tests said

| Decision | Chosen | Why | What the tests said |
|---|---|---|---|
| The clock | The frame number; `prepare` makes a constant-frame-rate copy; seconds only derived | Claude and tools never disagree about time | 29.97 fps clip: every found cut on the exact frame (bias 0). **Measured** |
| Who measures | Code and small local models on every frame; Claude only describes | exactness where it matters, judgement where it is needed | Cuts on every frame beat 1 fps on 26 of 26 clips (cut grade 9.4 vs 0.8), for $0. **Measured** |
| Cut detector | **TransNetV2** (learned), not ffmpeg scdet | sees gradual transitions; ignores flashes and fast pans | clearly better on 26 clips (6 wins, 0 losses): action 168/173 on the right frame with 0 false cuts, vs 157 with 10 false; found the dissolve; 3.2 s vs 0.2 s per clip, free. **Measured** |
| How Claude answers | Fixed Pydantic forms with closed lists; checked in code; one retry, then `failed` | a rule catches a wrong answer, not another model | 0 failed shots in 109 real Claude runs (other than shots with no frame under 1 fps) |
| Splitting | By shot: every shot gets its own form; **one call for all shots (A)** by default, one call per shot (B) as the quality mode | cuts are natural borders; one call repeats the instructions once instead of per shot | on 18 clips, no clear quality difference (B won 3, A 0, 15 ties); A 31% cheaper, a little slower (20 s vs 14 s per clip). **Measured** |
| Frames per shot | First, middle, last (one every 3 s over 10 s), resized to fit 1280×720, near-duplicates removed with SigLIP 2 | enough to read a shot, cheap | 1 fps left 14% of shots with no frame (out); every frame cost 1.6× for the same quality. **Measured** |
| Models | **Sonnet** for the shots, **Opus** for the summary; one setting each | lets price and quality be traded per call type | on 18 clips (with B) and 17 (with A), no clear difference; Sonnet 44% cheaper. A + Sonnet: $0.27 per minute (was $0.68), every video type under the $0.70 limit. **Measured** |
| Effort | "medium" for every call, no server-side model fallback | a fair comparison needs the same settings and no silent switch | – |
| Orchestration | LangGraph: parallel edges for the five measuring tools, `Send` for the shots, reducers to collect | the graph is the workflow; parallel where nothing depends on anything | the five tools overlap in time (tested); shots run in parallel |
| Saving | Every step writes a file; every call logs tokens, images, cost, time | a run can be followed and audited; it made the budget guard possible | the Part 2 runner stopped itself at a fixed budget |
| Truth | A separate lab builds clips with known answers; nothing is labelled by hand or drafted from a tool's output | the tools cannot grade themselves | found its own bug (frame counter restarts) before any comparison |
| Reference matching | Not with embeddings (Mistral embed tested locally and not adopted) | the supervisor's idea: find the closest reference clip | camera move: every embedding at chance (right 28-32% of the time, zoom direction 50%); optical flow right 88%, zoom direction 100%. **Measured** |
| Local measurement vs one big model | Measure on every frame locally; Claude only describes | an editor needs exact frames | against Gemini 4 Carbon on 18 clips: timing 9.0 vs 4.1 (18-0), editing 9.0 vs 5.4 (13-2), completeness and understanding no clear difference; Gemini half the price, 4× slower, found more real sounds. **Measured** |
| Screen | FastAPI + React, only shows | logic stays in Python | not built yet |

**What the architecture costs.** Cost follows the number of shots, not the length. With the
default (A + Sonnet): about $0.08 per minute for a podcast, $0.28 for animation, $0.46 for fast-cut
action (with B + Opus these were $0.20, $0.71 and $1.29). Time is 10-25 s per 20 s clip, far under
the 180 s per minute limit. The price of the cheap default: on 17 clips it made 13 more mistakes
than B + Opus, 9 of them on tiny people in wide room shots.

**Weak points found by the tests, and what was done.** The first cut detector (scdet) saw hard
cuts only; TransNetV2 replaced it (a fade's cut still comes 8 frames late, and a 1-frame shot can be
missed). Parakeet starts a sentence's first word about 0.25 s early and stretches its last word;
merge now drops a word only when at least 80% of it is silent, so these edge words are kept. That
timing still flows into Claude's speaker field (5 of 7 speaker errors of B + Opus on the first
clips). PANNs finds short effects only after its threshold was lowered to 0.10 on practice clips,
and still only 8 of 18 test effects; on real phone videos it found 6 of 18 sounds where Gemini found
15. The sound step is the weakest part of the analyser and the first thing to replace.

