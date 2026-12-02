"""Every form the pipeline passes around. Every *_frame is an int; every range is [start, end)."""

from typing import Literal

from pydantic import BaseModel, Field


# ---------- Part 1: measurements ----------


class VideoInfo(BaseModel):
    file: str
    frames: int
    fps_num: int
    fps_den: int
    width: int
    height: int
    has_audio: bool

    @property
    def fps(self) -> float:
        return self.fps_num / self.fps_den


class FrameRange(BaseModel):
    id: str
    start_frame: int
    end_frame: int


class LoudnessPoint(BaseModel):
    frame: int
    lufs: float


class FfmpegResult(BaseModel):
    cuts: list[int] = []
    black: list[FrameRange] = []
    silences: list[FrameRange] = []
    loudness: list[LoudnessPoint] = []


class Word(BaseModel):
    id: str
    text: str
    start_frame: int
    end_frame: int
    sentence: int = 0


class SoundTag(BaseModel):
    id: str
    label: str
    kind: Literal["music", "effect"]
    start_frame: int
    end_frame: int
    score: float


class BeatsResult(BaseModel):
    tempo_bpm: float = 0.0
    beats: list[int] = []


class Shot(BaseModel):
    id: int
    start_frame: int
    end_frame: int
    words: list[int] = []  # indices into Merged.transcript
    sounds: list[int] = []  # indices into Merged.sounds
    beats: list[int] = []  # beat frames inside the shot
    frames: list[int] = []  # frames picked for Claude (Part 2)


class TranscriptWord(Word):
    shots: list[int] = []
    crosses_cut: bool = False


class Merged(BaseModel):
    shots: list[Shot]
    transcript: list[TranscriptWord] = []
    sounds: list[SoundTag] = []
    dropped_words: list[Word] = []


class StepLog(BaseModel):
    step: str
    seconds: float
    note: str = ""
    started_s: float = 0.0  # seconds since the run started


# ---------- Part 2: Claude ----------

Framing = Literal["close-up", "medium", "wide"]
Speaker = Literal["voiceover", "on-screen person", "nobody"]


class ShotDescription(BaseModel):
    """What Claude fills for one shot (Design §4). Claude never writes a time."""

    shot_id: int = Field(description="The shot id given in the prompt, repeated exactly.")
    location: str = Field(description="Where the shot takes place, e.g. 'kitchen, morning light'.")
    subjects: str = Field(description="Who and what is in the shot: people, animals, objects, "
                          "with colours and counts when they are clear.")
    action: str = Field(description="What happens in the shot.")
    framing: Framing = Field(description="How close the camera is to the main subject.")
    text_on_screen: list[str] = Field(description="Every piece of readable text, exactly as "
                                      "written. Empty list if none.")
    speaker: Speaker = Field(description="Who is speaking in this shot: a person seen speaking, "
                             "a voice with no speaker seen, or nobody.")


class AllShotsForm(BaseModel):
    shots: list[ShotDescription]


class ShotResult(BaseModel):
    shot_id: int
    start_frame: int
    end_frame: int
    description: ShotDescription | None = None
    status: Literal["ok", "failed"]
    attempts: int
    failure: str | None = None
    frames: list[int] = []


class Location(BaseModel):
    name: str
    shot_ids: list[int]


class Structure(BaseModel):
    beginning: list[int]
    middle: list[int]
    end: list[int]


class SummaryForm(BaseModel):
    summary: str = Field(description="A few sentences on what the video shows and says.")
    structure: Structure = Field(description="Which shot ids make the beginning, middle and end.")
    locations: list[Location] = Field(description="Each distinct place and the shot ids in it.")


class CallLog(BaseModel):
    step: str
    model: str
    input_tokens: int
    output_tokens: int
    images: int
    cost_usd: float
    seconds: float
    attempt: int
    error: str | None = None


class RunSettings(BaseModel):
    """Defaults chosen by the Part 2 comparisons (2 Dec 2026): one call for all shots (A) with
    Sonnet, Opus for the summary. Per shot (B) with Opus stays available as the quality mode."""
    arch: Literal["a", "b"] = "a"
    frame_rule: Literal["first-middle-last", "one-per-second", "every-frame"] = "first-middle-last"
    shot_model: str = "claude-sonnet-5-5"
    summary_model: str = "claude-opus-5-5"


class TimelineVideo(BaseModel):
    file: str
    frames: int
    length_s: float
    frame_rate: str
    width: int
    height: int


class TimelineAudio(BaseModel):
    music: list[SoundTag] = []
    effects: list[SoundTag] = []
    silences: list[FrameRange] = []
    black: list[FrameRange] = []
    loudness: list[LoudnessPoint] = []
    beats: list[int] = []
    tempo_bpm: float = 0.0


class TimelineRun(BaseModel):
    steps: list[StepLog] = []
    calls: list[CallLog] = []
    total_cost_usd: float = 0.0
    total_seconds: float = 0.0


class Timeline(BaseModel):
    video: TimelineVideo
    settings: RunSettings
    summary: SummaryForm | None = None
    summary_status: Literal["ok", "failed", "skipped"] = "skipped"
    shots: list[ShotResult] = []
    transcript: list[TranscriptWord] = []
    audio: TimelineAudio = TimelineAudio()
    run: TimelineRun = TimelineRun()
