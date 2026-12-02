"""Decide A vs B and Sonnet vs Opus on all 18 clips (first run + hard), as committed."""

import json
from pathlib import Path

from analyser.lab.decide import DELTA
from analyser.lab.part2_decide import verdict


def by_variant(*paths):
    by = {}
    for p in paths:
        for r in json.loads(Path(p).read_text()):
            by.setdefault(r["variant"], {})[r["clip"]] = r
    return by


def main():
    first = "docs/reports/data/part2-scores.json"
    hard = "docs/reports/data/part2-hard-scores.json"
    out = {}
    for name, paths in (("pooled_18", (first, hard)), ("hard_9", (hard,))):
        by = by_variant(*paths)
        out[name] = {
            "A_vs_B": verdict(by, "B", "A", "B (one call per shot)", "A (one call)", DELTA,
                              default="B (one call per shot)"),
            "sonnet_vs_opus": verdict(by, "B", "B-sonnet", "Opus", "Sonnet", DELTA, default="Opus"),
        }
        for k, v in out[name].items():
            print(f"{name:<10} {k:<15} {v['wins_x']}-{v['wins_y']} ties {v['ties']} need {v['needed']} "
                  f"mean_d {v['mean_d']} ci {v['ci95']} cost {v['cost_x']} vs {v['cost_y']} "
                  f"-> {v['winner']}: {v['reason']}")
    Path("docs/reports/data/part2-rerun-decisions.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
