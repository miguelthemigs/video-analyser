"""describe_all (architecture A): one Claude call for every shot. Exists to be compared with B."""

from pathlib import Path

from analyser.claude import ask, image_block, text_block
from analyser.forms import AllShotsForm, CallLog, Merged, Shot, ShotResult, VideoInfo
from analyser.runs import save_json
from analyser.steps.describe_shot import PROMPTS, check_shot, frame_path, shot_text


def check_all(form: AllShotsForm, expected_ids: list[int]) -> dict[int, str | None]:
    out = {}
    for sid in expected_ids:
        mine = [d for d in form.shots if d.shot_id == sid]
        if not mine:
            out[sid] = "missing"
        elif len(mine) > 1:
            out[sid] = "given twice"
        else:
            out[sid] = check_shot(mine[0], sid)
    return out


def describe_all(client, model: str, shots: list[Shot], merged: Merged, info: VideoInfo,
                 run_dir: Path) -> tuple[list[ShotResult], list[CallLog]]:
    asked = [s for s in shots if s.frames]
    content = []
    for s in asked:
        content.append(text_block(f"Shot {s.id} ({len(s.frames)} frames):"))
        content += [image_block(frame_path(run_dir, f)) for f in s.frames]
    content.append(text_block("What is said and heard per shot:\n\n" +
                              "\n\n".join(shot_text(s, merged) for s in asked)))
    system = (PROMPTS / "all_shots.md").read_text()
    best: dict[int, object] = {}
    reasons: dict[int, str | None] = {s.id: "not answered" for s in asked}
    attempts: dict[int, int] = {s.id: 0 for s in asked}
    logs, raw = [], []
    for attempt in (1, 2):
        todo = [sid for sid in reasons if reasons[sid] is not None]
        if not todo:
            break
        c = content
        if attempt == 2:
            c = content + [text_block("Your last answer was rejected for: " + ", ".join(
                f"shot {sid} ({reasons[sid]})" for sid in todo) + ". Give the form for every shot again.")]
        form, log, why = ask(client, model, system, c, AllShotsForm, "describe_all", attempt)
        logs.append(log)
        for sid in todo:
            attempts[sid] = attempt
        if form is None:
            for sid in todo:
                reasons[sid] = why
            continue
        raw.append(form)
        checks = check_all(form, [s.id for s in asked])
        for sid in todo:
            reasons[sid] = checks[sid]
            if checks[sid] is None:
                best[sid] = next(d for d in form.shots if d.shot_id == sid)
    results = []
    for s in shots:
        base = dict(shot_id=s.id, start_frame=s.start_frame, end_frame=s.end_frame, frames=s.frames)
        if not s.frames:
            r = ShotResult(**base, status="failed", attempts=0,
                           failure="no frame was sampled for this shot")
        elif s.id in best:
            r = ShotResult(**base, description=best[s.id], status="ok", attempts=attempts[s.id])
        else:
            r = ShotResult(**base, status="failed", attempts=attempts[s.id], failure=reasons[s.id])
        save_json(run_dir, f"shots/shot-{s.id}.json", r)
        results.append(r)
    save_json(run_dir, "shots/all.json", raw)
    return results, logs
