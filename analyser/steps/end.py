"""end: the State becomes timeline.json and run.json. Every time in the file comes from code."""

import time
from datetime import datetime
from pathlib import Path

from analyser.forms import (CallLog, FfmpegResult, Merged, RunSettings, ShotResult, StepLog,
                            SummaryForm, Timeline, TimelineAudio, TimelineRun, TimelineVideo,
                            VideoInfo)
from analyser.runs import save_json


def build_timeline(state: dict, run_dir: Path) -> Timeline:
    info = VideoInfo(**state["video"])
    merged = Merged(**state["merged"])
    ff = FfmpegResult(**state["ffmpeg"])
    settings = RunSettings(**state["settings"])
    calls = [CallLog(**c) for c in state.get("calls", [])]
    steps = [StepLog(**s) for s in state.get("steps", [])]
    if state.get("described"):
        shots = sorted((ShotResult(**r) for r in state["described"]), key=lambda r: r.shot_id)
    else:  # measure only: the shots from merge, nothing described
        shots = [ShotResult(shot_id=s.id, start_frame=s.start_frame, end_frame=s.end_frame,
                            status="failed", attempts=0, failure="not described (measure only)")
                 for s in merged.shots]
    summary = SummaryForm(**state["summary"]) if state.get("summary") else None
    total_s = round(time.time() - state["t0"], 2)
    t = Timeline(
        video=TimelineVideo(file=info.file, frames=info.frames,
                            length_s=round(info.frames * info.fps_den / info.fps_num, 3),
                            frame_rate=f"{info.fps_num}/{info.fps_den}", width=info.width,
                            height=info.height),
        settings=settings, summary=summary,
        summary_status=state.get("summary_status", "skipped"), shots=shots,
        transcript=merged.transcript,
        audio=TimelineAudio(music=[s for s in merged.sounds if s.kind == "music"],
                            effects=[s for s in merged.sounds if s.kind == "effect"],
                            silences=ff.silences, black=ff.black, loudness=ff.loudness,
                            beats=state["beats"]["beats"], tempo_bpm=state["beats"]["tempo_bpm"]),
        run=TimelineRun(steps=steps, calls=calls,
                        total_cost_usd=round(sum(c.cost_usd for c in calls), 6),
                        total_seconds=total_s))
    save_json(run_dir, "timeline.json", t)
    save_json(run_dir, "run.json", {
        "status": "done", "failed_step": None, "reason": None, "settings": settings,
        "described": bool(state.get("described")),
        "started": datetime.fromtimestamp(state["t0"]).isoformat(timespec="seconds"),
        "video": info.file, "shots": len(shots),
        "failed_shots": sum(1 for s in shots if s.status == "failed") if state.get("described") else 0,
        "images": sum(c.images for c in calls), "total_cost_usd": t.run.total_cost_usd,
        "total_seconds": total_s})
    return t
