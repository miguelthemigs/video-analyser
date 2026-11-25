# Video Analyser (Delivery 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, together with the owner: one task, show it running, stop for the go-ahead. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One command (and later one screen) turns a video of up to 60 s into `runs/<id>/timeline.json`: summary, structure, locations, shots, transcript, audio and a per-step run log.

**Architecture:** A Python package `analyser` holds a LangGraph pipeline: `prepare` → four measurements in parallel (ffmpeg, Parakeet, PANNs, librosa) → `merge` → `frames` (+ SigLIP 2) → one `describe_shot` per shot in parallel (Claude) → `summary` (Claude) → `end`. Every node writes its own file in the run folder. A FastAPI server streams the graph's steps to a React + Vite screen that only shows.

**Tech Stack:** Python 3.12 (uv), LangGraph, Pydantic 2, anthropic SDK, ffmpeg/ffprobe, parakeet-mlx, panns_inference, librosa, transformers (SigLIP 2), FastAPI + uvicorn, pytest; React 19 + Vite + TypeScript, Vitest, json-schema-to-typescript.

**Spec:** `docs/source/3 - Video Analyser Design.md` (authority), `docs/source/2 - Video Analyser Requirements.md` (FR/NFR numbers), `docs/source/1 - Video Analyser Research.md` (version 2: the four comparison criteria), `docs/analysis.md` (disagreements and the choices taken here), mockups in `docs/screens/` and their sources in `docs/screens/source/`.

## Global Constraints

- Videos are 60 seconds at most; longer is refused in `prepare`.
- The frame number is the only clock. Every stored time is a frame number; seconds are derived as `frame * fps_den / fps_num`. Claude never writes a time (FR-1, FR-11).
- ffmpeg thresholds lowered for short events: `blackdetect` d=0.1, `silencedetect` d=0.3 noise=-50dB, loudness every 100 ms (FR-2).
- Frames per shot: first, middle, last; a shot over 10 s gets one frame every 3 s instead, at most 20. Resized to fit 1280×720 (or 720×1280 portrait) before sending (FR-8).
- One Claude call per shot, all in parallel; a video with no cuts is one shot and one call (FR-7, FR-9).
- Checks are yes/no rules in code. A rejected answer is asked once more; if it fails again it is marked `failed` and the run continues (Design §5).
- A tool that fails stops the run, and the run shows which step failed and why (Design §5).
- Every step writes its file in `runs/<run id>/`; every Claude call logs model, input/output tokens, cost and seconds (NFR-2).
- Models: `claude-opus-5-5` ($4 in / $20 out per million tokens) and `claude-sonnet-5-5` ($2 / $10). One setting for shot calls, one for the summary. Default Opus for both. `output_config.effort` is `"medium"` for both, so the comparison is fair.
- No server-side model fallback: the run compares models, so a silent switch would spoil the comparison. A refusal counts as a rejected answer.
- Every item in `timeline.json` has a start, an end and an id made by code (Research v2, "editing usefulness"): shots `1..N`, words `w1..`, sounds `s1..`, silences `q1..`, black ranges `b1..`. Beats are single frames and keep only a frame.
- Only chosen frames and text go to the API (NFR-3). Tests never call the API.
- Each part's licence (code and model weights) goes in `docs/licences.md` before it is installed; anything non-commercial or unclear stops the task and goes to the owner (NFR-5).

## Review Focus

1. **A phone video with a variable frame rate.** Expected: `prepare` converts it to a constant rate so frame numbers and seconds agree. Test in Task 3 (`test_prepare_makes_constant_frame_rate`).
2. **A video with no audio track.** Expected: speech, sounds and beats return empty results and the run completes. Tests in Task 3 (`has_audio` false) and Task 8 (`test_graph_runs_without_audio`).
3. **A file that is too long, or not a video.** Expected: the run stops at `prepare` with a readable reason. Tests in Task 3 (`test_prepare_refuses_over_60_seconds`, `test_prepare_refuses_non_video`).
4. **A cut on the first or last frame, or two cuts one frame apart.** Expected: no empty shots, no zero-length shots. Test in Task 9 (`test_shots_ignore_edge_cuts_and_keep_one_frame_shots`).
5. **The API errors or refuses on one shot.** Expected: treated as a rejected answer (one retry, then `failed`); other shots and the summary still run. Test in Task 11 (`test_api_error_counts_as_rejected_answer`).

