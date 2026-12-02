"""A + Sonnet on the first-run clips, then the hard clips, inside what is left of the budget."""

import json
from pathlib import Path

from analyser.lab.part2 import OverBudget, run_variant, spent

RUNS, BUDGET = Path("runs/part2-asonnet"), 1.30
PLAN = [(Path("clips/testset"), f"{k}-{s:02d}") for k in ("podcast", "action", "animation") for s in range(3)]
PLAN += [(Path("clips/testset-hard"), f"{k}-{s}") for k in ("podcast", "action", "animation") for s in (10, 11, 12)]
rows = []
for testset, clip in PLAN:
    try:
        s = run_variant(testset, RUNS, clip, "A-sonnet", BUDGET)
    except OverBudget as e:
        print(f"SKIP {clip}: {e}", flush=True)
        continue
    rows.append(s)
    print(f"A-sonnet {clip:<13} D {s['d']:.3f} ok {s['ok']}/{s['shots']} ${s['cost_usd']:.3f} total ${spent(RUNS):.2f}", flush=True)
Path("docs/reports/data/part2-asonnet-scores.json").write_text(json.dumps(rows, indent=1))
