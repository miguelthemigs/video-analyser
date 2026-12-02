"""Part 3 runs: our analyser (new default) and Gemini on the same clips, each within its cap."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from analyser import graph
from analyser.claude import make_client
from analyser.forms import RunSettings
from analyser.lab.gemini import client as gclient, run_gemini

RUNS = Path("runs/part3")
CAP_CLAUDE, CAP_GEMINI = 3.0, 5.0
BUILT = [(Path("clips/testset"), f"{k}-{s:02d}") for k in ("podcast", "action", "animation") for s in range(3)]
BUILT += [(Path("clips/testset-hard"), f"{k}-{s}") for k in ("podcast", "action", "animation") for s in (10, 11, 12)]
REAL = [(Path("clips/real-testset"), c) for c in ("pe-01-60000", "pe-02-20000", "pt-9253", "pt-8241")]


def spent(kind: str) -> float:
    if kind == "ours":
        return sum(json.loads(p.read_text()).get("total_cost_usd") or 0 for p in RUNS.glob("ours/*/run.json"))
    return sum(json.loads(p.read_text())["cost_usd"] for p in RUNS.glob("gemini/*/call.json"))


def ours(testset: Path, clip: str, describe: bool):
    d = RUNS / "ours" / clip
    if (d / "timeline.json").exists():
        return
    if describe and spent("ours") >= CAP_CLAUDE:
        print("SKIP ours", clip, "cap"); return
    d.mkdir(parents=True, exist_ok=True)
    graph.run(testset / f"{clip}.mp4", d, RunSettings(), claude=make_client() if describe else None,
              describe=describe)
    print("ours  ", clip, f"total ${spent('ours'):.2f}", flush=True)


def gemini(testset: Path, clip: str):
    d = RUNS / "gemini" / clip
    if (d / "answer.json").exists() or (d / "call.json").exists():
        return
    if spent("gemini") >= CAP_GEMINI:
        print("SKIP gemini", clip, "cap"); return
    _, log, why = run_gemini(gclient(), testset / f"{clip}.mp4", d)
    print("gemini", clip, f"${log.cost_usd:.3f} {log.seconds:.0f}s", why or "", f"total ${spent('gemini'):.2f}", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:  # Gemini calls take ~1 min each; 4 at a time
        gjobs = [pool.submit(gemini, t, c) for t, c in BUILT + REAL]
        for t, c in BUILT:
            ours(t, c, describe=True)
        for t, c in REAL:
            ours(t, c, describe=False)
        for j in gjobs:
            j.result()
    print(f"spent: ours ${spent('ours'):.2f}, gemini ${spent('gemini'):.2f}")
