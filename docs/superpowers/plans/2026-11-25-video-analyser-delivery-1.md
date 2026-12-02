# Video Analyser (Delivery 1) Implementation Plan, in three parts

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, together with the owner: one task, show it running, stop for the go-ahead. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One command (and later one screen) turns a video of up to 60 s into `runs/<id>/timeline.json`: summary, structure, locations, shots, transcript, audio and a per-step run log. It is built in three parts, and each part ends with one measured comparison and a short report.

**Architecture:** A Python package `analyser` holds a LangGraph pipeline: `prepare` → four measurements in parallel (ffmpeg, Parakeet, PANNs, librosa) → `merge` → `frames` (+ SigLIP 2) → either one `describe_shot` per shot in parallel (architecture B) or one `describe_all` call (architecture A) (Claude) → `summary` (Claude) → `end`. Every node writes its own file in the run folder. A lab package (`analyser/lab/`) holds the hand labels, the scoring, the 1 fps simulation and the Gemini runner. A FastAPI server streams the graph's steps to a React + Vite screen that only shows.

**Tech Stack:** Python 3.12 (uv), LangGraph, Pydantic 2, anthropic SDK, ffmpeg/ffprobe, parakeet-mlx, panns_inference, librosa, transformers (SigLIP 2), google-genai (Part 3 only), FastAPI + uvicorn, pytest; React 19 + Vite + TypeScript, Vitest, json-schema-to-typescript.

**Spec:** `docs/source/3 - Video Analyser Design.md` (authority), `docs/source/2 - Video Analyser Requirements.md` (FR/NFR numbers), `docs/source/1 - Video Analyser Research.md` (version 2: §2.1 on 1 fps, §1 the four criteria, §4.4 architectures A and B), `docs/analysis.md` (disagreements and the choices taken here), mockups in `docs/screens/` and their sources in `docs/screens/source/`.

## How the work is split: three parts

Each part builds one piece, then runs one comparison on the same hand-labelled clips, and ends with a short report (5 pages at most): **what was built and how, what was compared, what I learned**. The expectation is written and committed *before* the comparison runs, so the result cannot bend it.

| Part | Builds | Compares | The question | Costs |
|------|--------|----------|--------------|-------|
| **1. Measure** (Tasks 1-13) | `prepare`, ffmpeg, Parakeet, PANNs, librosa, `merge`; hand labels; scoring | **Every frame vs 1 frame per second.** Our cuts are measured on every frame. The same video sampled at 1 fps (how Gemini looks, Research §2.1) is cut-detected too. Both are scored against the hand labels. | How many cuts and short shots does 1 fps miss, and by how many frames is it off? | Nothing: local only |
| **2. Describe** (Tasks 14-21) | `frames`, Claude per shot, Claude for all shots, summary, `timeline.json` | **Architecture A vs B**, and **frame choice: first-middle-last vs 1 per second.** B is one Claude call per shot, A one call for all shots. Then B again, fed one frame per second instead of first, middle and last. Only one thing changes per comparison. | Is splitting per shot worth its cost? Do three chosen frames beat one every second? | About $1-2 per clip |
| **3. Compare with Gemini** (Tasks 22-29) | Server, the four screens, a Gemini runner, the full scoring | **Our analyser vs Gemini** on the four criteria of Research v2: timeline completeness, temporal accuracy, editing usefulness, overall understanding; plus cost and time | To what extent does it match Gemini? (the research question) | Claude + Gemini per clip |

The parts build on each other: Part 1 makes the labels and the scoring that Parts 2 and 3 reuse; Part 2 adds Claude to Part 1's timeline; Part 3 puts it all on screen and adds Gemini. The reports go in `docs/reports/`. A part starts only after the owner has approved the report of the part before.

## Global Constraints

- Videos are 60 seconds at most; longer is refused in `prepare`.
- The frame number is the only clock. Every stored time is a frame number; seconds are derived as `frame * fps_den / fps_num`. Claude never writes a time (FR-1, FR-11).
- ffmpeg thresholds lowered for short events: `blackdetect` d=0.1, `silencedetect` d=0.3 noise=-50dB, loudness every 100 ms (FR-2).
- Frames per shot (the default rule, `first-middle-last`): first, middle, last; a shot over 10 s gets one frame every 3 s instead, at most 20. Resized to fit 1280×720 (or 720×1280 portrait) before sending (FR-8).
- Architecture B (the default): one Claude call per shot, all in parallel; a video with no cuts is one shot and one call (FR-7, FR-9). Architecture A (for the comparison): one call with every shot's frames.
- Checks are yes/no rules in code. A rejected answer is asked once more; if it fails again it is marked `failed` and the run continues (Design §5). No AI judges another AI, and no AI scores a result: scores are computed by code against hand labels.
- A tool that fails stops the run, and the run shows which step failed and why (Design §5).
- Every step writes its file in `runs/<run id>/`; every API call logs model, input/output tokens, images, cost and seconds (NFR-2).
- Models: `claude-opus-5-5` ($4 in / $20 out per million tokens) and `claude-sonnet-5-5` ($2 / $10). One setting for shot calls, one for the summary. Default Opus for both. `output_config.effort` is `"medium"` for both, so the comparison is fair.
- No server-side model fallback: the run compares models, so a silent switch would spoil the comparison. A refusal counts as a rejected answer.
- Every item in `timeline.json` has a start, an end and an id made by code (Research v2, "editing usefulness"): shots `1..N`, words `w1..`, sounds `s1..`, silences `q1..`, black ranges `b1..`. Beats are single frames and keep only a frame.
- Tests never call any paid API; every real run is the owner's press.
- Each part's licence (code and model weights) and each outside service's data terms go in `docs/licences.md` before it is installed or used; anything non-commercial or unclear stops the task and goes to the owner (NFR-5).
- Hand labels are made by the owner by looking at the video, never drafted from a tool's output, so the tools cannot grade themselves.
- Each report is 5 pages at most (as a guide: about 1,800 words plus tables), in four sections: what was built and how · what was compared · what I learned · next.

## Review Focus

1. **A phone video with a variable frame rate.** Expected: `prepare` converts it to a constant rate so frame numbers and seconds agree. Test in Task 3 (`test_prepare_makes_constant_frame_rate`).
2. **A video with no audio track.** Expected: speech, sounds and beats return empty results and the run completes. Tests in Task 3 (`has_audio` false) and Task 8 (`test_graph_runs_without_audio`).
3. **A cut on the first or last frame, or two cuts one frame apart.** Expected: no empty shots, no zero-length shots. Test in Task 9 (`test_shots_ignore_edge_cuts_and_keep_one_frame_shots`).
4. **The API errors or refuses on one shot, or architecture A's answer leaves a shot out.** Expected: treated as a rejected answer (one retry, then `failed`); other shots and the summary still run. Tests in Task 16 (`test_api_error_counts_as_rejected_answer`) and Task 17 (`test_a_missing_shot_retries_whole_call`).
5. **Labels made on a different copy of the video than the run.** Expected: `va score` refuses with "labels are for N frames, the run has M" instead of scoring shifted frames. Test in Task 11 (`test_score_refuses_labels_for_other_frame_count`).

---

# Part 1: Measure

Local tools only, no Claude. Ends with **Comparison 1: every frame vs 1 frame per second**, and Report 1.

---

### Task 1: Project skeleton, ffmpeg and the test clips

**Files:**
- Create: `pyproject.toml`, `analyser/__init__.py`, `analyser/cli.py`, `tests/conftest.py`, `tests/clips/make_clips.py`, `docs/licences.md`
- Modify: `.gitignore` (add `clips/` and `tests/clips/out/`)

**Interfaces:**
- Produces: CLI entry point `va = "analyser.cli:main"`; pytest fixture `clips: dict[str, Path]` with keys `cuts`, `fast_cuts`, `one_take`, `speech`, `no_audio`, `too_long`, `ntsc`; marker `slow`.

- [ ] **Step 1: Install ffmpeg and set up the package**

Run: `brew install ffmpeg`, then `uv init --package --python 3.12 --name video-analyser .` (package dir renamed to `analyser`), `uv add pydantic`, `uv add --dev pytest ruff`. Register the marker `slow` in `pyproject.toml`.

- [ ] **Step 2: Start `docs/licences.md`**

