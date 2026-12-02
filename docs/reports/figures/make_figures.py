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
    rows = json.loads(Path("docs/reports/data/part2-scores.json").read_text())
    pts = []
    names = {"B": ("B · Opus · 3 frames (design)", "#1f6fb2"), "A": ("A · one call", "#7c3aed"),
             "B-1fps": ("1 frame/s (14% shots failed)", "#c2410c"),
             "B-sonnet": ("Sonnet for shots", "#2f855a")}
    for v, (label, col) in names.items():
        rs = [r for r in rows if r["variant"] == v]
        pts.append((label, col, st.median(r["cost_usd"] * 3 for r in rs), st.mean(r["d"] for r in rs)))
    W, H, L, B, T = 720, 300, 60, 40, 20
    x0, x1, y0, y1 = 0.0, 0.9, 0.90, 1.0
    X = lambda c: L + (W - L - 20) * (c - x0) / (x1 - x0)  # noqa: E731
    Y = lambda d: T + (H - T - B) * (1 - (d - y0) / (y1 - y0))  # noqa: E731
    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Helvetica, Arial, sans-serif" font-size="11">']
    s.append(f'<rect x="{X(0.70):.1f}" y="{T}" width="{X(x1) - X(0.70):.1f}" height="{H - T - B}" fill="#fee2e2"/>')
    s.append(f'<text x="{X(0.70) + 4:.1f}" y="{T + 14}" fill="#b91c1c">over NFR-4 ($0.70 per 60 s)</text>')
    s.append(f'<line x1="{L}" y1="{H - B}" x2="{W - 20}" y2="{H - B}" stroke="#333"/>')
    s.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H - B}" stroke="#333"/>')
    for c in (0.0, 0.2, 0.4, 0.6, 0.8):
        s.append(f'<text x="{X(c):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#555">${c:.1f}</text>')
    for d in (0.90, 0.95, 1.0):
        s.append(f'<text x="{L - 6}" y="{Y(d) + 4:.1f}" text-anchor="end" fill="#555">{d:.2f}</text>')
        s.append(f'<line x1="{L}" y1="{Y(d):.1f}" x2="{W - 20}" y2="{Y(d):.1f}" stroke="#eee"/>')
    s.append(f'<text x="{(L + W) / 2}" y="{H - 6}" text-anchor="middle" fill="#333">median cost per 60 s of video (Claude)</text>')
    s.append(f'<text x="14" y="{(T + H - B) / 2}" fill="#333" transform="rotate(-90 14 {(T + H - B) / 2})" text-anchor="middle">quality D (mean)</text>')
    offs = {"B": (-8, -10, "end"), "A": (10, 4, "start"), "B-1fps": (10, 14, "start"), "B-sonnet": (10, 4, "start")}
    for (label, col, c, d), v in zip(pts, names):
        dx, dy, anc = offs[v]
        s.append(f'<circle cx="{X(c):.1f}" cy="{Y(d):.1f}" r="7" fill="{col}"/>')
        s.append(f'<text x="{X(c) + dx:.1f}" y="{Y(d) + dy:.1f}" fill="{col}" text-anchor="{anc}" font-weight="bold">{label} (${c:.2f}, {d:.3f})</text>')
    s.append("</svg>")
    return "".join(s)


if __name__ == "__main__":
    clip = sys.argv[1] if len(sys.argv) > 1 else "action-02"
    (OUT / f"cuts-{clip}.svg").write_text(cut_strip(clip))
    (OUT / "price-quality.svg").write_text(price_quality())
    print("ok")
