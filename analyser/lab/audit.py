"""The audit: checks, in code, that the grading rules were kept. Anyone can re-run it (`va lab audit`).

1. Truth unchanged: the truth files hash to the value committed in labels/testset-manifest.json.
2. Expectation first: every run (or result file) is younger than the git commit that added its
   expectation to docs/reports/expectations.md.
3. Budget: the Claude cost logged by every run, summed.
"""

import json
import subprocess
from datetime import datetime
from pathlib import Path

from analyser.lab.truth import truth_hash

EXPECTATIONS = "docs/reports/expectations.md"
# heading in expectations.md -> what it governs: run folders (run.json "started") or result files
CHECKS = [
    ("## Part 1: Measure (committed before any Part 1 run)", "runs", "runs/part1/*/run.json"),
    ("## Part 2: Describe (committed before any Claude call)", "runs", "runs/part2/*/*/run.json"),
    ("## Part 2 re-run on harder clips (committed before any of its runs)", "runs",
     "runs/part2-hard/*/*/run.json"),
    ("### Addendum: A with Sonnet (committed before its runs)", "runs",
     "runs/part2-asonnet/*/*/run.json"),
    ("## Part 1 re-scored with the fixes (committed before re-scoring)", "file",
     "docs/reports/data/part1-rescore.json"),
    ("## TransNetV2 vs scdet (committed before the full run)", "file",
     "docs/reports/data/transnet.json"),
    ("## Mistral Multimodal Embed proof of concept (committed before any embedding run)", "file",
     "docs/reports/data/embed-poc.json"),
    ("## Part 3: our analyser vs Gemini, and real labelled videos (committed before any Part 3 run)",
     "runs", "runs/part3/ours/*/run.json"),
    ("## Part 3: our analyser vs Gemini, and real labelled videos (committed before any Part 3 run)",
     "file", "runs/part3/gemini/*/call.json"),
]
HASHES = [("clips/testset", "truth_hash_part2"), ("clips/testset-hard", "truth_hash_hard")]


def commit_time(heading: str) -> datetime | None:
    """Time of the first commit whose diff added this heading to the expectations file."""
    out = subprocess.run(["git", "log", "--reverse", "--format=%ct", "-S", heading, "--",
                          EXPECTATIONS], capture_output=True, text=True).stdout.split()
    return datetime.fromtimestamp(int(out[0])) if out else None


def audit(root: Path = Path(".")) -> dict:
    report = {"truth": [], "expectation_first": [], "claude_cost_usd": 0.0, "ok": True}
    manifest = json.loads((root / "labels/testset-manifest.json").read_text())
    for folder, key in HASHES:
        files = sorted((root / folder).glob("*.json"))
        now = truth_hash(files) if files else None
        ok = now == manifest.get(key)
        report["truth"].append({"folder": folder, "committed": manifest.get(key), "now": now, "ok": ok})
        report["ok"] &= ok
    for heading, kind, pattern in CHECKS:
        t0 = commit_time(heading)
        items = sorted(root.glob(pattern))
        if kind == "runs":
            starts = [datetime.fromisoformat(json.loads(p.read_text())["started"]) for p in items
                      if json.loads(p.read_text()).get("started")]
        else:
            starts = [datetime.fromtimestamp(p.stat().st_mtime) for p in items]
        early = [s for s in starts if t0 is None or s < t0.replace(microsecond=0)]
        ok = t0 is not None and bool(starts) and not early
        report["expectation_first"].append({
            "expectation": heading.lstrip("# "), "committed": t0.isoformat() if t0 else None,
            "checked": len(starts), "first_run": min(starts).isoformat() if starts else None,
            "before_commit": len(early), "ok": ok})
        report["ok"] &= ok
    for p in [*root.glob("runs/part2*/*/*/run.json"), *root.glob("runs/part3/ours/*/run.json")]:
        report["claude_cost_usd"] += json.loads(p.read_text()).get("total_cost_usd") or 0
    report["claude_cost_usd"] = round(report["claude_cost_usd"], 2)
    report["gemini_cost_usd"] = round(sum(json.loads(p.read_text())["cost_usd"] for p in root.glob("runs/part3/gemini/*/call.json")), 2)
    return report


def main() -> int:
    r = audit()
    for t in r["truth"]:
        print(f"truth   {t['folder']:<22} {'OK ' if t['ok'] else 'FAIL'} hash {t['now']} (committed {t['committed']})")
    for e in r["expectation_first"]:
        print(f"{'OK  ' if e['ok'] else 'FAIL'} {e['expectation'][:62]:<62} committed {e['committed']}  "
              f"first {e['first_run']}  ({e['checked']} checked, {e['before_commit']} before)")
    print(f"Claude cost logged by all runs: ${r['claude_cost_usd']:.2f}; Gemini: ${r['gemini_cost_usd']:.2f}")
    print("AUDIT", "PASSED" if r["ok"] else "FAILED")
    return 0 if r["ok"] else 1
