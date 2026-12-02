"""The truth a clip is scored against. Written by the clip builder (or a dataset converter), never
typed in by a person and never drafted from a tool's output."""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, model_validator


class TruthWord(BaseModel):
    text: str
    start_frame: int | None = None  # None: counts for WER, not for timing


class TruthRange(BaseModel):
    kind: Literal["music", "effect", "silence", "speech"]
    start_frame: int
    end_frame: int
    note: str = ""


class TruthText(BaseModel):
    text: str
    start_frame: int
    end_frame: int


class Probe(BaseModel):
    """A content check made by code. Passes when every group has at least one of its words in the
    chosen fields of the matching output shot (or in the transcript / summary)."""
    kind: Literal["colour", "count", "name", "people", "content", "topic"]
    where: Literal["shot", "transcript+summary", "summary"]
    groups: list[list[str]]  # e.g. [["red"], ["three", "3"]]
    start_frame: int = 0
    end_frame: int = 0


class TruthShot(BaseModel):
    start_frame: int
    end_frame: int
    framing: list[str] | None = None  # the allowed set, None = not scored
    speaker: str | None = None  # None = not scored
    source: str = ""


class Truth(BaseModel):
    clip: str
    kind: Literal["podcast", "action", "animation", "synthetic", "real"]
    source: str  # "construction" or "dataset:<name>"
    frames: int
    fps_num: int
    fps_den: int
    cuts: list[int] = []
    dissolves: list[tuple[int, int]] = []  # (middle frame, length in frames)
    words: list[TruthWord] = []
    words_timed: bool = True
    no_speech: list[TruthRange] = []  # stretches where nothing is said (invented-word test)
    ranges: list[TruthRange] = []
    beats: list[int] = []
    texts: list[TruthText] = []
    shots: list[TruthShot] = []
    probes: list[Probe] = []
    notes: str = ""

    @model_validator(mode="after")
    def _check(self):
        if self.cuts != sorted(set(self.cuts)):
            raise ValueError("cuts must be sorted and unique")
        if any(not 0 < c < self.frames for c in self.cuts):
            raise ValueError("cuts must be strictly inside the video")
        for r in self.ranges + self.no_speech:
            if not 0 <= r.start_frame < r.end_frame <= self.frames:
                raise ValueError(f"range outside the video: {r}")
        return self


def load_truth(path: Path) -> Truth:
    return Truth.model_validate_json(Path(path).read_text())


def truth_hash(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(Path(p).name.encode())
        h.update(json.dumps(json.loads(Path(p).read_text()), sort_keys=True).encode())
    return h.hexdigest()[:16]


def write_truth_file(truth: Truth, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / f"{truth.clip}.json").write_text(truth.model_dump_json(indent=1))
