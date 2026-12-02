"""describe_shot (architecture B): one Claude call per shot, checked in code, one retry."""

from pathlib import Path

from analyser.claude import ask, image_block, text_block
from analyser.forms import CallLog, Merged, Shot, ShotDescription, ShotResult, VideoInfo
from analyser.runs import save_json

PROMPTS = Path(__file__).parent.parent / "prompts"


def check_shot(desc: ShotDescription, expected_id: int) -> str | None:
    if desc.shot_id != expected_id:
        return f"shot_id is {desc.shot_id}, expected {expected_id}"
    for field in ("location", "subjects", "action"):
        if not getattr(desc, field).strip():
            return f"empty {field}"
    return None


def shot_text(shot: Shot, merged: Merged) -> str:
    words = " ".join(merged.transcript[i].text for i in shot.words) or "(nothing)"
    sounds = sorted({merged.sounds[i].label for i in shot.sounds}) or ["(none detected)"]
    return f"Shot {shot.id}.\nWords spoken in this shot: {words}\nSounds: {', '.join(sounds)}"


def frame_path(run_dir: Path, f: int) -> Path:
    return Path(run_dir) / "frames" / f"f-{f:05d}.jpg"


def describe_shot(client, model: str, shot: Shot, merged: Merged, info: VideoInfo,
                  run_dir: Path) -> tuple[ShotResult, list[CallLog]]:
    base = dict(shot_id=shot.id, start_frame=shot.start_frame, end_frame=shot.end_frame,
                frames=shot.frames)
    if not shot.frames:
        r = ShotResult(**base, status="failed", attempts=0,
                       failure="no frame was sampled for this shot")
        save_json(run_dir, f"shots/shot-{shot.id}.json", r)
        return r, []
    system = (PROMPTS / "shot.md").read_text()
    content = [image_block(frame_path(run_dir, f)) for f in shot.frames]
    content.append(text_block(shot_text(shot, merged)))
    logs, reason = [], None
    for attempt in (1, 2):
        c = content if attempt == 1 else content + [
            text_block(f"Your last answer was rejected: {reason}.")]
        desc, log, reason = ask(client, model, system, c, ShotDescription, f"describe_shot:{shot.id}",
                                attempt)
        logs.append(log)
        if desc is not None:
            reason = check_shot(desc, shot.id)
            if reason is None:
                r = ShotResult(**base, description=desc, status="ok", attempts=attempt)
                save_json(run_dir, f"shots/shot-{shot.id}.json", r)
                return r, logs
    r = ShotResult(**base, status="failed", attempts=2, failure=reason)
    save_json(run_dir, f"shots/shot-{shot.id}.json", r)
    return r, logs
