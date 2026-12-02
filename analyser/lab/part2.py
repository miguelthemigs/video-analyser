"""Comparison 2 (Part 2, paid): how Claude describes the shots. One thing changes per comparison."""

import json
from pathlib import Path

from analyser import graph
from analyser.claude import make_client
from analyser.forms import RunSettings
from analyser.lab.score import score_descriptions
from analyser.lab.truth import load_truth
from analyser.runs import save_json

OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"
_B = dict(arch="b", shot_model=OPUS, summary_model=OPUS)  # the baseline as it was run
VARIANTS = {
    "B": RunSettings(**_B),
    "B-again": RunSettings(**_B),
    "A": RunSettings(**_B | {"arch": "a"}),
    "B-1fps": RunSettings(**_B | {"frame_rule": "one-per-second"}),
    "B-every": RunSettings(**_B | {"frame_rule": "every-frame"}),
    "B-sonnet": RunSettings(**_B | {"shot_model": SONNET}),
    "A-sonnet": RunSettings(**_B | {"arch": "a", "shot_model": SONNET}),
}


class OverBudget(Exception):
    pass


def spent(runs: Path) -> float:
    return sum(json.loads(p.read_text()).get("total_cost_usd", 0) or 0
               for p in runs.glob("*/*/run.json"))


def run_variant(testset: Path, runs: Path, clip: str, variant: str, budget: float,
                client=None) -> dict:
    run_dir = runs / variant / clip
    if not (run_dir / "timeline.json").exists():
        if spent(runs) >= budget:
            raise OverBudget(f"spent ${spent(runs):.2f} of ${budget:.2f}")
        run_dir.mkdir(parents=True, exist_ok=True)
        graph.run(testset / f"{clip}.mp4", run_dir, VARIANTS[variant],
                  claude=client or make_client(), describe=True)
    tl = json.loads((run_dir / "timeline.json").read_text())
    score = score_descriptions(tl, load_truth(testset / f"{clip}.json")).__dict__
    score |= {"clip": clip, "variant": variant, "summary_status": tl["summary_status"]}
    save_json(run_dir, "describe-score.json", score)
    return score
