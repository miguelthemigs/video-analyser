"""Apply the decision rule to the Part 2 scores (grading §5), in the committed order."""

import json
from pathlib import Path

from analyser.lab.decide import DELTA, decide

FAST = ["action-00", "action-01"]


def load(path=Path("docs/reports/data/part2-scores.json")):
    rows = json.loads(path.read_text())
    by = {}
    for r in rows:
        by.setdefault(r["variant"], {})[r["clip"]] = r
    return by


def pair(by, x, y, clips=None):
    clips = [c for c in (clips or sorted(by.get(x, {}))) if c in by.get(x, {}) and c in by.get(y, {})]
    X = [by[x][c] for c in clips]
    Y = [by[y][c] for c in clips]
    return clips, X, Y


GUARD = {"cost_per_60s": 0.70, "time_per_60s": 180.0, "shot_failure_rate": 0.05}


def guard(rows) -> list[str]:
    """Grading §2.5 guard rails (NFR-4 and failures). Clips are 20 s, so per 60 s = x 3."""
    import statistics as st
    out = []
    c60 = st.median(r["cost_usd"] * 3 for r in rows)
    t60 = st.median(r["seconds"] * 3 for r in rows)
    fr = sum(r["failed"] for r in rows) / max(1, sum(r["shots"] for r in rows))
    if c60 > GUARD["cost_per_60s"]:
        out.append(f"costs ${c60:.2f} per 60 s (limit $0.70)")
    if t60 > GUARD["time_per_60s"]:
        out.append(f"takes {t60:.0f} s per 60 s (limit 180 s)")
    if fr > GUARD["shot_failure_rate"]:
        out.append(f"fails {fr:.1%} of shots (limit 5%)")
    return out


def verdict(by, x, y, name_x, name_y, delta, clips=None, default=None):
    clips, X, Y = pair(by, x, y, clips)
    v = decide(name_x, name_y, [r["d"] for r in X], [r["d"] for r in Y], "description score D",
               cost_x=[r["cost_usd"] for r in X], cost_y=[r["cost_usd"] for r in Y],
               time_x=[r["seconds"] for r in X], time_y=[r["seconds"] for r in Y],
               default=default, delta=delta).dict()
    gx, gy = guard(X), guard(Y)
    v["guard_x"], v["guard_y"] = gx, gy
    if gx and not gy:
        v["winner"], v["reason"] = name_y, f"{name_x} is out: it {'; '.join(gx)}"
    elif gy and not gx:
        v["winner"], v["reason"] = name_x, f"{name_y} is out: it {'; '.join(gy)}"
    elif gx and gy:
        v["reason"] += f"; both break a guard rail ({name_x}: {'; '.join(gx)}; {name_y}: {'; '.join(gy)})"
    v["per_clip"] = [{"clip": c, "x": a["d"], "y": b["d"], "d": round(a["d"] - b["d"], 4)}
                     for c, a, b in zip(clips, X, Y)]
    v["failed_x"] = sum(r["failed"] for r in X)
    v["failed_y"] = sum(r["failed"] for r in Y)
    v["shots_x"] = sum(r["shots"] for r in X)
    v["shots_y"] = sum(r["shots"] for r in Y)
    v["no_frame_x"] = sum(r["no_frame"] for r in X)
    v["no_frame_y"] = sum(r["no_frame"] for r in Y)
    v["images_x"] = sum(r["images"] for r in X)
    v["images_y"] = sum(r["images"] for r in Y)
    v["cost_total_x"] = round(sum(r["cost_usd"] for r in X), 3)
    v["cost_total_y"] = round(sum(r["cost_usd"] for r in Y), 3)
    for side, rows in (("x", X), ("y", Y)):
        for k in ("speaker", "framing"):
            right = sum(r[f"{k}_right"] for r in rows)
            scored = sum(r[f"{k}_scored"] for r in rows)
            v[f"{k}_{side}"] = f"{right}/{scored}"
        v[f"text_{side}"] = f"{sum(r['text_found'] for r in rows)}/{sum(r['text_total'] for r in rows)}"
        v[f"probes_{side}"] = f"{sum(r['probes_passed'] for r in rows)}/{sum(r['probes_total'] for r in rows)}"
        th = [r["thinning"] for r in rows if r["thinning"] is not None and "action" in r["clip"]]
        v[f"thinning_action_{side}"] = round(sum(th) / len(th), 3) if th else None
    return v


def main():
    by = load()
    out = {}
    # N: the noise floor
    clips, B, B2 = pair(by, "B", "B-again")
    diffs = sorted(abs(a["d"] - b["d"]) for a, b in zip(B, B2))
    over = sum(x >= DELTA for x in diffs)
    delta = DELTA
    if diffs and over > len(diffs) / 4:
        delta = round(diffs[int(0.75 * (len(diffs) - 1))], 4)
    out["noise"] = {"clips": len(diffs), "abs_d": diffs, "at_or_over_delta": over, "delta": delta,
                    "agreement_speaker": None}
    # 2.1 architecture, 2.2 frame rule, 2.2b every frame, 2.3 shot model
    out["A_vs_B"] = verdict(by, "B", "A", "B (one call per shot)", "A (one call)", delta,
                            default="B (one call per shot)")
    out["fps_vs_fml"] = verdict(by, "B", "B-1fps", "first-middle-last", "1 fps", delta,
                                default="first-middle-last")
    out["every_vs_fml"] = verdict(by, "B-every", "B", "every frame", "first-middle-last", delta,
                                  clips=FAST, default="first-middle-last")
    s = verdict(by, "B", "B-sonnet", "Opus", "Sonnet", delta, default="Opus")
    fo = s["failed_x"] / max(1, s["shots_x"])
    fs = s["failed_y"] / max(1, s["shots_y"])
    s["failure_guard"] = {"opus": round(fo, 4), "sonnet": round(fs, 4), "holds": fs <= fo + 0.02}
    if s["winner"] == "Sonnet" and not s["failure_guard"]["holds"]:
        s["winner"], s["reason"] = "Opus", s["reason"] + "; but Sonnet fails > 2 points more often"
    out["sonnet_vs_opus"] = s
    Path("docs/reports/data/part2-decisions.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        if k != "noise":
            print(f"{k:<15} winner: {v['winner']:<24} {v['reason']}")
    print("noise", out["noise"])


if __name__ == "__main__":
    main()
