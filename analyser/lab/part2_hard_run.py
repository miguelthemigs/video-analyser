"""The Part 2 re-run on the harder clips (B, A, Sonnet), within what is left of the budget."""

import json
from pathlib import Path

from analyser.lab.part2 import OverBudget, run_variant, spent

TESTSET, RUNS, BUDGET = Path("clips/testset-hard"), Path("runs/part2-hard"), 4.90
CLIPS = [f"{k}-{s}" for k in ("podcast", "action", "animation") for s in (10, 11, 12)]

rows = []
for variant in ("B", "A", "B-sonnet"):
    for clip in CLIPS:
        try:
            s = run_variant(TESTSET, RUNS, clip, variant, BUDGET)
        except OverBudget as e:
            print(f"SKIP {variant} {clip}: {e}", flush=True)
            continue
        rows.append(s)
        print(f"{variant:<9} {clip:<13} D {s['d']:.3f} ok {s['ok']}/{s['shots']} probes "
              f"{s['probes_passed']}/{s['probes_total']} ${s['cost_usd']:.3f} total ${spent(RUNS):.2f}",
              flush=True)
Path("docs/reports/data/part2-hard-scores.json").write_text(json.dumps(rows, indent=1))
print(f"spent ${spent(RUNS):.2f}")
