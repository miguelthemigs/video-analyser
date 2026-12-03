"""The LangGraph pipeline.

START → prepare → (cuts | ffmpeg | speech | sounds | beats, at the same time) → merge → frames
      → describe_all (A, default)  or  describe_shot × N (B, in parallel) → summary → end → END
Without Claude (measure only) merge goes straight to end.
"""

import operator
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from analyser.forms import (BeatsResult, FfmpegResult, Merged, RunSettings, Shot, ShotResult,
                            SoundTag, StepLog, VideoInfo, Word)
from analyser.runs import StepFailed, save_json, to_jsonable


class State(TypedDict, total=False):
    run_dir: str
    source: str
    t0: float
    settings: dict
    describe: bool
    video: dict
    cuts: list
    ffmpeg: dict
    words: list
    sounds: list
    beats: dict
    merged: dict
    shots: list
    described: Annotated[list, operator.add]
    calls: Annotated[list, operator.add]
    summary: dict | None
    summary_status: str
    steps: Annotated[list, operator.add]
    timeline: dict


def _real(name: str) -> Callable:
    def call(*a, **k):
        from analyser.steps import (beats, describe_all, describe_shot, ffmpeg_measure, frames,
                                    merge, prepare, sounds, speech, summary)
        from analyser.steps import cuts as cuts_step
        fn = {"prepare": prepare.prepare, "cuts": lambda rd, info: cuts_step.transnet_cuts(
                  rd / "video.mp4", info),
              "ffmpeg": ffmpeg_measure.measure_ffmpeg,
              "speech": speech.transcribe, "sounds": sounds.tag_sounds, "beats": beats.find_beats,
              "merge": merge.merge, "frames": frames.pick_frames,
              "describe_shot": describe_shot.describe_shot,
              "describe_all": describe_all.describe_all, "summary": summary.summarise}[name]
        return fn(*a, **k)
    return call


@dataclass
class Steps:
    """One callable per node, defaulting to the real ones, so tests can pass fast fakes."""
    prepare: Callable = field(default_factory=lambda: _real("prepare"))
    cuts: Callable | None = field(default_factory=lambda: _real("cuts"))  # None: use scdet's cuts
    ffmpeg: Callable = field(default_factory=lambda: _real("ffmpeg"))
    speech: Callable = field(default_factory=lambda: _real("speech"))
    sounds: Callable = field(default_factory=lambda: _real("sounds"))
    beats: Callable = field(default_factory=lambda: _real("beats"))
    merge: Callable = field(default_factory=lambda: _real("merge"))
    frames: Callable = field(default_factory=lambda: _real("frames"))
    describe_shot: Callable = field(default_factory=lambda: _real("describe_shot"))
    describe_all: Callable = field(default_factory=lambda: _real("describe_all"))
    summary: Callable = field(default_factory=lambda: _real("summary"))


def saved_step(name: str, fn: Callable[[State], dict], save_key: str | None = None,
               note: Callable[[dict], str] = lambda out: "",
               file: str | None = None) -> Callable[[State], dict]:
    """Times the node, writes <name>.json, adds a StepLog, and names the step on any failure."""
    def node(state: State) -> dict:
        t = time.time()
        try:
            out = fn(state)
        except StepFailed:
            raise
        except Exception as e:
            raise StepFailed(name, f"{type(e).__name__}: {e}") from e
        if save_key:
            save_json(Path(state["run_dir"]), file or f"{name}.json", out[save_key])
        log = StepLog(step=name, seconds=round(time.time() - t, 2), note=note(out),
                      started_s=round(t - state.get("t0", t), 2))
        return {**out, "steps": [log.model_dump()]}
    return node