A table: part · version · code licence · weights licence · source link · checked on. First row: ffmpeg (check the Homebrew build's licence with `ffmpeg -L`).

- [ ] **Step 3: Write `tests/clips/make_clips.py`**

`make_clips(out_dir: Path) -> dict[str, Path]`, built with ffmpeg `lavfi` and macOS `say`, cached in `tests/clips/out/` (git-ignored):
- `cuts`: 640×360, 25 fps, 6 s; red 2 s, green 2 s, blue 2 s (cuts at frames 50 and 100); 440 Hz sine for 5 s then 1 s of silence.
- `fast_cuts`: 640×360, 25 fps, 4 s; red frames 0-36, green 37-48 (a 0.48 s shot), blue 49-99 (cuts at frames 37 and 49); sine audio. This is the clip where 1 fps goes wrong.
- `one_take`: `testsrc` 4 s, 25 fps, sine audio, no cuts.
- `speech`: `say -o` "The quick brown fox jumps over the lazy dog" on a grey 25 fps picture.
- `no_audio`: 3 s grey, no audio stream.
- `too_long`: 61 s, 160×90, 5 fps.
- `ntsc`: 3 s `testsrc` at 30000/1001 fps.

- [ ] **Step 4: Write the fixture and a smoke test**

`tests/test_clips.py::test_clips_exist` asserts every key exists and `ffprobe` reads it. `va --help` prints usage.

- [ ] **Step 5: Run and commit**

Run: `uv run pytest -v` → PASS. Commit `chore: project skeleton, ffmpeg and test clips`. **Stop: show the owner the clips and the empty CLI.**

---

### Task 2: The measurement forms and the frame clock

**Files:**
- Create: `analyser/forms.py`, `analyser/clock.py`
- Test: `tests/test_forms.py`, `tests/test_clock.py`

**Interfaces:**
- Produces (all Pydantic `BaseModel`s in `analyser/forms.py`; every `*_frame` is an int, every range is `[start, end)`):
  - `VideoInfo(file: str, frames: int, fps_num: int, fps_den: int, width: int, height: int, has_audio: bool)`
  - `FrameRange(id: str, start_frame: int, end_frame: int)` (ids `q1..` for silences, `b1..` for black ranges)
  - `LoudnessPoint(frame: int, lufs: float)`
  - `FfmpegResult(cuts: list[int], black: list[FrameRange], silences: list[FrameRange], loudness: list[LoudnessPoint])`
  - `Word(id: str, text: str, start_frame: int, end_frame: int, sentence: int)` (ids `w1..` in time order)
  - `SoundTag(id: str, label: str, kind: Literal["music","effect"], start_frame: int, end_frame: int, score: float)` (ids `s1..` in time order)
  - `BeatsResult(tempo_bpm: float, beats: list[int])`
  - `Shot(id: int, start_frame: int, end_frame: int, words: list[int], sounds: list[int], beats: list[int], frames: list[int] = [])` (word/sound indices into the merged lists)
  - `TranscriptWord(Word)` + `shots: list[int]`, `crosses_cut: bool`
  - `Merged(shots: list[Shot], transcript: list[TranscriptWord], sounds: list[SoundTag], dropped_words: list[Word])`
  - `StepLog(step: str, seconds: float, note: str)`
- Produces (`analyser/clock.py`): `seconds(frame: int, info: VideoInfo) -> float`, `to_frame(t: float, info: VideoInfo) -> int` (rounds to nearest frame).
- The Claude forms (`ShotDescription`, `Timeline`, …) are added in Part 2, Task 14.

- [ ] **Step 1: Write the failing tests**

```python
def test_clock_round_trip_ntsc():
    info = VideoInfo(file="x", frames=90, fps_num=30000, fps_den=1001, width=1, height=1, has_audio=True)
    assert seconds(30, info) == pytest.approx(1.001)
    assert to_frame(1.001, info) == 30

def test_word_and_range_ids_are_kept():
    # a Merged with one word and one sound dumps with id, start_frame, end_frame on each
    ...
```

- [ ] **Step 2: Run, see them fail, implement, see them pass**

Run: `uv run pytest tests/test_forms.py tests/test_clock.py -v`: FAIL (import), then PASS.

- [ ] **Step 3: Commit**

`feat: measurement forms and frame clock`. **Stop: walk the owner through `forms.py`.**

---

### Task 3: `prepare`, the check before anything is measured

**Files:**
- Create: `analyser/steps/prepare.py`, `analyser/runs.py`
- Test: `tests/steps/test_prepare.py`, `tests/test_runs.py`

**Interfaces:**
- Produces: `new_run_dir(root: Path, video: Path) -> Path` (`runs/<YYYYMMDD-HHMMSS>-<video stem>/`); `save_json(run_dir: Path, name: str, model: BaseModel | list | dict) -> Path`; `class StepFailed(Exception)` with `.step: str` and `.reason: str`.
- Produces: `prepare(video: Path, run_dir: Path) -> VideoInfo`. It writes `run_dir/video.mp4` (constant frame rate at the source's average rate, H.264) and, if there is audio, `run_dir/audio.wav` (mono, 32 kHz), then `prepare.json`. It raises `StepFailed("prepare", …)` for over 60 s or no video stream.

- [ ] **Step 1: Write the failing tests**

`test_prepare_cuts_clip` (`frames == 150`, `fps_num/fps_den == 25/1`, `has_audio`), `test_prepare_makes_constant_frame_rate` (on `ntsc`: `ffprobe -count_frames` of `video.mp4` equals `info.frames`, and `r_frame_rate == avg_frame_rate`), `test_prepare_no_audio` (`has_audio is False`, no `audio.wav`), `test_prepare_refuses_over_60_seconds` (reason contains "60"), `test_prepare_refuses_non_video` (a `.txt` file).

- [ ] **Step 2: Run, fail, implement, pass**

ffprobe for the facts (`-show_streams -show_format -of json`); ffmpeg `-fps_mode cfr -r <avg_frame_rate>` for the copy; `-vn -ac 1 -ar 32000` for the audio.

- [ ] **Step 3: Commit**

`feat: prepare step`. **Stop: run it on one of the owner's own clips and open the run folder together.**

---

### Task 4: The ffmpeg step: cuts, fades, loudness, silence

**Files:**
- Create: `analyser/steps/ffmpeg_measure.py`
- Test: `tests/steps/test_ffmpeg_measure.py`

**Interfaces:**
- Consumes: `VideoInfo`, `FfmpegResult`, `to_frame`.
- Produces: `measure_ffmpeg(run_dir: Path, info: VideoInfo) -> FfmpegResult`, plus pure parsers `parse_scdet(log: str, info) -> list[int]`, `parse_black(log: str, info) -> list[FrameRange]`, `parse_silence(log: str, info) -> list[FrameRange]`, `parse_loudness(log: str, info) -> list[LoudnessPoint]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_cuts_clip(clips, tmp_path):
    info = prepare(clips["cuts"], tmp_path)
    r = measure_ffmpeg(tmp_path, info)
    assert r.cuts == [50, 100]
    assert len(r.silences) == 1 and abs(r.silences[0].start_frame - 125) <= 2
    assert abs(r.silences[0].end_frame - 150) <= 2
    assert 55 <= len(r.loudness) <= 61          # one point every 100 ms over 6 s
def test_fast_cuts_clip(clips, tmp_path): ...    # r.cuts == [37, 49]
def test_one_take_has_no_cuts(clips, tmp_path): ...  # r.cuts == []
```

Plus one test per parser on a pasted log snippet with exact expected frames.

- [ ] **Step 2: Run, fail, implement, pass**

Filters: `scdet=threshold=10` (read `lavfi.scd.time` from the log), `blackdetect=d=0.1:pix_th=0.10`, `silencedetect=noise=-50dB:d=0.3`, `ebur128` (momentary `M:` every 100 ms). Skip the audio filters when `has_audio` is false. Look at the raw logs first with the owner; that is where the parsers come from.

- [ ] **Step 3: Commit**

`feat: ffmpeg measurements`. **Stop: show the raw log next to the parsed JSON.**

---

### Task 5: The speech step (Parakeet)

**Files:**
- Create: `analyser/steps/speech.py`
- Test: `tests/steps/test_speech.py`

**Interfaces:**
- Produces: `transcribe(run_dir: Path, info: VideoInfo) -> list[Word]` (returns `[]` when `has_audio` is false) and the pure `tokens_to_words(sentences, info) -> list[Word]`.

- [ ] **Step 1: Check the licence, install, look at the raw output**

Add parakeet-mlx and `mlx-community/parakeet-tdt-0.6b-v3` to `docs/licences.md`, then `uv add parakeet-mlx`. Run it once on `speech` and print the result object with the owner, to confirm the attribute names for sentences and their timed tokens.

- [ ] **Step 2: Write the failing tests**

`test_tokens_to_words` with hand-made token objects (`" qu"`, `"ick"`, `" fox"` → words `quick`, `fox`; a word's start is its first token's start, its end its last token's end). `@pytest.mark.slow test_speech_clip`: words include `quick`, `brown`, `fox`, start frames increase.

- [ ] **Step 3: Run, fail, implement, pass, commit**

`feat: speech step`. **Stop: show the words with their frames.**

---

### Task 6: The sounds step (PANNs)

**Files:**
- Create: `analyser/steps/sounds.py`
- Test: `tests/steps/test_sounds.py`

**Interfaces:**
- Produces: `tag_sounds(run_dir: Path, info: VideoInfo) -> list[SoundTag]` (`[]` without audio) and the pure `framewise_to_tags(scores: np.ndarray, labels: list[str], hop_s: float, info, threshold: float = 0.3, min_s: float = 0.2) -> list[SoundTag]`.

- [ ] **Step 1: Check the licence, install**

`panns_inference` code and the `Cnn14_DecisionLevelMax` checkpoint into `docs/licences.md`; `uv add panns-inference librosa`. The `SoundEventDetection` model gives one row of 527 scores every 10 ms.

- [ ] **Step 2: Write the failing tests**

`test_framewise_to_tags`: a 100×3 matrix where label 1 is 0.9 for rows 20-59 and label 2 is 0.9 for rows 70-71 (shorter than `min_s`) → one tag, label 1, frames `to_frame(0.2)`..`to_frame(0.6)`. `test_music_label_is_music_kind`: label `"Music"` → `kind == "music"`. Speech labels (`"Speech"`, `"Narration, monologue"`) are left out, because Parakeet covers speech. `@pytest.mark.slow test_sounds_on_sine`: runs without error on `cuts`.

- [ ] **Step 3: Run, fail, implement, pass, commit**

`feat: sounds step`. **Stop: show the tags for one of the owner's clips.**

---

### Task 7: The beats step (librosa)

**Files:**
- Create: `analyser/steps/beats.py`
- Test: `tests/steps/test_beats.py`

**Interfaces:**
- Produces: `find_beats(run_dir: Path, info: VideoInfo) -> BeatsResult` (`BeatsResult(tempo_bpm=0, beats=[])` without audio).

- [ ] **Step 1: Write the failing test**

`test_click_track_120_bpm`: write 8 s of `librosa.clicks` at 0.5 s intervals to `audio.wav` → `tempo_bpm` within 2 of 120, beat frames 12-13 apart at 25 fps.

- [ ] **Step 2: Run, fail, implement (`librosa.beat.beat_track`), pass, commit**

Licence row for librosa. `feat: beats step`. **Stop.**

---

### Task 8: The graph, part 1: four tools at once, and the command

**Files:**
- Create: `analyser/graph.py`, `analyser/steps/save.py`
- Modify: `analyser/cli.py`
- Test: `tests/test_graph.py`

**Interfaces:**
- Consumes: Tasks 3-7.
- Produces:
  - `class State(TypedDict, total=False)`: `run_dir: str`, `video: dict`, `ffmpeg: dict`, `words: list`, `sounds: list`, `beats: dict`, `merged: dict`, `steps: Annotated[list, operator.add]`. Part 2 adds its keys.
  - `@dataclass class Steps` holding one callable per node (`prepare`, `ffmpeg`, `speech`, `sounds`, `beats`, and from Task 9 `merge`), defaulting to the real ones, so tests can pass fast fakes.
  - `build_graph(steps: Steps) -> CompiledStateGraph`. Every node is wrapped by `saved_step(name)`, which times it, writes `<name>.json`, adds a `StepLog`, and turns any exception into `StepFailed(name, reason)`.
  - CLI: `va analyse <video>` prints one line per finished step with the time since start, and the run folder at the end.

- [ ] **Step 1: Write the failing tests**

`test_four_tools_run_at_the_same_time`: four fakes that each sleep 0.3 s → the graph is done in under 0.6 s. `test_every_step_is_saved`: `prepare.json`, `ffmpeg.json`, `speech.json`, `sounds.json`, `beats.json` exist. `test_graph_runs_without_audio`: real steps on `no_audio` (slow marker) → words `[]`, sounds `[]`. `test_failed_tool_names_the_step`: a fake ffmpeg that raises → `StepFailed.step == "ffmpeg"`.

- [ ] **Step 2: Run, fail, implement, pass**

`uv add langgraph`. Edges: `START → prepare`, `prepare →` each of the four tools, and `add_edge(["ffmpeg","speech","sounds","beats"], END)` for now (it becomes `merge` in Task 9).

- [ ] **Step 3: Commit**

`feat: graph with parallel measurements and va analyse`. **Stop: run `va analyse` on the owner's clip and read the log together, to see the four tools overlapping in time.**

---

### Task 9: `merge`: one timeline, shots as the spine

**Files:**
- Create: `analyser/steps/merge.py`
- Modify: `analyser/graph.py` (four tools → `merge` → `END`)
- Test: `tests/steps/test_merge.py`

**Interfaces:**
- Produces: `merge(info: VideoInfo, ff: FfmpegResult, words: list[Word], sounds: list[SoundTag], beats: BeatsResult) -> Merged`.
- Rules: shot borders are the cuts strictly inside `(0, info.frames)`, de-duplicated and sorted, so shots are `[0,c1), [c1,c2) … [cn, frames)`, numbered from 1. A word is dropped when its middle frame lies inside a silence range. A word belongs to every shot it overlaps; `crosses_cut = len(shots) > 1`. A sound belongs to every shot it overlaps; a beat to the shot containing it.

- [ ] **Step 1: Write the failing tests**

```python
def test_three_shots_from_two_cuts(): ...            # [0,50) [50,100) [100,150)
def test_no_cuts_is_one_shot(): ...                  # one shot [0, frames)
def test_shots_ignore_edge_cuts_and_keep_one_frame_shots():
    m = merge(info150, FfmpegResult(cuts=[0, 60, 61, 150], ...), [], [], NO_BEATS)
    assert [(s.start_frame, s.end_frame) for s in m.shots] == [(0, 60), (60, 61), (61, 150)]
def test_word_in_silence_is_dropped(): ...           # 'thanks' at 130-140 with silence 125-150 → in dropped_words
def test_word_across_cut_is_in_both_and_flagged(): ...  # word 45-55 → shots [1, 2], crosses_cut True
def test_beat_belongs_to_one_shot(): ...             # beat at frame 50 → shot 2 only
```

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: merge`. **Stop: open `merged.json` for the owner's clip.**

---

### Task 10: Hand labels: the truth every part is scored against

**Files:**
- Create: `analyser/lab/__init__.py`, `analyser/lab/labels.py`, `analyser/lab/label_video.py`, `labels/tolerances.json`, `labels/README.md`
- Modify: `analyser/cli.py` (`va label-video <run_dir>`)
- Test: `tests/lab/test_labels.py`

**Interfaces:**
- Produces (`analyser/lab/labels.py`):
  - `LabelWord(text: str, start_frame: int)`
  - `LabelRange(kind: Literal["music","effect","silence"], start_frame: int, end_frame: int, note: str = "")`
  - `Labels(clip: str, frames: int, fps_num: int, fps_den: int, cuts: list[int], words: list[LabelWord], ranges: list[LabelRange])`, validated: cuts sorted, unique, strictly inside `(0, frames)`; every frame inside `[0, frames]`. Part 2 adds `shots`, Part 3 adds `questions` and `edit_tasks`.
  - `Tolerances(cut_frames: int = 2, word_frames: int = 5, range_frames: int = 10)`
  - `load_labels(path: Path) -> Labels`, `load_tolerances(path: Path) -> Tolerances`
- Produces (`label_video.py`): `make_label_video(run_dir: Path) -> Path` writes `run_dir/label-video.mp4`: the run's `video.mp4` with the frame number burned in top-left (`drawtext=text='%{frame_num}':start_number=0:x=10:y=10:fontsize=36:fontcolor=white:box=1:boxcolor=black`; add `fontfile=/System/Library/Fonts/Supplemental/Arial.ttf` if the default font is missing).
- Clip videos live in `clips/` (git-ignored, they are the owner's). Label files are committed as `labels/<clip>.json`.

- [ ] **Step 1: Write the failing tests**

`test_labels_reject_cut_outside_video` (cut at `frames` → `ValidationError`), `test_labels_round_trip` (dump and load give the same object), `test_label_video_has_same_frame_count` (on `cuts`: `ffprobe -count_frames` of `label-video.mp4` equals 150).

- [ ] **Step 2: Run, fail, implement, pass**

- [ ] **Step 3: Write `labels/README.md` and `labels/tolerances.json`**

The README in five lines: run `va analyse` on the clip, run `va label-video` on that run, step through `label-video.mp4` frame by frame (QuickTime: arrow keys), write down every cut (the first frame of the new shot), every spoken word with the frame it starts on, every music, effect and silence range. Never open the tool's JSON while labelling. `tolerances.json` holds the defaults above; the owner confirms or changes them now, before any score exists.

- [ ] **Step 4: Commit**

`feat(lab): hand labels and the frame-number video`.

- [ ] **Step 5: The owner labels 3-5 own clips**

A mix: one with fast cuts (a shot under 1 s), one single take, one with speech and music. **Stop: look at one label file next to its `label-video.mp4` together.**

---

### Task 11: Scoring and the results table

**Files:**
- Create: `analyser/lab/score.py`, `analyser/lab/table.py`
- Modify: `analyser/cli.py` (`va score <run_dir> --labels <file>`, `va table <score.json>...`)
- Test: `tests/lab/test_score.py`, `tests/lab/test_table.py`

**Interfaces:**
- Consumes: `Labels`, `Tolerances`, the run's `prepare.json`, `ffmpeg.json`, `speech.json`, `sounds.json`.
- Produces (pure functions over plain lists, so Part 3 can feed them Gemini's output too):
  - `match_points(found: list[int], truth: list[int], window: int) -> list[tuple[int, int]]`: one-to-one pairs `(truth, found)`, closest pairs first, only pairs within `window` frames.
  - `CutScore(truth: int, found: int, matched: int, within_tol: int, missed: list[int], extra: list[int], mean_error_frames: float, max_error_frames: int)`
  - `score_cuts(found: list[int], truth: list[int], tol: int, window: int) -> CutScore`. `window` is one second of frames (`round(fps)`), so a late cut still counts as found and its error is measured; `within_tol` counts errors `<= tol`.
  - `align_words(found: list[str], truth: list[str]) -> tuple[int, list[tuple[int, int]]]`: edit distance and the index pairs of equal words (normalised: lowercase, punctuation stripped). Written in the module; no extra dependency.
  - `WordScore(truth: int, wer: float, matched: int, mean_start_error_frames: float, within_tol: int)`; `score_words(found: list[Word], truth: list[LabelWord], tol: int) -> WordScore`
  - `RangeScore(kind: str, truth: int, found: int, matched: int, mean_start_error_frames: float)`; `score_ranges(found: list[tuple[str, int, int]], truth: list[LabelRange], tol: int) -> list[RangeScore]` (one per kind; a truth range is matched by an overlapping found range of the same kind)
  - `MeasureScore(clip: str, cuts: CutScore, cuts_one_fps: CutScore | None, words: WordScore, ranges: list[RangeScore])`
  - `score_run(run_dir: Path, labels: Labels, tol: Tolerances) -> MeasureScore` writes `run_dir/score.json`. It raises `ValueError("labels are for N frames, the run has M")` when `labels.frames != info.frames`.
  - `table(scores: list[MeasureScore]) -> str`: a markdown table, one row per clip plus a total row: cuts found / missed / mean error (frames) / within tolerance, WER, word start error, ranges found.

- [ ] **Step 1: Write the failing tests**

```python
def test_cut_late_by_one_frame_is_found_and_within_tol():
    s = score_cuts(found=[51], truth=[50], tol=2, window=25)
    assert (s.matched, s.within_tol, s.max_error_frames) == (1, 1, 1)
def test_cut_late_by_ten_is_found_but_not_within_tol(): ...   # matched 1, within_tol 0
def test_one_found_cut_cannot_match_two_truths():
    s = score_cuts(found=[50], truth=[37, 49], tol=2, window=25)
    assert s.matched == 1 and s.missed == [37]
def test_wer_one_wrong_word():
    assert score_words([w("the"), w("quick"), w("fax")], [lw("the"), lw("quick"), lw("fox")], 5).wer == pytest.approx(1/3)
def test_score_refuses_labels_for_other_frame_count(tmp_path): ...
def test_table_has_a_total_row(): ...
```

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat(lab): scoring and results table`. **Stop: score one labelled clip together and read every number in `score.json` against the label file.**

---

### Task 12: The 1 fps simulation

**Files:**
- Create: `analyser/lab/one_fps.py`
- Modify: `analyser/cli.py` (`va lab one-fps <run_dir>`), `analyser/lab/score.py` (fill `cuts_one_fps` when `lab/one-fps.json` exists)
- Test: `tests/lab/test_one_fps.py`

**Interfaces:**
- Consumes: `parse_scdet`, `to_frame`, `score_cuts`.
- Produces:
  - `sample_frames(info: VideoInfo) -> list[int]`: `to_frame(k, info)` for `k = 0, 1, 2, …` while below `info.frames` (one frame per second, as Gemini samples by default, Research §2.1).
  - `one_fps_cuts(run_dir: Path, info: VideoInfo) -> list[int]`: runs ffmpeg on `video.mp4` with only the sampled frames kept (`select` on those frame numbers) followed by the same `scdet=threshold=10`. A cut is reported at the first sampled frame after it, which is the best any 1 fps viewer can know.
  - `unseen_shots(cuts: list[int], frames: int, samples: list[int]) -> list[tuple[int, int]]`: shots `[start, end)` that contain no sampled frame at all.
  - `OneFps(samples: list[int], cuts: list[int], unseen_shots: list[tuple[int, int]])`, written to `run_dir/lab/one-fps.json` (the shots use the *labelled* cuts when `score_run` reads it, so "unseen" is about the real shots).
- This simulates the sampling limit only. It is not Gemini; Part 3 measures Gemini itself.

- [ ] **Step 1: Write the failing tests**

```python
def test_sample_frames_25fps(): assert sample_frames(info100_25fps) == [0, 25, 50, 75]
def test_fast_cuts_at_one_fps(clips, tmp_path):
    info = prepare(clips["fast_cuts"], tmp_path)
    assert one_fps_cuts(tmp_path, info) == [50]          # every frame gives [37, 49]
def test_green_shot_is_unseen():
    assert unseen_shots([37, 49], 100, [0, 25, 50, 75]) == [(37, 49)]
def test_cuts_on_whole_seconds_are_exact(clips, tmp_path): ...   # 'cuts' clip → [50, 100]
```

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat(lab): 1 fps simulation`. **Stop: run it on the owner's fast-cut clip and compare the two cut lists by eye.**

---

### Task 13: Comparison 1 and Report 1

**Files:**
- Create: `docs/reports/part-1-measure.md` (and its PDF, exported the same way as the papers in `docs/source/`)

- [ ] **Step 1: Write the expectation first, and commit it**

Start the report with its section 0 and the expectation in section 2, before any run: how many cuts each method finds, how far 1 fps is off, which shots it never sees, what WER Parakeet gets. Commit `docs(report): part 1 expectation`. The commit date is the proof it came first.

- [ ] **Step 2: Run the comparison (local, free)**

For every labelled clip: `uv run va analyse clips/<clip>` → `uv run va lab one-fps <run>` → `uv run va score <run> --labels labels/<clip>.json`. Then `uv run va table runs/*/score.json` and paste the table into the report.

- [ ] **Step 3: Write the report (5 pages at most)**

| Section | About | Holds |
|---------|-------|-------|
| 0. The project in three parts | ½ page | The three-part table from this plan, in plain words: what each part builds, compares and asks |
| 1. What was built and how | 1 page | The graph (one diagram: prepare → 4 tools → merge), what each tool measures, the frame clock, how labels were made |
| 2. What was compared | 2 pages | Expectation (as committed) · setup (clips, tolerances, the 1 fps simulation) · the results table · one picture of a missed short shot (frames from `label-video.mp4`) |
| 3. What I learned | 1 page | Expected vs happened, why, what surprised me, what I would change |
| 4. Next | a few lines | What Part 2 takes from this: the labels, the scoring, the merged timeline |

Commit `docs(report): part 1 measure`. **Stop: read the report together. Part 2 starts only after the owner approves it.**

---

# Part 2: Describe

Claude joins: frames go in, a shot form and a summary come out, and `timeline.json` is written. Ends with **Comparison 2: architecture A vs B, and first-middle-last vs one frame per second**, and Report 2.

---

### Task 14: The Claude forms, the settings and one way to call Claude

**Files:**
- Modify: `analyser/forms.py`
- Create: `analyser/claude.py`, `analyser/pricing.py`, `tests/fakes.py`
- Test: `tests/test_forms_claude.py`, `tests/test_claude.py`

**Interfaces:**
- Produces (`analyser/forms.py`):
  - `ShotDescription`: exactly the Design §4 form (`shot_id: int`, `location: str`, `subjects: str`, `action: str`, `framing: Literal["close-up","medium","wide"]`, `text_on_screen: list[str]`, `speaker: Literal["voiceover","on-screen person","nobody"]`)
  - `AllShotsForm(shots: list[ShotDescription])` (what architecture A fills)
  - `ShotResult(shot_id: int, start_frame: int, end_frame: int, description: ShotDescription | None, status: Literal["ok","failed"], attempts: int, failure: str | None)`
  - `Location(name: str, shot_ids: list[int])`, `Structure(beginning: list[int], middle: list[int], end: list[int])`, `SummaryForm(summary: str, structure: Structure, locations: list[Location])`
  - `CallLog(step: str, model: str, input_tokens: int, output_tokens: int, images: int, cost_usd: float, seconds: float, attempt: int)`
  - `RunSettings(arch: Literal["a","b"] = "b", frame_rule: Literal["first-middle-last","one-per-second"] = "first-middle-last", shot_model: str = "claude-opus-5-5", summary_model: str = "claude-opus-5-5")`
  - `Timeline`: `video` (file, length_s, frame_rate), `settings: RunSettings`, `summary: SummaryForm | None`, `summary_status: Literal["ok","failed"]`, `shots: list[ShotResult]`, `transcript: list[TranscriptWord]`, `audio` (music, effects, silences, black, loudness, beats, tempo_bpm), `run` (steps: list[StepLog], calls: list[CallLog], total_cost_usd, total_seconds)
- Produces (`analyser/pricing.py`): `cost_usd(model: str, input_tokens: int, output_tokens: int) -> float` with `PRICES = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0)}` per million tokens.
- Produces (`analyser/claude.py`):
  - `image_block(path: Path) -> dict` (base64 `image/jpeg`), `text_block(text: str) -> dict`
  - `ask(client, model: str, system: str, content: list[dict], form: type[BaseModel], step: str, attempt: int) -> tuple[BaseModel | None, CallLog, str | None]`. It calls `client.messages.parse(model=…, max_tokens=16000, output_config={"effort": "medium"}, system=…, messages=[{"role": "user", "content": content}], output_format=form)` and returns `(parsed_output, log, reason)`, where `reason` is set when `stop_reason == "refusal"` or an `anthropic.APIError` was raised. `log.images` counts the image blocks.
- Produces (`tests/fakes.py`): `FakeClaude(answers: list)` whose `.messages.parse(**kw)` pops the next answer (a form instance, the string `"refusal"`, or an exception), records `kw`, and reports fixed token counts.

- [ ] **Step 1: Write the failing tests**

`test_shot_description_rejects_unknown_framing` (`"extreme close-up"` → `ValidationError`), `test_every_timeline_item_has_an_id` (a minimal `Timeline` with one shot, word, sound, silence: every item under shots, transcript, audio.effects, audio.music, audio.silences has id, start_frame, end_frame), `test_cost_opus` (`cost_usd("claude-opus-5-5", 1_000_000, 0) == 4.0`), `test_ask_refusal_gives_reason`, `test_ask_api_error_gives_reason`, `test_ask_counts_images`.

- [ ] **Step 2: Run, fail, implement, pass, commit**

`uv add anthropic python-dotenv`; licence row for the SDK. `feat: Claude forms, settings and ask`. **Stop: walk the owner through `forms.py` against Design §4.**

---

### Task 15: `frames`: choose, extract, resize, remove near-duplicates (two rules)

**Files:**
- Create: `analyser/steps/frames.py`
- Modify: `analyser/graph.py` (`merge → frames`; `State` gains `settings: dict`, `shots: list`)
- Test: `tests/steps/test_frames.py`

**Interfaces:**
- Produces: `choose_frames(start: int, end: int, info: VideoInfo, rule: str = "first-middle-last") -> list[int]`; `keep_distinct(embeddings: np.ndarray, threshold: float = 0.95) -> list[int]` (indices kept; the first is always kept; a frame is dropped when its cosine similarity to the last kept frame is ≥ threshold); `pick_frames(run_dir: Path, info: VideoInfo, merged: Merged, rule: str) -> list[Shot]` (shots with `frames` filled; JPEGs at `frames/shot-<id>-<frame>.jpg`, resized to fit 1280×720 or 720×1280).
- Rule `first-middle-last`: shot of 10 s or less → first, middle `(start+end-1)//2`, last `end-1`, without repeats. Over 10 s → `start + k*round(3*fps)` while `< end`, then `end-1` if not already there, capped at 20 in total.
- Rule `one-per-second`: the frames of `sample_frames(info)` (Task 12) that fall in `[start, end)`. A shot can get none; that is what the comparison measures.
- `keep_distinct` runs for both rules, so only the sampling differs.

- [ ] **Step 1: Write the failing tests**

```python
def test_short_shot(): assert choose_frames(50, 100, info25) == [50, 74, 99]
def test_one_frame_shot(): assert choose_frames(60, 61, info25) == [60]
def test_twelve_second_shot(): assert choose_frames(0, 300, info25) == [0, 75, 150, 225, 299]
def test_sixty_second_shot_caps_at_20(): assert len(choose_frames(0, 1500, info25)) == 20
def test_one_per_second(): assert choose_frames(0, 100, info25, "one-per-second") == [0, 25, 50, 75]
def test_one_per_second_misses_short_shot(): assert choose_frames(37, 49, info25, "one-per-second") == []
def test_keep_distinct(): # vectors a, a, b → [0, 2]
@pytest.mark.slow
def test_pick_frames_on_cuts_clip(): # 3 shots; solid colours mean each shot keeps 1 frame; files exist; width <= 1280
```

- [ ] **Step 2: Check the licence, install, implement, pass**

SigLIP 2 (`google/siglip2-base-patch16-224`) in `docs/licences.md`; `uv add transformers torch pillow`. Extract each frame with ffmpeg `select=eq(n\,F)` on `video.mp4`.

- [ ] **Step 3: Commit**

`feat: frames with two rules and SigLIP 2 de-duplication`. **Stop: look at the kept frames of both rules for one clip together, and at how many SigLIP removed.**

---

### Task 16: `describe_shot` (architecture B): one Claude call per shot, checked in code

**Files:**
- Create: `analyser/steps/describe_shot.py`, `analyser/prompts/shot.md`
- Modify: `analyser/graph.py` (conditional edge + `Send`; `State` gains `described: Annotated[list, operator.add]`, `calls: Annotated[list, operator.add]`)
- Test: `tests/steps/test_describe_shot.py`

**Interfaces:**
- Consumes: `ask`, `image_block`, `text_block`, `FakeClaude`.
- Produces:
  - `check_shot(desc: ShotDescription, expected_id: int) -> str | None`: a reason when `shot_id != expected_id`, or `location`, `subjects` or `action` is blank.
  - `describe_shot(client, model: str, shot: Shot, merged: Merged, info: VideoInfo, run_dir: Path) -> tuple[ShotResult, list[CallLog]]`. Content is the shot's image blocks, then one text block. Attempt 1; if rejected, attempt 2 with the line "Your last answer was rejected: <reason>." added; a second rejection gives `status="failed"`. A shot with no frames makes no call and is `failed` with "no frame was sampled for this shot". Writes `shots/shot-<id>.json`.
  - Graph: `build_graph(steps: Steps, claude=None)` gains the client (a `FakeClaude` in tests); `fan_out(state) -> list[Send]`, one `Send("describe_shot", {...})` per shot; `describe_shot` returns `{"described": [result], "calls": logs}`.
- The prompt (`prompts/shot.md`) tells Claude it sees frames of one shot, gives the shot id, the shot's words and sounds as text, asks for the form, and says that times are not needed.

- [ ] **Step 1: Write the failing tests**

`test_good_answer_is_ok` (`status == "ok"`, `attempts == 1`, one CallLog with cost > 0), `test_empty_action_retries_then_ok` (`attempts == 2`, second request contains "rejected"), `test_wrong_shot_id_twice_is_failed` (`failure` names the id), `test_api_error_counts_as_rejected_answer`, `test_refusal_counts_as_rejected_answer`, `test_request_has_images_before_text_and_no_times`, `test_shot_without_frames_is_failed_without_a_call` (the fake got 0 calls), `test_shots_described_in_parallel` (graph with 3 shots and a fake that sleeps 0.3 s → `described` has 3 results in under 0.6 s).

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: describe_shot with checks and one retry`. **Stop: read the prompt and one recorded fake request with the owner.**

---

### Task 17: `describe_all` (architecture A): one Claude call for every shot

**Files:**
- Create: `analyser/steps/describe_all.py`, `analyser/prompts/all_shots.md`
- Modify: `analyser/graph.py` (after `frames`, route by `settings.arch`)
- Test: `tests/steps/test_describe_all.py`

**Interfaces:**
- Consumes: `ask`, `check_shot`, `AllShotsForm`.
- Produces:
  - `check_all(form: AllShotsForm, expected_ids: list[int]) -> dict[int, str | None]`: per expected shot id, `None` when it is described exactly once and passes `check_shot`, otherwise the reason (`"missing"`, `"given twice"`, or the `check_shot` reason). Ids that were not asked for are ignored.
  - `describe_all(client, model: str, shots: list[Shot], merged: Merged, info: VideoInfo, run_dir: Path) -> tuple[list[ShotResult], list[CallLog]]`. Content per shot: a text block `"Shot <id> (frames <n>):"` followed by that shot's image blocks; then one text block with every shot's words and sounds. If any shot is rejected, the whole call is asked once more with "Your last answer was rejected for: shot 2 (missing), shot 5 (empty action)." A shot keeps its latest passing description; a shot that never passed is `failed`. Shots with no frames are left out of the call and `failed` as in Task 16. Writes `shots/all.json` and the same `shots/shot-<id>.json` files as B, so the rest of the pipeline cannot tell A from B.
  - Graph: `route_describe(state)` returns `"describe_all"` when `settings.arch == "a"`, else `fan_out(state)`; `add_conditional_edges("frames", route_describe, ["describe_shot", "describe_all"])`.
- Request size: a 60 s video gives at most 60 images in one call. The API takes 600 images per request; above 20 images each must stay under 3,000 px a side, which 1280×720 does.

- [ ] **Step 1: Write the failing tests**

`test_a_one_call_for_all_shots` (3 shots → 1 call, 3 results `ok`), `test_a_missing_shot_retries_whole_call` (attempt 2 text names "shot 2 (missing)"), `test_a_keeps_passing_shots_after_second_failure` (shot 2 fails twice → shots 1 and 3 `ok`, shot 2 `failed`), `test_a_request_labels_each_shot_before_its_frames`, `test_graph_routes_by_arch` (arch `"a"` → `describe_all` ran, `describe_shot` did not).

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: describe_all, architecture A`. **Stop: put one recorded A request next to one B request and read them together.**

---

### Task 18: `summary`

**Files:**
- Create: `analyser/steps/summary.py`, `analyser/prompts/summary.md`
- Modify: `analyser/graph.py` (`describe_shot` and `describe_all` → `summary`)
- Test: `tests/steps/test_summary.py`

**Interfaces:**
- Consumes: `ask`, `Merged`, the `described` list.
- Produces: `check_summary(form: SummaryForm, shot_ids: set[int]) -> str | None` (a reason for an empty summary, or a shot id in `structure` or `locations` that does not exist); `summarise(client, model: str, merged: Merged, described: list[ShotResult], info: VideoInfo, run_dir: Path) -> tuple[SummaryForm | None, Literal["ok","failed"], list[CallLog]]`. Same retry rule as shots (`docs/analysis.md` §3.5). Text only, no pictures: the transcript, the sounds and every shot form, each labelled with its shot id. Writes `summary.json`.

- [ ] **Step 1: Write the failing tests**

`test_summary_ok`, `test_unknown_shot_in_structure_retries`, `test_failed_summary_still_returns`, `test_failed_shots_are_marked_in_the_input` (the text sent says "shot 2: description failed").

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: summary`. **Stop.**

---

### Task 19: `end`: timeline.json, the settings on the command, and the first real run

**Files:**
- Create: `analyser/steps/end.py`
- Modify: `analyser/graph.py` (`summary → end → END`), `analyser/cli.py`
- Test: `tests/steps/test_end.py`, `tests/test_cli.py`

**Interfaces:**
- Produces: `build_timeline(state: State) -> Timeline` and writes `timeline.json` and `run.json` (`status: "done" | "failed"`, `failed_step`, `reason`, `settings`, `started`, `video` name, `shots`, `total_cost_usd`, `total_seconds`).
- CLI: `va analyse <video> [--arch a|b] [--frames first-middle-last|one-per-second] [--shot-model M] [--summary-model M]`. It prints the path to `timeline.json`, the cost and the time, and exits 1 with "<step> failed: <reason>" on `StepFailed`.

- [ ] **Step 1: Write the failing tests**

`test_timeline_has_all_parts` (with fakes on `cuts`: 3 shots, every shot start/end from merge, `audio.silences` not empty, totals equal the sum of the call logs), `test_every_cut_is_a_shot`, `test_no_cut_video_is_one_call` (on `one_take`, the fake got exactly 2 calls: 1 shot + 1 summary), `test_settings_are_in_run_json` (`--arch a` → `run.json` settings arch `"a"`), `test_cli_reports_failed_step` (`too_long` → exit 1, message starts with "prepare failed").

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: timeline.json and the complete command`.

- [ ] **Step 3: First real run (the owner's press)**

The owner puts `ANTHROPIC_API_KEY` in `.env` and runs `uv run va analyse clips/<clip>` with the defaults. Together: read `timeline.json` against the clip, check the time is under 3 min and the cost under $0.70 (NFR-4). **Stop. This is the "done" line of the Requirements (§9) for the command line.**

---

### Task 20: Scoring the descriptions

**Files:**
- Modify: `analyser/lab/labels.py` (add `shots`), `analyser/lab/score.py`, `analyser/lab/table.py`, `labels/README.md`
- Test: `tests/lab/test_score_describe.py`

**Interfaces:**
- Produces:
  - `LabelShot(start_frame: int, end_frame: int, framing: Literal["close-up","medium","wide"], speaker: Literal["voiceover","on-screen person","nobody"], text_on_screen: list[str], must_mention: list[str])`; `Labels.shots: list[LabelShot] = []`. `must_mention` holds 2-4 plain words a right description has to contain ("kitchen", "woman", "pours").
  - `match_shot(start: int, end: int, label_shots: list[LabelShot]) -> LabelShot`: the label shot with the most overlapping frames.
  - `DescribeScore(shots: int, ok: int, failed: int, framing_right: int, speaker_right: int, text_found: int, text_total: int, mentions_found: int, mentions_total: int, images: int, input_tokens: int, output_tokens: int, cost_usd: float, seconds: float)`
  - `score_descriptions(shots: list[ShotResult], labels: Labels, calls: list[CallLog], seconds: float) -> DescribeScore`. A text or a mention counts as found when it appears, lowercased and without punctuation, in the shot's `text_on_screen` (for texts) or in `location + subjects + action` (for mentions). A failed shot scores zero on all four.
  - `score_run` adds `describe: DescribeScore | None` when `timeline.json` exists; `table` gains the columns and a `settings` column (arch, frames, models).

- [ ] **Step 1: Write the failing tests**

`test_framing_right_counts_exact_match`, `test_mention_found_ignores_case_and_punctuation` ("Kitchen," in location → "kitchen" found), `test_failed_shot_scores_zero`, `test_match_shot_by_most_overlap`, `test_table_shows_settings`.

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat(lab): scoring the descriptions`.

- [ ] **Step 3: The owner adds the shot labels**

For every labelled clip, one `LabelShot` per real shot, written from `label-video.mp4`, never from a `timeline.json`. **Stop: check one clip's shot labels together.**

---

### Task 21: Comparison 2 and Report 2

**Files:**
- Create: `docs/reports/part-2-describe.md` (and its PDF)

- [ ] **Step 1: Write the expectation first, and commit it**

Which of the three settings below wins on framing, speaker, text and mentions; what each costs; how many shots one-per-second leaves without a frame; whether A's later shots get thinner descriptions (Research §4.4). Commit `docs(report): part 2 expectation`.

- [ ] **Step 2: Run the comparison (the owner's press; about $1-2 per clip)**

Three settings per labelled clip, all with Opus for shots and summary, effort medium. One thing changes at a time:

| Run | `--arch` | `--frames` | It isolates |
|-----|----------|------------|-------------|
| B | `b` | `first-middle-last` | the baseline (the design) |
| A | `a` | `first-middle-last` | the architecture |
| B-1fps | `b` | `one-per-second` | the frame choice |

Then `va score` each run and `va table runs/*/score.json`.

- [ ] **Step 3: Write the report (5 pages at most)**

| Section | About | Holds |
|---------|-------|-------|
| 1. What was built and how | 1 page | The full graph (one diagram), what goes to Claude per shot vs in one call, the checks and the retry |
| 2. What was compared | 2 pages | Expectation (as committed) · the three settings · the results table (quality, failures, images, tokens, cost, time) · one shot described by all three side by side |
| 3. What I learned | 1 page | Expected vs happened, why; what the split costs and buys; whether choosing frames beats sampling them |
| 4. Next | a few lines | What Part 3 takes from this: the winning setting goes up against Gemini |

Commit `docs(report): part 2 describe`. **Stop: read the report together. Part 3 starts only after the owner approves it.**

**Not in this part (optional, only if the owner asks):** architecture C, an agent that gets tools ("show me frame N", "the words in shot 3") and decides itself what to look at. Research §4.4 skipped it as costing more and winning nothing for 60 s; it would make Comparison 2 three-way, like the AI Director architecture lab.

---

# Part 3: Compare with Gemini

The screens, then the same clips through Gemini, scored on the four criteria of Research v2. Ends with **Comparison 3: our analyser vs Gemini**, and Report 3, which answers the research question.

---

### Task 22: The server: runs, live steps, types for React

**Files:**
- Create: `analyser/server.py`, `analyser/events.py`, `analyser/types_export.py`
- Modify: `analyser/graph.py` (emit `started` / `retrying` with `get_stream_writer()`), `analyser/cli.py` (`va serve`, `va types`)
- Test: `tests/test_server.py`, `tests/test_types_export.py`

**Interfaces:**
- Produces:
  - `StepEvent(BaseModel)`: `run_id: str`, `step: str` (`"describe_shot:3"` for shot calls), `status: Literal["started","done","retrying","failed"]`, `at_s: float`, `note: str`, `tokens: int`, `cost_usd: float`.
  - Routes: `POST /runs` (multipart: `video`, `shot_model`, `summary_model`, `arch`, `frame_rule` → `{"run_id"}`; runs the graph in a background thread), `GET /runs/{id}/events` (server-sent events, one `StepEvent` per line, ends after `end` or `failed`), `GET /runs` (every `run.json`, newest first), `GET /runs/{id}` (`run.json` + `timeline.json` + `score.json` when it exists), and `GET /runs/{id}/files/{path}` for `video.mp4` and the frames.
  - `va types` writes `web/src/contract.ts` from the JSON Schemas of `Timeline`, `StepEvent`, the `run.json` model and `MeasureScore`, through `json-schema-to-typescript`.

- [ ] **Step 1: Write the failing tests**

With FastAPI's `TestClient` and fake steps: `test_post_run_then_events_end_with_done`, `test_events_show_retrying_for_a_rejected_shot`, `test_list_runs_newest_first`, `test_files_route_refuses_paths_outside_the_run` (`../../.env` → 404), `test_contract_ts_is_up_to_date` (regenerating gives the committed file).

- [ ] **Step 2: Run, fail, implement, pass, commit**

`uv add fastapi uvicorn python-multipart`. `feat: server and generated types`. **Stop: follow a run's events with `curl -N` together.**

---

### Task 23: Screens 1 and 2: New analysis and Steps as they run

**Files:**
- Create: `web/` (Vite React TS), `web/src/api.ts`, `web/src/theme.css`, `web/src/screens/Analyse.tsx`, `web/src/components/ChannelStrip.tsx`, `web/src/lib/time.ts`
- Test: `web/src/lib/time.test.ts`, `web/src/components/ChannelStrip.test.tsx`

**Interfaces:**
- Consumes: `web/src/contract.ts`, the routes of Task 22.
- Produces: `formatTime(frame: number, fpsNum: number, fpsDen: number): string` (`"00:06.00"`); `<ChannelStrip step label status value seconds />`.
- Look and copy: `docs/screens/1-new-analysis.png` and `docs/screens/2-steps-running.png`, the Design's Console & Tape. Take colours, fonts (Bodoni Moda, Jost, Michroma, Martian Mono) and spacing from `docs/screens/source/` (`direction.md` is the contract; the `.html` files are the drawn screens). Dark navy panels, hairline rules, green only for live or pressable, amber for retry or failure. Banks left to right: Measure (4) · Code (merge, frames) · Claude (one strip per shot, added when frames finishes; one strip for architecture A) · Summary. A meter fills only when its step's state changes; nothing moves on its own. The New analysis screen keeps the mockup (the two model choices); architecture and frame rule stay on their defaults there and are set from the command line.

- [ ] **Step 1: Write the failing tests**

`formatTime(180, 30, 1) === "00:06.00"`; a strip with `status="retrying"` renders "retry 1/1" in the amber class; a `done` strip shows its value and seconds.

- [ ] **Step 2: Run (`npm test`), fail, implement, pass, commit**

`feat(web): new analysis and live steps`. **Stop: start a run from the screen with the owner.**

---

### Task 24: Screen 3: Result

**Files:**
- Create: `web/src/screens/Result.tsx`, `web/src/components/TrackSheet.tsx`, `web/src/lib/trackSheet.ts`
- Test: `web/src/lib/trackSheet.test.ts`

**Interfaces:**
- Produces: `toX(frame: number, frames: number, width: number): number`; `sentences(transcript: TranscriptWord[]): {text, startFrame, shots, crossesCut}[]` (grouped by `sentence`).
- Look: `docs/screens/3-result.png`. Video with frame counter; summary, structure, locations; the track sheet (shots, speech, music, effects, silence, beats, loudness) on one scale with a playhead; clicking a shot seeks the video; the shot list opens to frames and form fields; the transcript by sentence, flagged in amber when spoken across a cut; a `timeline.json` download. A failed shot or a failed summary is shown as failed, never left blank.

- [ ] **Step 1: Failing tests → implement → pass → commit**

`toX(75, 150, 600) === 300`; a sentence whose words span shots 2 and 3 → `shots [2,3]`, `crossesCut true`. `feat(web): result screen`. **Stop.**

---

### Task 25: Screen 4: Past runs and compare

**Files:**
- Create: `web/src/screens/Runs.tsx`, `web/src/screens/Compare.tsx`
- Test: `web/src/screens/Runs.test.tsx`

**Interfaces:**
- Look: `docs/screens/4-past-runs.png`. The table from `GET /runs`, total spent on Claude, a status like "1 shot failed" in amber, and "Compare 2 runs", enabled only for two ticked runs of the same video. Compare (not designed yet, see `docs/analysis.md`) shows the two shot lists side by side, with settings (architecture, frame rule, models), cost and time on top, and the scores when both runs have a `score.json`.

- [ ] **Step 1: Failing test → implement → pass → commit**

Ticking runs of two different videos keeps the button disabled; two of the same video enable it. `feat(web): runs and compare`. **Stop: compare the A and B runs of Part 2 on screen, and one Opus/Opus run with a Sonnet/Opus run of the same clip.**

---

### Task 26: The Gemini runner

**Files:**
- Create: `analyser/lab/gemini.py`, `analyser/prompts/gemini.md`, `tests/lab/fake_gemini.py`
- Modify: `analyser/cli.py` (`va gemini <run_dir>`), `analyser/pricing.py` (Gemini prices), `.env.example` (`GEMINI_API_KEY=`), `docs/licences.md`
- Test: `tests/lab/test_gemini.py`

**Interfaces:**
- Produces:
  - `GeminiShot(start_s: float, end_s: float, location: str, subjects: str, action: str, framing: Literal["close-up","medium","wide"], text_on_screen: list[str], speaker: Literal["voiceover","on-screen person","nobody"])`, `GeminiSpeech(text: str, start_s: float, end_s: float)`, `GeminiSound(kind: Literal["music","effect"], label: str, start_s: float, end_s: float)`, `GeminiRange(start_s: float, end_s: float)`
  - `GeminiAnswer(summary: str, shots: list[GeminiShot], transcript: list[GeminiSpeech], sounds: list[GeminiSound], silences: list[GeminiRange])`: the same five outputs our analyser gives (Research §1), with Gemini's own times in seconds.
  - `GEMINI_MODEL: str`, chosen with the owner at the start of this task (the current Gemini Pro model) and written into every result.
  - `run_gemini(client, run_dir: Path) -> tuple[GeminiAnswer | None, CallLog, str | None]`: uploads the run's `video.mp4` (the same constant-rate copy the labels were made on), waits until the file is ready, asks with `prompts/gemini.md` and `GeminiAnswer` as the response schema, deletes the uploaded file, and writes `run_dir/gemini/answer.json` and `run_dir/gemini/call.json`. Default settings (1 fps, default media resolution), because the comparison is with Gemini as people use it.
- `prompts/gemini.md` asks for the same things as our shot and summary prompts, nothing more.

- [ ] **Step 1: Check the data terms and get the owner's go**

Add the Gemini API to `docs/licences.md`: SDK licence, and the data terms of the paid tier (whether uploaded clips may be used for training, how long they are kept). Only the labelled test clips are ever sent. **Stop if the terms are unclear.** Then `uv add google-genai`, and the owner puts `GEMINI_API_KEY` in `.env`.

- [ ] **Step 2: Look at the raw calls with the owner**

Confirm the upload, generate-with-schema and delete calls against the google-genai docs on the `cuts` test clip (the owner's press, a few cents), and print the raw response. The fake in `tests/lab/fake_gemini.py` is shaped from what was seen.

- [ ] **Step 3: Write the failing tests**

`test_answer_is_saved_and_file_deleted` (the fake records one upload and one delete), `test_api_error_gives_reason`, `test_cost_from_usage`.

- [ ] **Step 4: Run, fail, implement, pass, commit**

`feat(lab): Gemini runner`. **Stop: read Gemini's answer for one clip next to our `timeline.json`.**

---

### Task 27: One shape for both systems, and the four criteria

**Files:**
- Create: `analyser/lab/scoreable.py`, `analyser/lab/four.py`, `analyser/lab/ask_sheet.py`
- Modify: `analyser/lab/labels.py` (add `questions`, `edit_tasks`), `analyser/lab/table.py`, `analyser/cli.py` (`va score-four`, `va ask-sheet`)
- Test: `tests/lab/test_scoreable.py`, `tests/lab/test_four.py`

**Interfaces:**
- Produces:
  - `Scoreable(system: Literal["ours","gemini"], cuts: list[int], words: list[Word], ranges: list[tuple[str, int, int]], texts: list[tuple[int, str]], shots: list[ShotResult], summary: str | None, invalid_items: int, total_items: int, cost_usd: float, seconds: float)`
  - `from_timeline(t: Timeline, info: VideoInfo) -> Scoreable`; `from_gemini(a: GeminiAnswer, info: VideoInfo, log: CallLog) -> Scoreable`. Gemini's seconds become frames with `to_frame`; its cuts are the start frames of shots 2..N. Each speech item is split into words; the first word gets the item's start frame, the rest `start_frame = -1` (they count for WER, not for timing). An item with `end <= start` or outside the video is left out and counted in `invalid_items`; nothing is silently repaired.
  - `LabelQuestion(question: str, answer: str)`, `LabelEditTask(task: str, answer_frame: int)`; `Labels.questions: list[LabelQuestion] = []`, `Labels.edit_tasks: list[LabelEditTask] = []`.
  - `make_ask_sheet(s: Scoreable, labels: Labels, out_dir: Path) -> tuple[Path, Path]`: writes `answers/<clip>-<system>.md` (the questions and edit tasks, then the system's output as plain text: summary, shot list with frames, transcript) and `answers/<clip>-<system>.json`, a template the owner fills from the sheet alone: `{"questions": [true|false, …], "edit_tasks": [frame|null, …]}`.
  - `FourScores(completeness: dict, temporal: dict, editing: dict, understanding: dict, cost_usd: float, seconds: float)` and `score_four(s: Scoreable, labels: Labels, tol: Tolerances, answers: dict) -> FourScores`, reusing Part 1's `score_cuts`, `score_words`, `score_ranges` and Part 2's `score_descriptions`:
    - **completeness**: share of labelled cuts, words (1 − WER), on-screen texts and ranges found
    - **temporal accuracy**: mean and max error in frames, and share within tolerance, for cuts, word starts and range starts
    - **editing usefulness**: share of valid items (`1 - invalid_items/total_items`); shots tile the video with no gap or overlap (yes/no); share of edit tasks answered within `tol.cut_frames`
    - **overall understanding**: share of questions answered right; framing, speaker and mentions from `score_descriptions`
  - `table_four(rows: list[FourScores]) -> str`: one row per clip and system, plus a total row per system.

- [ ] **Step 1: Write the failing tests**

`test_gemini_seconds_become_frames` (12.0 s at 25 fps → frame 300), `test_gemini_bad_range_is_invalid_not_fixed`, `test_untimed_words_count_for_wer_only`, `test_timeline_and_gemini_give_the_same_shape`, `test_edit_task_within_tolerance_is_right`, `test_ask_sheet_has_no_labels_answers` (the sheet never shows `LabelQuestion.answer`).

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat(lab): one scoring shape and the four criteria`. **Stop: score one clip for both systems with made-up answers and read the table together.**

---

### Task 28: The test set, the pass marks and the expectation

**Files:**
- Create: `labels/pass-marks.json`, `docs/reports/part-3-gemini.md` (sections 0-2 only)
- Modify: `labels/*.json`, `labels/README.md`

- [ ] **Step 1: Decide the test set and the pass marks, before any Gemini run**

With the owner: how many clips (Research says 20-30; the owner sets what is doable), which kinds, the tolerances (`labels/tolerances.json`, kept or changed now) and one pass mark per criterion in `labels/pass-marks.json`. These open decisions come from `docs/analysis.md` §4.

- [ ] **Step 2: The owner labels the new clips and writes the questions**

Every clip gets cuts, words, ranges, shots (Tasks 10 and 20), plus 3-5 questions (who, what, where, what is said, the story) and 2-3 edit tasks ("the first frame of the shot where…", "the frame where the silence before … ends"). Questions are written from the video before either system's output is opened.

- [ ] **Step 3: Write the expectation and commit it**

Per criterion: better, equal or worse than Gemini, and by roughly how much. Research v2 §1 expects ours to win on temporal accuracy and short events, and Gemini to stay strong on overall understanding. Commit `docs(report): part 3 expectation and pass marks`. **Stop.**

---

### Task 29: Comparison 3 and Report 3

**Files:**
- Modify: `docs/reports/part-3-gemini.md` (and its PDF)

- [ ] **Step 1: Run the comparison (the owner's press)**

For every clip: our analyser with the setting that won Part 2 (`va analyse`), `va gemini <run>` on the same run, `va ask-sheet` for both systems. The owner fills both answer files from the sheets only, with the video closed. Then `va score-four` and the table.

- [ ] **Step 2: Write the report (5 pages at most)**

| Section | About | Holds |
|---------|-------|-------|
| 1. What was built and how | 1 page | The screens (one picture), the Gemini runner, how both outputs become one shape, how answers were collected |
| 2. What was compared | 2 pages | Expectation and pass marks (as committed) · the clips · the four-criteria table plus cost and time · one clip where they differ most |
| 3. What I learned | 1 page | "To what extent", answered per criterion: better, equal or worse, by how much, with the numbers; which dropped tool was missed (`docs/analysis.md` §4 fallbacks) |
| 4. Next | a few lines | What Delivery 2 (editing with Claude) can rely on in the timeline, and what it cannot |

Commit `docs(report): part 3 compare with Gemini`. **Stop: read the report together. This closes Delivery 1.**