---

### Task 1: Project skeleton, ffmpeg and the test clips

**Files:**
- Create: `pyproject.toml`, `analyser/__init__.py`, `analyser/cli.py`, `tests/conftest.py`, `tests/clips/make_clips.py`, `docs/licences.md`

**Interfaces:**
- Produces: CLI entry point `va = "analyser.cli:main"`; pytest fixture `clips: dict[str, Path]` with keys `cuts`, `one_take`, `speech`, `no_audio`, `too_long`, `ntsc`; marker `slow`.

- [ ] **Step 1: Install ffmpeg and set up the package**

Run: `brew install ffmpeg`, then `uv init --package --python 3.12 --name video-analyser .` (package dir renamed to `analyser`), `uv add pydantic`, `uv add --dev pytest ruff`. Register the marker `slow` in `pyproject.toml`.

- [ ] **Step 2: Start `docs/licences.md`**

A table: part · version · code licence · weights licence · source link · checked on. First row: ffmpeg (check the Homebrew build's licence with `ffmpeg -L`).

- [ ] **Step 3: Write `tests/clips/make_clips.py`**

`make_clips(out_dir: Path) -> dict[str, Path]`, built with ffmpeg `lavfi` and macOS `say`, cached in `tests/clips/out/` (git-ignored):
- `cuts`: 640×360, 25 fps, 6 s; red 2 s, green 2 s, blue 2 s (cuts at frames 50 and 100); 440 Hz sine for 5 s then 1 s of silence.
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

### Task 2: The forms and the frame clock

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
  - `ShotDescription`: exactly the Design §4 form (`shot_id: int`, `location: str`, `subjects: str`, `action: str`, `framing: Literal["close-up","medium","wide"]`, `text_on_screen: list[str]`, `speaker: Literal["voiceover","on-screen person","nobody"]`)
  - `ShotResult(shot_id: int, start_frame: int, end_frame: int, description: ShotDescription | None, status: Literal["ok","failed"], attempts: int, failure: str | None)`
  - `Location(name: str, shot_ids: list[int])`, `Structure(beginning: list[int], middle: list[int], end: list[int])`
  - `SummaryForm(summary: str, structure: Structure, locations: list[Location])` (what Claude fills)
  - `CallLog(step: str, model: str, input_tokens: int, output_tokens: int, cost_usd: float, seconds: float, attempt: int)`
  - `StepLog(step: str, seconds: float, note: str)`
  - `Timeline`: `video` (file, length_s, frame_rate), `summary: SummaryForm | None`, `summary_status: Literal["ok","failed"]`, `shots: list[ShotResult]`, `transcript: list[TranscriptWord]`, `audio` (music, effects, silences, loudness, beats, tempo_bpm), `run` (steps: list[StepLog], calls: list[CallLog], total_cost_usd, total_seconds)
- Produces (`analyser/clock.py`): `seconds(frame: int, info: VideoInfo) -> float`, `to_frame(t: float, info: VideoInfo) -> int` (rounds to nearest frame).

- [ ] **Step 1: Write the failing tests**

```python
def test_clock_round_trip_ntsc():
    info = VideoInfo(file="x", frames=90, fps_num=30000, fps_den=1001, width=1, height=1, has_audio=True)
    assert seconds(30, info) == pytest.approx(1.001)
    assert to_frame(1.001, info) == 30

def test_every_timeline_item_has_an_id():
    # build a minimal Timeline with one shot, word, sound, silence; dump it and check every item
    # under shots, transcript, audio.effects, audio.music, audio.silences has id, start_frame, end_frame
    ...

def test_shot_description_rejects_unknown_framing():
    with pytest.raises(ValidationError):
        ShotDescription(shot_id=1, location="k", subjects="s", action="a",
                        framing="extreme close-up", text_on_screen=[], speaker="nobody")
```

- [ ] **Step 2: Run, see them fail, implement, see them pass**

Run: `uv run pytest tests/test_forms.py tests/test_clock.py -v`: FAIL (import), then PASS.

- [ ] **Step 3: Commit**

`feat: forms and frame clock`. **Stop: walk the owner through `forms.py` against Design §4.**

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
  - `class State(TypedDict, total=False)`: `run_dir: str`, `models: dict[str, str]` (keys `shots`, `summary`), `video: dict`, `ffmpeg: dict`, `words: list`, `sounds: list`, `beats: dict`, `merged: dict`, `shots: list`, `described: Annotated[list, operator.add]`, `summary: dict`, `steps: Annotated[list, operator.add]`, `calls: Annotated[list, operator.add]`.
  - `@dataclass class Steps` holding one callable per node (`prepare`, `ffmpeg`, `speech`, `sounds`, `beats`, and later `merge`, `frames`, `describe_shot`, `summary`), defaulting to the real ones, so tests can pass fast fakes.
  - `build_graph(steps: Steps, claude=None) -> CompiledStateGraph`. Every node is wrapped by `saved_step(name)`, which times it, writes `<name>.json`, adds a `StepLog`, and turns any exception into `StepFailed(name, reason)`.
  - CLI: `va analyse <video> [--shot-model M] [--summary-model M]` prints one line per finished step with the time since start.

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
- Modify: `analyser/graph.py` (four tools → `merge`)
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

### Task 10: `frames`: choose, extract, resize, remove near-duplicates

**Files:**
- Create: `analyser/steps/frames.py`
- Modify: `analyser/graph.py` (`merge → frames`)
- Test: `tests/steps/test_frames.py`

**Interfaces:**
- Produces: `choose_frames(start: int, end: int, info: VideoInfo) -> list[int]`; `keep_distinct(embeddings: np.ndarray, threshold: float = 0.95) -> list[int]` (indices kept; the first is always kept; a frame is dropped when its cosine similarity to the last kept frame is ≥ threshold); `pick_frames(run_dir: Path, info: VideoInfo, merged: Merged) -> list[Shot]` (shots with `frames` filled; JPEGs at `frames/shot-<id>-<frame>.jpg`, resized to fit 1280×720 or 720×1280).
- Rule for `choose_frames`: shot of 10 s or less → first, middle `(start+end-1)//2`, last `end-1`, without repeats. Over 10 s → `start + k*round(3*fps)` while `< end`, then `end-1` if not already there, capped at 20 in total.

- [ ] **Step 1: Write the failing tests**

```python
def test_short_shot(): assert choose_frames(50, 100, info25) == [50, 74, 99]
def test_one_frame_shot(): assert choose_frames(60, 61, info25) == [60]
def test_twelve_second_shot(): assert choose_frames(0, 300, info25) == [0, 75, 150, 225, 299]
def test_sixty_second_shot_caps_at_20(): assert len(choose_frames(0, 1500, info25)) == 20
def test_keep_distinct(): # vectors a, a, b → [0, 2]
@pytest.mark.slow
def test_pick_frames_on_cuts_clip(): # 3 shots; solid colours mean each shot keeps 1 frame; files exist; width <= 1280
```

- [ ] **Step 2: Check the licence, install, implement, pass**

SigLIP 2 (`google/siglip2-base-patch16-224`) in `docs/licences.md`; `uv add transformers torch pillow`. Extract each frame with ffmpeg `select=eq(n\,F)` on `video.mp4`.

- [ ] **Step 3: Commit**

`feat: frames with SigLIP 2 de-duplication`. **Stop: look at the kept frames together, and at how many SigLIP removed.**

---

### Task 11: `describe_shot`: one Claude call per shot, checked in code

**Files:**
- Create: `analyser/claude.py`, `analyser/pricing.py`, `analyser/steps/describe_shot.py`, `analyser/prompts/shot.md`
- Modify: `analyser/graph.py` (conditional edge + `Send`)
- Test: `tests/steps/test_describe_shot.py`, `tests/fakes.py`

**Interfaces:**
- Produces:
  - `pricing.cost_usd(model: str, input_tokens: int, output_tokens: int) -> float` with `PRICES = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0)}` per million tokens.
  - `claude.ask(client, model: str, system: str, images: list[Path], text: str, form: type[BaseModel]) -> tuple[BaseModel | None, CallLog, str | None]`. It calls `client.messages.parse(model=…, max_tokens=16000, output_config={"effort": "medium"}, system=…, messages=[{"role": "user", "content": [*image blocks (base64 image/jpeg), text block]}], output_format=form)` and returns `(parsed_output, log, reason)`, where `reason` is set when `stop_reason == "refusal"` or an `anthropic.APIError` was raised.
  - `check_shot(desc: ShotDescription, expected_id: int) -> str | None`: a reason when `shot_id != expected_id`, or `location`, `subjects` or `action` is blank.
  - `describe_shot(client, model: str, shot: Shot, merged: Merged, info: VideoInfo, run_dir: Path) -> tuple[ShotResult, list[CallLog]]`. Attempt 1; if rejected, attempt 2 with the line "Your last answer was rejected: <reason>." added; a second rejection gives `status="failed"`. Writes `shots/shot-<id>.json`.
  - Graph: `add_conditional_edges("frames", fan_out, ["describe_shot"])`, where `fan_out` returns one `Send("describe_shot", {...})` per shot; `describe_shot` returns `{"described": [result], "calls": logs}`.
  - `tests/fakes.py`: `FakeClaude(answers: list)` whose `.messages.parse(**kw)` pops the next answer (a `ShotDescription`, the string `"refusal"`, or an exception) and records `kw`.
- The prompt (`prompts/shot.md`) tells Claude it sees frames of one shot, gives the shot id, the shot's words and sounds as text, asks for the form, and says that times are not needed.

- [ ] **Step 1: Write the failing tests**

`test_good_answer_is_ok` (`status == "ok"`, `attempts == 1`, one CallLog with cost > 0), `test_empty_action_retries_then_ok` (`attempts == 2`, second request contains "rejected"), `test_wrong_shot_id_twice_is_failed` (`status == "failed"`, `failure` names the id), `test_api_error_counts_as_rejected_answer`, `test_refusal_counts_as_rejected_answer`, `test_request_has_images_before_text_and_no_times` (the request content is image blocks then one text block), `test_shots_described_in_parallel` (graph with 3 shots and a fake that sleeps 0.3 s → `described` has 3 results in under 0.6 s).

- [ ] **Step 2: Run, fail, implement, pass**

`uv add anthropic python-dotenv`; licence row for the SDK.

- [ ] **Step 3: Commit**

`feat: describe_shot with checks and one retry`. **Stop: read the prompt and one recorded fake request with the owner.**

---

### Task 12: `summary`

**Files:**
- Create: `analyser/steps/summary.py`, `analyser/prompts/summary.md`
- Modify: `analyser/graph.py` (`describe_shot → summary`)
- Test: `tests/steps/test_summary.py`

**Interfaces:**
- Consumes: `claude.ask`, `Merged`, the `described` list.
- Produces: `check_summary(form: SummaryForm, shot_ids: set[int]) -> str | None` (a reason for an empty summary, or a shot id in `structure` or `locations` that does not exist); `summarise(client, model: str, merged: Merged, described: list[ShotResult], info: VideoInfo, run_dir: Path) -> tuple[SummaryForm | None, Literal["ok","failed"], list[CallLog]]`. Same retry rule as shots (the choice in `docs/analysis.md` §3.5). Text only, no pictures: the transcript, the sounds and every shot form, each labelled with its shot id. Writes `summary.json`.

- [ ] **Step 1: Write the failing tests**

`test_summary_ok`, `test_unknown_shot_in_structure_retries`, `test_failed_summary_still_returns`, `test_failed_shots_are_marked_in_the_input` (the text sent says "shot 2: description failed").

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: summary`. **Stop.**

---

### Task 13: `end`: timeline.json, and the first real run

**Files:**
- Create: `analyser/steps/end.py`
- Modify: `analyser/graph.py` (`summary → end → END`), `analyser/cli.py`
- Test: `tests/steps/test_end.py`, `tests/test_cli.py`

**Interfaces:**
- Produces: `build_timeline(state: State) -> Timeline` and writes `timeline.json` and `run.json` (`status: "done" | "failed"`, `failed_step`, `reason`, `models`, `started`, `video` name, `shots`, `total_cost_usd`, `total_seconds`).
- CLI prints the path to `timeline.json`, the cost and the time, and exits 1 with "<step> failed: <reason>" on `StepFailed`.

- [ ] **Step 1: Write the failing tests**

`test_timeline_has_all_parts` (with fakes on `cuts`: 3 shots, every shot start/end from merge, `audio.silences` not empty, totals equal the sum of the call logs), `test_every_cut_is_a_shot`, `test_no_cut_video_is_one_call` (on `one_take`, the fake got exactly 2 calls: 1 shot + 1 summary), `test_cli_reports_failed_step` (`too_long` → exit 1, message starts with "prepare failed").

- [ ] **Step 2: Run, fail, implement, pass, commit**

`feat: timeline.json and the complete command`.

- [ ] **Step 3: First real run (the owner's press)**

The owner puts `ANTHROPIC_API_KEY` in `.env` and runs `uv run va analyse <own clip>`. Together: read `timeline.json` against the clip, check the time is under 3 min and the cost under $0.70 (NFR-4), and note what went wrong for the test plan. **Stop. This is the "done" line of the Requirements (§9) for the command line.**

---

### Task 14: The server: runs, live steps, types for React

**Files:**
- Create: `analyser/server.py`, `analyser/events.py`, `analyser/types_export.py`
- Modify: `analyser/graph.py` (emit `started` / `retrying` with `get_stream_writer()`), `analyser/cli.py` (`va serve`, `va types`)
- Test: `tests/test_server.py`, `tests/test_types_export.py`

**Interfaces:**
- Produces:
  - `StepEvent(BaseModel)`: `run_id: str`, `step: str` (`"describe_shot:3"` for shot calls), `status: Literal["started","done","retrying","failed"]`, `at_s: float`, `note: str`, `tokens: int`, `cost_usd: float`.
  - Routes: `POST /runs` (multipart: `video`, `shot_model`, `summary_model` → `{"run_id"}`; runs the graph in a background thread), `GET /runs/{id}/events` (server-sent events, one `StepEvent` per line, ends after `end` or `failed`), `GET /runs` (every `run.json`, newest first), `GET /runs/{id}` (`run.json` + `timeline.json`), and `GET /runs/{id}/files/{path}` for `video.mp4` and the frames, a fifth route the screens need to show the video (noted for the owner).
  - `va types` writes `web/src/contract.ts` from the JSON Schemas of `Timeline`, `StepEvent` and the `run.json` model, through `json-schema-to-typescript`.

- [ ] **Step 1: Write the failing tests**

With FastAPI's `TestClient` and fake steps: `test_post_run_then_events_end_with_done`, `test_events_show_retrying_for_a_rejected_shot`, `test_list_runs_newest_first`, `test_files_route_refuses_paths_outside_the_run` (`../../.env` → 404), `test_contract_ts_is_up_to_date` (regenerating gives the committed file).

- [ ] **Step 2: Run, fail, implement, pass, commit**

`uv add fastapi uvicorn python-multipart`. `feat: server and generated types`. **Stop: follow a run's events with `curl -N` together.**

---

### Task 15: Screens 1 and 2: New analysis and Steps as they run

**Files:**
- Create: `web/` (Vite React TS), `web/src/api.ts`, `web/src/theme.css`, `web/src/screens/Analyse.tsx`, `web/src/components/ChannelStrip.tsx`, `web/src/lib/time.ts`
- Test: `web/src/lib/time.test.ts`, `web/src/components/ChannelStrip.test.tsx`

**Interfaces:**
- Consumes: `web/src/contract.ts`, the routes of Task 14.
- Produces: `formatTime(frame: number, fpsNum: number, fpsDen: number): string` (`"00:06.00"`); `<ChannelStrip step label status value seconds />`.
- Look and copy: `docs/screens/1-new-analysis.png` and `docs/screens/2-steps-running.png`, the Design's Console & Tape. Take colours, fonts (Bodoni Moda, Jost, Michroma, Martian Mono) and spacing from `docs/screens/source/` (`direction.md` is the contract; the `.html` files are the drawn screens). Dark navy panels, hairline rules, green only for live or pressable, amber for retry or failure. Banks left to right: Measure (4) · Code (merge, frames) · Claude (one strip per shot, added when frames finishes) · Summary. A meter fills only when its step's state changes; nothing moves on its own.

- [ ] **Step 1: Write the failing tests**

`formatTime(180, 30, 1) === "00:06.00"`; a strip with `status="retrying"` renders "retry 1/1" in the amber class; a `done` strip shows its value and seconds.

- [ ] **Step 2: Run (`npm test`), fail, implement, pass, commit**

`feat(web): new analysis and live steps`. **Stop: start a run from the screen with the owner.**

---

### Task 16: Screen 3: Result

**Files:**
- Create: `web/src/screens/Result.tsx`, `web/src/components/TrackSheet.tsx`, `web/src/lib/trackSheet.ts`
- Test: `web/src/lib/trackSheet.test.ts`

**Interfaces:**
- Produces: `toX(frame: number, frames: number, width: number): number`; `sentences(transcript: TranscriptWord[]): {text, startFrame, shots, crossesCut}[]` (grouped by `sentence`).
- Look: `docs/screens/3-result.png`. Video with frame counter; summary, structure, locations; the track sheet (shots, speech, music, effects, silence, beats, loudness) on one scale with a playhead; clicking a shot seeks the video; the shot list opens to frames and form fields; the transcript by sentence, flagged in amber when spoken across a cut; a `timeline.json` download. A failed shot or a failed summary is shown as failed, never left blank.

- [ ] **Step 1: Failing tests → implement → pass → commit**

`toX(75, 150, 600) === 300`; a sentence whose words span shots 2 and 3 → `shots [2,3]`, `crossesCut true`. `feat(web): result screen`. **Stop.**

---

### Task 17: Screen 4: Past runs and compare

**Files:**
- Create: `web/src/screens/Runs.tsx`, `web/src/screens/Compare.tsx`
- Test: `web/src/screens/Runs.test.tsx`

**Interfaces:**
- Look: `docs/screens/4-past-runs.png`. The table from `GET /runs`, total spent on Claude, a status like "1 shot failed" in amber, and "Compare 2 runs", enabled only for two ticked runs of the same video. Compare (not designed yet, see `docs/analysis.md`) shows the two shot lists side by side, with model, cost and time on top.

- [ ] **Step 1: Failing test → implement → pass → commit**

Ticking runs of two different videos keeps the button disabled; two of the same video enable it. `feat(web): runs and compare`. **Stop: compare an Opus/Opus run with a Sonnet/Opus run of the same clip together.**

---

## After this plan

The evaluation (Requirements §9 and §10, Research v2 §1 and §8): set the clips (20-30), the time tolerance and a pass mark per criterion first; hand-label the clips; run Gemini, architecture A (one call with all frames, added as one extra step after `frames`) and this analyser (B); score them on timeline completeness, temporal accuracy, editing usefulness and overall video understanding, plus cost and time per clip; answer "to what extent" per criterion; and write up what worked, what failed and which dropped tool was missed. That gets its own plan once Task 13 has run on real clips.
