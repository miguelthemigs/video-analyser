"""Run every Part 2 variant on the Part 2 clips, within the budget, then decide (grading §5)."""

import json
import sys
from pathlib import Path

from analyser.lab.decide import DELTA, decide
from analyser.lab.part2 import OverBudget, run_variant, spent

TESTSET, RUNS, BUDGET = Path("clips/testset"), Path("runs/part2"), 14.5
CLIPS = [f"{k}-{s:02d}" for k in ("podcast", "action", "animation") for s in range(3)]
FAST = ["action-00", "action-01"]
PLAN = [("B", CLIPS), ("B-again", CLIPS), ("A", CLIPS), ("B-1fps", CLIPS), ("B-sonnet", CLIPS),
        ("B-every", FAST)]


def main():
    scores = {}
    for variant, clips in PLAN:
        for clip in clips:
            try:
                s = run_variant(TESTSET, RUNS, clip, variant, BUDGET)
            except OverBudget as e:
                print(f"SKIP {variant} {clip}: {e}", flush=True)
                continue
            scores[(variant, clip)] = s
            print(f"{variant:<9} {clip:<13} D {s['d']:.3f} ok {s['ok']}/{s['shots']} "
                  f"img {s['images']:4d} ${s['cost_usd']:.3f} {s['seconds']:.0f}s  "
                  f"total ${spent(RUNS):.2f}", flush=True)
    Path("docs/reports/data").mkdir(parents=True, exist_ok=True)
    rows = [v for v in scores.values()]
    Path("docs/reports/data/part2-scores.json").write_text(json.dumps(rows, indent=1))
    print(f"spent ${spent(RUNS):.2f}")


if __name__ == "__main__":
    sys.exit(main())
