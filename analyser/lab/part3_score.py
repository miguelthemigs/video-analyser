"""Score Part 3 (ours vs Gemini) on the four criteria and decide each with the usual rule."""

import json
from pathlib import Path

from analyser.forms import VideoInfo
from analyser.lab.decide import decide
from analyser.lab.four import four, from_gemini, from_timeline
from analyser.lab.part3_run import BUILT, REAL, RUNS
from analyser.lab.truth import load_truth


def main():
    rows = []
    for testset, clip in BUILT + REAL:
        truth = load_truth(testset / f"{clip}.json")
        od, gd = RUNS / "ours" / clip, RUNS / "gemini" / clip
        if not (od / "timeline.json").exists() or not (gd / "call.json").exists():
            print("missing", clip)
            continue
        info = VideoInfo(**json.loads((od / "prepare.json").read_text()))
        assert info.frames == truth.frames, (clip, info.frames, truth.frames)
        ours = four(from_timeline(json.loads((od / "timeline.json").read_text())), truth)
        if (gd / "answer.json").exists():
            gem = four(from_gemini(json.loads((gd / "answer.json").read_text()),
                                   json.loads((gd / "call.json").read_text()), info), truth)
        else:  # no usable answer counts as zero on every criterion
            call = json.loads((gd / "call.json").read_text())
            gem = {"system": "gemini", "clip": clip, "completeness": 0, "temporal": 0, "editing": 0,
                   "understanding": 0, "cost_usd": call["cost_usd"], "seconds": call["seconds"], "failed": True}
        rows.append({"clip": clip, "real": testset.name == "real-testset", "ours": ours, "gemini": gem})
    built = [r for r in rows if not r["real"]]
    verdicts = {}
    for crit in ("completeness", "temporal", "editing", "understanding"):
        pairs = [(r["ours"][crit], r["gemini"][crit]) for r in built
                 if r["ours"].get(crit) is not None and r["gemini"].get(crit) is not None]
        v = decide("ours", "Gemini", [a for a, _ in pairs], [b for _, b in pairs], crit,
                   max_time_ratio=None).dict()
        v["mean_ours"] = round(sum(a for a, _ in pairs) / len(pairs), 4)
        v["mean_gemini"] = round(sum(b for _, b in pairs) / len(pairs), 4)
        # per criterion the verdict is who is clearly better; price is reported separately
        v["verdict"] = {"ours": "ours better", "Gemini": "Gemini better", None: "no clear difference"}[v["clearly_better"]]
        verdicts[crit] = v
    # the point system on cuts (all clips): +1 for a real cut only one system found, -1 per invented cut
    pts = {"ours_only": 0, "gemini_only": 0, "both": 0, "neither": 0, "extra_ours": 0, "extra_gemini": 0}
    for r in rows:
        o, g = r["ours"]["cuts"], r["gemini"].get("cuts")
        if not g:
            continue
        truth = load_truth(next(t for t, c in BUILT + REAL if c == r["clip"]) / f"{r['clip']}.json")
        fo, fg = set(truth.cuts) - set(o["missed"]), set(truth.cuts) - set(g["missed"])
        for c in truth.cuts:
            k = ("both" if c in fo and c in fg else "ours_only" if c in fo else "gemini_only" if c in fg else "neither")
            pts[k] += 1
        pts["extra_ours"] += len(o["extra"])
        pts["extra_gemini"] += len(g["extra"])
    pts["points_ours"] = pts["ours_only"] - pts["extra_ours"]
    pts["points_gemini"] = pts["gemini_only"] - pts["extra_gemini"]
    cost = {s: round(sum(r[s]["cost_usd"] for r in rows), 3) for s in ("ours", "gemini")}
    secs = {s: round(sum(r[s]["seconds"] for r in rows) / len(rows), 1) for s in ("ours", "gemini")}
    out = {"verdicts": verdicts, "points": pts, "cost_total": cost, "seconds_per_clip": secs, "rows": rows}
    Path("docs/reports/data/part3.json").write_text(json.dumps(out, indent=1))
    for c, v in verdicts.items():
        print(f"{c:<14} ours {v['mean_ours']*10:4.1f}  Gemini {v['mean_gemini']*10:4.1f}  wins {v['wins_x']}-{v['wins_y']} "
              f"ties {v['ties']} need {v['needed']}  -> {v['verdict']}")
    print("points", pts, "cost", cost, "s/clip", secs)
    for r in rows:
        if r["real"]:
            o, g = r["ours"], r["gemini"]
            print(r["clip"], "cuts ours", o["cuts"]["tp_t"], "/", o["cuts"]["truth"], "extra", len(o["cuts"]["extra"]),
                  "| gemini", (g.get("cuts") or {}).get("tp_t"), "found", (g.get("cuts") or {}).get("matched_w"),
                  "extra", len((g.get("cuts") or {}).get("extra", [])),
                  "| effects ours", (o.get("effects") or {}).get("found_overlap"), "gemini",
                  (g.get("effects") or {}).get("found_overlap"), "of", (o.get("effects") or {}).get("truth"))


if __name__ == "__main__":
    main()
