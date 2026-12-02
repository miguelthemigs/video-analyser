"""summary: Claude writes the summary from text only (shot forms, transcript, sounds)."""

from pathlib import Path
from typing import Literal

from analyser.claude import ask, text_block
from analyser.forms import CallLog, Merged, ShotResult, SummaryForm, VideoInfo
from analyser.runs import save_json
from analyser.steps.describe_shot import PROMPTS


def check_summary(form: SummaryForm, shot_ids: set[int]) -> str | None:
    if not form.summary.strip():
        return "empty summary"
    used = form.structure.beginning + form.structure.middle + form.structure.end
    used += [i for loc in form.locations for i in loc.shot_ids]
    unknown = sorted({i for i in used if i not in shot_ids})
    if unknown:
        return f"unknown shot ids {unknown}"
    return None


def summary_text(merged: Merged, described: list[ShotResult]) -> str:
    lines = ["Shots:"]
    for r in sorted(described, key=lambda r: r.shot_id):
        if r.status == "ok" and r.description:
            d = r.description
            lines.append(f"shot {r.shot_id}: location: {d.location}; subjects: {d.subjects}; "
                         f"action: {d.action}; framing: {d.framing}; text on screen: "
                         f"{d.text_on_screen or 'none'}; speaker: {d.speaker}")
        else:
            lines.append(f"shot {r.shot_id}: description failed")
    words = " ".join(w.text for w in merged.transcript) or "(nothing)"
    sounds = sorted({s.label for s in merged.sounds}) or ["(none detected)"]
    lines += ["", f"What is said: {words}", f"Sounds: {', '.join(sounds)}"]
    return "\n".join(lines)


def summarise(client, model: str, merged: Merged, described: list[ShotResult], info: VideoInfo,
              run_dir: Path) -> tuple[SummaryForm | None, Literal["ok", "failed"], list[CallLog]]:
    system = (PROMPTS / "summary.md").read_text()
    content = [text_block(summary_text(merged, described))]
    ids = {s.id for s in merged.shots}
    logs, reason = [], None
    for attempt in (1, 2):
        c = content if attempt == 1 else content + [
            text_block(f"Your last answer was rejected: {reason}.")]
        form, log, reason = ask(client, model, system, c, SummaryForm, "summary", attempt)
        logs.append(log)
        if form is not None:
            reason = check_summary(form, ids)
            if reason is None:
                save_json(run_dir, "summary.json", {"status": "ok", "summary": form})
                return form, "ok", logs
    save_json(run_dir, "summary.json", {"status": "failed", "reason": reason})
    return None, "failed", logs
