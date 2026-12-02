"""Figures for the Delivery 1 report, drawn from the saved results (no new runs)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
from analyser.lab.one_fps import unseen_shots  # noqa: E402
from analyser.steps.ffmpeg_measure import parse_scdet  # noqa: E402
from analyser.forms import VideoInfo  # noqa: E402

OUT = Path("docs/reports/figures")


def cut_strip(clip: str) -> str:
    truth = json.loads(Path(f"clips/testset/{clip}.json").read_text())
    score = json.loads(Path(f"runs/part1/{clip}/score.json").read_text())
    n = truth["frames"]
    cuts = truth["cuts"]
    ef_found = sorted(set(cuts) - set(score["cuts_ef"]["missed"]) | set(score["cuts_ef"]["extra"]))
    # 1 fps found = truth matched + extra; recompute from the run
    info = VideoInfo(**json.loads(Path(f"runs/part1/{clip}/prepare.json").read_text()))
    from analyser.lab.one_fps import one_fps_cuts
    fps1 = one_fps_cuts(Path(f"runs/part1/{clip}/video.mp4"), info)
    samples = list(range(0, n, 25))
    unseen = unseen_shots(cuts, n, samples)
    W, L, top = 720, 110, 14
    x = lambda f: L + (W - L - 10) * f / n  # noqa: E731
    rows = [("Truth (built)", cuts, "#111"), ("Every frame", ef_found, "#1f6fb2"),
            ("1 frame / s", fps1, "#c2410c")]
    s = [f'<svg viewBox="0 0 {W} 150" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Helvetica, Arial, sans-serif" font-size="11">']
    for a, b in unseen:
        s.append(f'<rect x="{x(a):.1f}" y="{top}" width="{max(1.5, x(b) - x(a)):.1f}" height="96" '
                 f'fill="#fde68a"/>')
    for i, (name, fr, col) in enumerate(rows):
        y = top + 8 + i * 32
        s.append(f'<text x="4" y="{y + 12}" fill="{col}" font-weight="bold">{name}</text>')
        s.append(f'<line x1="{L}" y1="{y + 8}" x2="{W - 10}" y2="{y + 8}" stroke="#ccc"/>')
        for f in fr:
            s.append(f'<line x1="{x(f):.1f}" y1="{y}" x2="{x(f):.1f}" y2="{y + 16}" stroke="{col}" stroke-width="2"/>')
    for f in samples:
        s.append(f'<circle cx="{x(f):.1f}" cy="{top + 104}" r="2" fill="#c2410c"/>')
    s.append(f'<text x="{L}" y="{top + 122}" fill="#555">orange dots: the frames 1 fps looks at · '
             f'yellow: shots it never sees · {n} frames ({n / 25:.1f} s)</text>')
    s.append("</svg>")
    return "".join(s)




def price_quality() -> str:
    import statistics as st
    rows = []
    for f in ("part2-scores.json", "part2-hard-scores.json", "part2-asonnet-scores.json"):
        rows += json.loads(Path(f"docs/reports/data/{f}").read_text())
    common = {r["clip"] for r in rows if r["variant"] == "A-sonnet"}
    secs = lambda r: 15.0 if r["clip"].endswith(("10", "11", "12")) else 20.0  # noqa: E731
    names = {"B": ("B + Opus (old default)", "#1f6fb2"), "A": ("A + Opus", "#7c3aed"),
             "B-sonnet": ("B + Sonnet", "#2f855a"), "A-sonnet": ("A + Sonnet (new default)", "#b45309"),
             "B-1fps": ("1 frame/s (out: 14% of shots failed)", "#9ca3af")}
    pts = []
    for v, (label, col) in names.items():
        rs = [r for r in rows if r["variant"] == v and (r["clip"] in common or v == "B-1fps")]
        pts.append((v, label, col, st.median(r["cost_usd"] / secs(r) * 60 for r in rs),
                    st.mean(r["d"] for r in rs)))
    W, H, L, B, T = 720, 300, 60, 40, 20
    x0, x1, y0, y1 = 0.0, 0.9, 0.90, 1.0
    X = lambda c: L + (W - L - 20) * (c - x0) / (x1 - x0)  # noqa: E731
    Y = lambda d: T + (H - T - B) * (1 - (d - y0) / (y1 - y0))  # noqa: E731
    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Helvetica, Arial, sans-serif" font-size="11">']
    s.append(f'<rect x="{X(0.70):.1f}" y="{T}" width="{X(x1) - X(0.70):.1f}" height="{H - T - B}" fill="#fee2e2"/>')
    s.append(f'<text x="{X(0.70) + 4:.1f}" y="{H - B - 8}" fill="#b91c1c">over the limit ($0.70 / min)</text>')
    s.append(f'<line x1="{L}" y1="{H - B}" x2="{W - 20}" y2="{H - B}" stroke="#333"/>')
    s.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H - B}" stroke="#333"/>')
    for c in (0.0, 0.2, 0.4, 0.6, 0.8):
        s.append(f'<text x="{X(c):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#555">${c:.1f}</text>')
    for d in (0.90, 0.95, 1.0):
        s.append(f'<text x="{L - 6}" y="{Y(d) + 4:.1f}" text-anchor="end" fill="#555">{d * 10:.1f}</text>')
        s.append(f'<line x1="{L}" y1="{Y(d):.1f}" x2="{W - 20}" y2="{Y(d):.1f}" stroke="#eee"/>')
    s.append(f'<text x="{(L + W) / 2}" y="{H - 6}" text-anchor="middle" fill="#333">Claude cost per minute of video (median)</text>')
    s.append(f'<text x="14" y="{(T + H - B) / 2}" fill="#333" transform="rotate(-90 14 {(T + H - B) / 2})" text-anchor="middle">quality grade (out of 10)</text>')
    offs = {"B": (-10, -10, "end"), "A": (-10, -8, "end"), "B-sonnet": (10, 14, "start"),
            "A-sonnet": (10, 4, "start"), "B-1fps": (-10, -26, "end")}
    for v, label, col, c, d in pts:
        dx, dy, anc = offs[v]
        s.append(f'<circle cx="{X(c):.1f}" cy="{Y(d):.1f}" r="7" fill="{col}"/>')
        s.append(f'<text x="{X(c) + dx:.1f}" y="{Y(d) + dy:.1f}" fill="{col}" text-anchor="{anc}" font-weight="bold">{label}: ${c:.2f}, {d * 10:.1f}</text>')
    s.append("</svg>")
    return "".join(s)


if __name__ == "__main__":
    clip = sys.argv[1] if len(sys.argv) > 1 else "action-02"
    (OUT / f"cuts-{clip}.svg").write_text(cut_strip(clip))
    (OUT / "price-quality.svg").write_text(price_quality())
    print("ok")
