"""Re-score Part 1 with scorer v2 and the tuned sound threshold (sounds step re-run, local)."""

import json
import statistics as st
from pathlib import Path

from analyser.forms import VideoInfo
from analyser.lab.score import TOL, score_ranges, score_words
from analyser.lab.truth import load_truth
from analyser.steps.sounds import tag_sounds

out = []
for tj in sorted(Path("clips/testset").glob("*.json")):
    tr = load_truth(tj)
    rd = Path("runs/part1") / tr.clip
    info = VideoInfo(**json.loads((rd / "prepare.json").read_text()))
    tl = json.loads((rd / "timeline.json").read_text())
    r = {"clip": tr.clip, "kind": tr.kind}
    found = [(w["text"], w["start_frame"]) for w in tl["transcript"]]
    tol = TOL["word_tts"] if tr.source == "construction" else TOL["word"]
    if tr.words or tr.no_speech:
        r["words_v1"] = score_words(found, tr, tol, v2=False).model_dump()
        r["words_v2"] = score_words(found, tr, tol, v2=True).model_dump()
    if any(x.kind == "effect" and x.note != "no speech" for x in tr.ranges):
        tags = tag_sounds(rd, info)
        f = [("effect", t.start_frame, t.end_frame) for t in tags if t.kind == "effect"]
        r["effects_v2"] = score_ranges(f, tr.ranges, "effect", round(info.fps)).model_dump()
        r["effect_tags_v2"] = [(t.label, t.start_frame, t.end_frame) for t in tags if t.kind == "effect"]
    out.append(r)
Path("docs/reports/data/part1-rescore.json").write_text(json.dumps(out, indent=1))

def show(kind_filter, label):
    rs = [r for r in out if kind_filter(r) and "words_v2" in r and r["words_v2"]["wer"] is not None]
    for v in ("words_v1", "words_v2"):
        print(f"{label:<22} {v}: WER {st.mean(r[v]['wer'] for r in rs):.3f}  invented/min "
              f"{st.mean(r[v]['invented_per_min'] or 0 for r in rs):.2f}  on time "
              f"{st.mean(r[v]['share_start_within_t'] or 0 for r in rs):.2f}  ({len(rs)} clips)")
show(lambda r: r["clip"] == "gate-words", "word gate")
show(lambda r: r["kind"] in ("action", "animation") or r["clip"] == "gate-speech-over-music", "computer voice (all)")
show(lambda r: r["kind"] == "podcast", "AMI meeting")
eff = [r["effects_v2"] for r in out if "effects_v2" in r]
print("effects found", sum(e["found_overlap"] for e in eff), "of", sum(e["truth"] for e in eff),
      "| tags", sum(e["found"] for e in eff))
for r in out:
    if r["clip"] == "gate-words": print("gate-words found vs truth:", r["words_v2"])
