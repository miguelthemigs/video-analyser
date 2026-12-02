"""Comparison 1 (Part 1, local and free): cuts on every frame vs 1 frame per second, and the gates."""

import json
import time
from pathlib import Path

from analyser import graph
from analyser.forms import RunSettings, VideoInfo
from analyser.lab.decide import decide
from analyser.lab.one_fps import one_fps_cuts, unseen_shots
from analyser.lab.score import TOL, score_events, score_ranges, score_words
from analyser.lab.truth import Truth, load_truth
from analyser.runs import save_json
from analyser.steps.ffmpeg_measure import parse_scdet, scdet_log
from analyser.steps.frames import sample_frames


def score_clip(run_dir: Path, truth: Truth) -> dict:
    info = VideoInfo(**json.loads((run_dir / "prepare.json").read_text()))
    if info.frames != truth.frames:
        raise ValueError(f"truth is for {truth.frames} frames, the run has {info.frames}")
    tl = json.loads((run_dir / "timeline.json").read_text())
    ff = json.loads((run_dir / "ffmpeg.json").read_text())
    W = round(info.fps)
    video = run_dir / "video.mp4"
    t = time.time()
    ef_cuts = parse_scdet(scdet_log(video), info)
    ef_s = time.time() - t
    t = time.time()
    fps1_cuts = one_fps_cuts(video, info)
    fps1_s = time.time() - t
    samples = sample_frames(info)
    shots = list(zip([0, *truth.cuts], [*truth.cuts, truth.frames]))
    short = [(a, b) for a, b in shots if b - a < W]
    unseen = unseen_shots(truth.cuts, truth.frames, samples)
    out = {
        "clip": truth.clip, "kind": truth.kind, "frames": info.frames, "truth_cuts": len(truth.cuts),
        "cuts_ef": score_events(ef_cuts, truth.cuts, TOL["cut"], W).model_dump(),
        "cuts_1fps": score_events(fps1_cuts, truth.cuts, TOL["cut"], W).model_dump(),
        "ef_seconds": round(ef_s, 2), "fps1_seconds": round(fps1_s, 2),
        "short_shots": len(short), "short_unseen_1fps": sum(1 for s in short if s in unseen),
        "shots_unseen_1fps": len(unseen),
        "pipeline_cuts_equal_ef": ff["cuts"] == ef_cuts,
    }
    if truth.dissolves:
        mid, n = truth.dissolves[0]
        out["dissolve"] = score_events(ef_cuts, [mid], n // 2 + 2, W).model_dump()
    if truth.words:
        tts = truth.source == "construction"
        found = [(w["text"], w["start_frame"]) for w in tl["transcript"]]
        out["words"] = score_words(found, truth, TOL["word_tts"] if tts else TOL["word"]).model_dump()
        out["words"]["tol"] = TOL["word_tts"] if tts else TOL["word"]
    elif truth.no_speech:
        out["words"] = score_words([(w["text"], w["start_frame"]) for w in tl["transcript"]],
                                   truth, TOL["word"]).model_dump()
    found_ranges = [("silence", q["start_frame"], q["end_frame"]) for q in tl["audio"]["silences"]]
    found_ranges += [("effect", s["start_frame"], s["end_frame"]) for s in tl["audio"]["effects"]]
    found_ranges += [("effect", s["start_frame"], s["end_frame"]) for s in tl["audio"]["music"]]
    if any(r.kind == "silence" for r in truth.ranges):
        out["silences"] = score_ranges(found_ranges, truth.ranges, "silence", TOL["silence"]).model_dump()
    if any(r.kind == "effect" and r.note != "no speech" for r in truth.ranges):
        out["effects"] = score_ranges(found_ranges, truth.ranges, "effect", W).model_dump()
    if truth.beats:
        out["beats"] = score_events(tl["audio"]["beats"], truth.beats, TOL["beat"], TOL["beat"]).model_dump()
    out["run_seconds"] = tl["run"]["total_seconds"]
    out["steps"] = {s["step"]: s["seconds"] for s in tl["run"]["steps"]}
    return out


def run_part1(testset: Path, runs: Path, out: Path) -> dict:
    runs.mkdir(parents=True, exist_ok=True)
    results = []
    for tj in sorted(testset.glob("*.json")):
        truth = load_truth(tj)
        run_dir = runs / truth.clip
        if not (run_dir / "timeline.json").exists():
            run_dir.mkdir(parents=True, exist_ok=True)
            graph.run(testset / f"{truth.clip}.mp4", run_dir, RunSettings(), describe=False)
        r = score_clip(run_dir, truth)
        save_json(run_dir, "score.json", r)
        results.append(r)
        print(f"{truth.clip:<24} EF F1 {r['cuts_ef']['f1']:.2f}  1fps F1 {r['cuts_1fps']['f1']:.2f}",
              flush=True)
    with_cuts = [r for r in results if r["truth_cuts"] >= 3]
    verdict = decide("every frame", "1 fps", [r["cuts_ef"]["f1"] for r in with_cuts],
                     [r["cuts_1fps"]["f1"] for r in with_cuts], "cut F1 at 2 frames",
                     time_x=[r["ef_seconds"] for r in with_cuts],
                     time_y=[r["fps1_seconds"] for r in with_cuts], default="every frame",
                     max_time_ratio=None, time_cap=30.0)
    by_kind = {}
    for k in ("podcast", "action", "animation", "synthetic"):
        rs = [r for r in with_cuts if r["kind"] == k]
        if len(rs) >= 1:
            by_kind[k] = decide("every frame", "1 fps", [r["cuts_ef"]["f1"] for r in rs],
                                [r["cuts_1fps"]["f1"] for r in rs], "cut F1 at 2 frames",
                                time_x=[r["ef_seconds"] for r in rs],
                                time_y=[r["fps1_seconds"] for r in rs], default="every frame",
                                max_time_ratio=None, time_cap=30.0).dict()
    summary = {"verdict": verdict.dict(), "by_kind": by_kind, "clips": results}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1))
    return summary
