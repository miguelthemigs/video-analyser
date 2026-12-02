"""Part 3 scoring: both systems become one shape, then the same code scores the four criteria of
Research v2 (completeness, temporal accuracy, editing usefulness, understanding)."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from analyser.clock import to_frame
from analyser.forms import ShotDescription, ShotResult, VideoInfo
from analyser.lab.score import TOL, best_shot, norm, score_descriptions, score_events, score_ranges, score_words
from analyser.lab.truth import Truth


@dataclass
class Scoreable:
    system: str
    frames: int
    cuts: list[int]
    words: list[tuple[str, int]]
    shots: list[ShotResult]
    ranges: list[tuple[str, int, int]]
    summary: str
    invalid: int = 0
    total: int = 0
    cost: float = 0.0
    seconds: float = 0.0
    calls: list = field(default_factory=list)


def from_timeline(tl: dict) -> Scoreable:
    shots = [ShotResult(**s) for s in tl["shots"]]
    ranges = [("effect", s["start_frame"], s["end_frame"]) for s in tl["audio"]["effects"] + tl["audio"]["music"]]
    words = [(w["text"], w["start_frame"]) for w in tl["transcript"]]
    return Scoreable("ours", tl["video"]["frames"], [s.start_frame for s in shots[1:]], words, shots, ranges,
                     (tl.get("summary") or {}).get("summary", "") or "", 0, len(shots) + len(words) + len(ranges),
                     tl["run"]["total_cost_usd"], tl["run"]["total_seconds"], tl["run"]["calls"])


def from_gemini(ans: dict, call: dict, info: VideoInfo) -> Scoreable:
    """Seconds become frames by code. An item with end <= start or outside the video is left out
    and counted as invalid; nothing is repaired."""
    n, invalid, shots = info.frames, 0, []
    for i, s in enumerate(sorted(ans["shots"], key=lambda s: s["start_s"])):
        a, b = to_frame(s["start_s"], info), to_frame(s["end_s"], info)
        if not (0 <= a < b <= n + round(info.fps)):
            invalid += 1
            continue
        d = ShotDescription(shot_id=i + 1, **{k: s[k] for k in ("location", "subjects", "action", "framing",
                                                               "text_on_screen", "speaker")})
        shots.append(ShotResult(shot_id=i + 1, start_frame=a, end_frame=min(b, n), description=d,
                                status="ok", attempts=1))
    words = []
    for w in ans.get("words", []):
        f = to_frame(w["start_s"], info)
        if 0 <= f < n:
            words.append((w["text"], f))
        else:
            invalid += 1
    ranges = []
    for s in ans.get("sounds", []):
        a, b = to_frame(s["start_s"], info), to_frame(s["end_s"], info)
        if 0 <= a < b <= n + round(info.fps):
            ranges.append(("effect", a, min(b, n)))
        else:
            invalid += 1
    total = len(ans["shots"]) + len(ans.get("words", [])) + len(ans.get("sounds", []))
    return Scoreable("gemini", n, [s.start_frame for s in shots[1:]], words, shots, ranges, ans.get("summary", ""),
                     invalid, total, call["cost_usd"], call["seconds"], [call])


def tiles(s: Scoreable) -> bool:
    """Shots cover the video with no gap or overlap (1 frame of slack at each border)."""
    if not s.shots:
        return False
    sh = sorted(s.shots, key=lambda x: x.start_frame)
    if sh[0].start_frame > 1 or abs(sh[-1].end_frame - s.frames) > 1:
        return False
    return all(abs(a.end_frame - b.start_frame) <= 1 for a, b in zip(sh, sh[1:]))


def four(s: Scoreable, t: Truth) -> dict:
    W = round(t.fps_num / t.fps_den)
    wtol = TOL["word_tts"] if t.source == "construction" else TOL["word"]
    out = {"system": s.system, "clip": t.clip}
    cuts = score_events(s.cuts, t.cuts, TOL["cut"], W)
    out["cuts"] = cuts.model_dump()
    comp, temp, edit = [], [], []
    if t.cuts:
        comp.append(cuts.recall_w)
        if cuts.matched_w:
            temp.append(cuts.share_accurate)
    if t.words:
        ws = score_words(s.words, t, wtol)
        out["words"] = ws.model_dump()
        comp.append(ws.recall or 0)
        if ws.share_start_within_t is not None:
            temp.append(ws.share_start_within_t)
    eff = [r for r in t.ranges if r.kind == "effect" and r.note != "no speech"]
    if eff:
        rs = score_ranges(s.ranges, t.ranges, "effect", W)
        out["effects"] = rs.model_dump()
        comp.append(rs.recall_w or 0)
    if t.texts:
        found = 0
        for tt in t.texts:
            sh = best_shot(tt.start_frame, tt.end_frame, s.shots)
            have = set(norm(" ".join(sh.description.text_on_screen)).split()) if sh and sh.description else set()
            found += all(x in have for x in norm(tt.text).split())
        comp.append(found / len(t.texts))
    # editing usefulness: valid items, tiling, and editing questions answered by code
    edit.append(1 - s.invalid / s.total if s.total else 0.0)
    edit.append(1.0 if tiles(s) else 0.0)
    once = [w for w in t.words if w.start_frame is not None
            and sum(norm(x.text) == norm(w.text) for x in t.words) == 1 and len(norm(w.text)) > 3]
    if once:  # E1: on which frame does word X start?
        q = once[0]
        hits = [f for txt, f in s.words if norm(txt) == norm(q.text)]
        edit.append(1.0 if hits and abs(hits[0] - q.start_frame) <= wtol else 0.0)
    if t.texts:  # E2: first frame of the shot showing text Z
        q = t.texts[0]
        sh = [x for x in s.shots if x.description and norm(q.text) in norm(" ".join(x.description.text_on_screen))]
        edit.append(1.0 if sh and abs(sh[0].start_frame - q.start_frame) <= TOL["cut"] else 0.0)
    short = [(a, b) for a, b in zip([0, *t.cuts], [*t.cuts, t.frames]) if b - a < W]
    if short:  # E3: list the shots shorter than 1 s
        got = [(x.start_frame, x.end_frame) for x in s.shots if x.end_frame - x.start_frame < W]
        edit.append(sum(any(abs(a - c) <= 2 and abs(b - d) <= 2 for c, d in got) for a, b in short) / len(short))
    out["completeness"] = round(sum(comp) / len(comp), 4) if comp else None
    out["temporal"] = round(sum(temp) / len(temp), 4) if temp else None
    out["editing"] = round(sum(edit) / len(edit), 4)
    if t.shots or t.probes:
        tl = {"shots": [x.model_dump() for x in s.shots],
              "transcript": [{"text": w, "start_frame": f} for w, f in s.words],
              "summary": {"summary": s.summary}, "run": {"calls": [], "total_seconds": s.seconds}}
        out["understanding"] = score_descriptions(tl, t).d
    else:
        out["understanding"] = None
    out["cost_usd"], out["seconds"] = s.cost, s.seconds
    out["invalid"], out["items"] = s.invalid, s.total
    out["tiles"] = tiles(s)
    return out
