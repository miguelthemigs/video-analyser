"""va: the command line."""

import argparse
import sys
import time
from pathlib import Path

from analyser.forms import RunSettings
from analyser.runs import StepFailed, new_run_dir


def cmd_analyse(a) -> int:
    from analyser import graph

    settings = RunSettings(arch=a.arch, frame_rule=a.frames, shot_model=a.shot_model,
                           summary_model=a.summary_model)
    claude = None
    if not a.measure_only:
        from analyser.claude import make_client
        claude = make_client()
    run_dir = new_run_dir(Path(a.runs), Path(a.video), a.tag)
    t0 = time.time()
    try:
        out = graph.run(Path(a.video), run_dir, settings, claude=claude,
                        describe=not a.measure_only)
    except StepFailed as e:
        print(f"{e.step} failed: {e.reason}", file=sys.stderr)
        return 1
    for s in sorted(out["steps"], key=lambda s: s["started_s"] + s["seconds"]):
        print(f"  {s['started_s'] + s['seconds']:6.1f}s  {s['step']:<14} {s['seconds']:5.1f}s  {s['note']}")
    t = out["timeline"]
    print(f"{run_dir / 'timeline.json'}\n  cost ${t['run']['total_cost_usd']:.4f}  "
          f"time {time.time() - t0:.1f}s")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="va", description="Video analyser: video in, timeline.json out")
    sub = p.add_subparsers(dest="cmd", required=True)
    an = sub.add_parser("analyse", help="analyse one video (60 s at most)")
    an.add_argument("video")
    an.add_argument("--arch", choices=["a", "b"], default="a",
                    help="a: one call for all shots (default); b: one call per shot (quality mode)")
    an.add_argument("--frames", choices=["first-middle-last", "one-per-second", "every-frame"],
                    default="first-middle-last")
    an.add_argument("--shot-model", default="claude-sonnet-5-5")
    an.add_argument("--summary-model", default="claude-opus-5-5")
    an.add_argument("--measure-only", action="store_true", help="Part 1: no Claude")
    an.add_argument("--runs", default="runs")
    an.add_argument("--tag", default="")
    an.set_defaults(fn=cmd_analyse)
    sv = sub.add_parser("serve", help="the backend and the screens, on http://127.0.0.1:8765")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--runs", default="runs")
    sv.set_defaults(fn=lambda a: __import__("analyser.server", fromlist=["main"]).main(
        port=a.port, runs=a.runs))
    lab = sub.add_parser("lab",help="the lab: checks that the grading rules were kept")
    lab_sub = lab.add_subparsers(dest="lab_cmd", required=True)
    au = lab_sub.add_parser("audit", help="truth unchanged, expectations committed first, cost")
    au.set_defaults(fn=lambda a: __import__("analyser.lab.audit", fromlist=["main"]).main())
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