def build_graph(steps: Steps | None = None, claude: Any = None):
    s = steps or Steps()
    info = lambda st: VideoInfo(**st["video"])  # noqa: E731
    rd = lambda st: Path(st["run_dir"])  # noqa: E731

    def prepare(st):
        return {"video": s.prepare(Path(st["source"]), rd(st)).model_dump()}

    def cuts(st):
        return {"cuts": list(s.cuts(rd(st), info(st))) if s.cuts else None}

    def ffmpeg(st):
        return {"ffmpeg": s.ffmpeg(rd(st), info(st)).model_dump()}

    def speech(st):
        return {"words": to_jsonable(s.speech(rd(st), info(st)))}

    def sounds(st):
        return {"sounds": to_jsonable(s.sounds(rd(st), info(st)))}

    def beats(st):
        return {"beats": s.beats(rd(st), info(st)).model_dump()}

    def merge(st):
        ff = FfmpegResult(**st["ffmpeg"])
        if st.get("cuts") is not None:  # TransNetV2's cuts are the shot borders; scdet's stay logged
            ff = ff.model_copy(update={"cuts": st["cuts"]})
        m = s.merge(info(st), ff, [Word(**w) for w in st["words"]],
                    [SoundTag(**t) for t in st["sounds"]], BeatsResult(**st["beats"]))
        return {"merged": m.model_dump()}

    def frames(st):
        shots = s.frames(rd(st), info(st), Merged(**st["merged"]), st["settings"]["frame_rule"])
        return {"shots": to_jsonable(shots)}

    def describe_shot(st):
        r, logs = s.describe_shot(claude, st["settings"]["shot_model"], Shot(**st["shot"]),
                                  Merged(**st["merged"]), info(st), rd(st))
        return {"described": [r.model_dump()], "calls": to_jsonable(logs)}

    def describe_all(st):
        rs, logs = s.describe_all(claude, st["settings"]["shot_model"],
                                  [Shot(**x) for x in st["shots"]], Merged(**st["merged"]),
                                  info(st), rd(st))
        return {"described": to_jsonable(rs), "calls": to_jsonable(logs)}

    def summary(st):
        form, status, logs = s.summary(claude, st["settings"]["summary_model"],
                                       Merged(**st["merged"]),
                                       [ShotResult(**r) for r in st["described"]], info(st), rd(st))
        return {"summary": to_jsonable(form), "summary_status": status, "calls": to_jsonable(logs)}

    def end(st):
        from analyser.steps.end import build_timeline
        return {"timeline": build_timeline(st, rd(st)).model_dump()}

    def after_merge(st):
        return "frames" if st.get("describe") else "end"

    def route_describe(st):
        if st["settings"]["arch"] == "a":
            return "describe_all"
        return [Send("describe_shot", {**{k: st[k] for k in ("run_dir", "t0", "settings",
                                                              "video", "merged")}, "shot": shot})
                for shot in st["shots"]]

    g = StateGraph(State)
    g.add_node("prepare", saved_step("prepare", prepare))
    g.add_node("cuts", saved_step("cuts", cuts, "cuts",
                                  lambda o: f"{len(o['cuts'] or [])} cuts (TransNetV2)"))
    g.add_node("ffmpeg", saved_step("ffmpeg", ffmpeg, "ffmpeg",
                                    lambda o: f"{len(o['ffmpeg']['cuts'])} cuts"))
    g.add_node("speech", saved_step("speech", speech, "words", lambda o: f"{len(o['words'])} words"))
    g.add_node("sounds", saved_step("sounds", sounds, "sounds", lambda o: f"{len(o['sounds'])} tags"))
    g.add_node("beats", saved_step("beats", beats, "beats",
                                   lambda o: f"{len(o['beats']['beats'])} beats"))
    g.add_node("merge", saved_step("merge", merge, "merged", file="merged.json", note=
                                   lambda o: f"{len(o['merged']['shots'])} shots"))
    g.add_node("frames", saved_step("frames", frames, "shots",
                                    lambda o: f"{sum(len(x['frames']) for x in o['shots'])} frames"))
    g.add_node("describe_shot", saved_step("describe_shot", describe_shot,
                                           note=lambda o: f"shot {o['described'][0]['shot_id']}: "
                                                          f"{o['described'][0]['status']}"))
    g.add_node("describe_all", saved_step("describe_all", describe_all))
    g.add_node("summary", saved_step("summary", summary, note=lambda o: o["summary_status"]))
    g.add_node("end", saved_step("end", end))
    g.add_edge(START, "prepare")
    for tool in ("cuts", "ffmpeg", "speech", "sounds", "beats"):
        g.add_edge("prepare", tool)
    g.add_edge(["cuts", "ffmpeg", "speech", "sounds", "beats"], "merge")
    g.add_conditional_edges("merge", after_merge, ["frames", "end"])
    g.add_conditional_edges("frames", route_describe, ["describe_shot", "describe_all"])
    g.add_edge("describe_shot", "summary")
    g.add_edge("describe_all", "summary")
    g.add_edge("summary", "end")
    g.add_edge("end", END)
    return g.compile()


def run(video: Path, run_dir: Path, settings: RunSettings, claude=None, steps: Steps | None = None,
        describe: bool = True, on_task: Callable[[dict, float], None] | None = None) -> dict:
    """on_task, if given, is called with each LangGraph task as it starts and as it finishes
    (the screens show the steps live from it) and the run's start time."""
    graph = build_graph(steps, claude)
    state = {"run_dir": str(run_dir), "source": str(video), "t0": time.time(),
             "settings": settings.model_dump(), "describe": describe and claude is not None}
    try:
        if on_task is None:
            return graph.invoke(state)
        final = state
        for mode, chunk in graph.stream(state, stream_mode=["tasks", "values"]):
            if mode == "values":
                final = chunk
            else:
                on_task(chunk, state["t0"])
        return final
    except StepFailed as e:
        save_json(run_dir, "run.json", {"status": "failed", "failed_step": e.step,
                                        "reason": e.reason, "settings": settings.model_dump(),
                                        "video": Path(video).name})
        raise
