"""frames: choose the frames Claude sees per shot, extract and resize them, drop near-duplicates
with SigLIP 2. Two rules: first-middle-last (the design) and one-per-second (Gemini-style)."""

from functools import lru_cache
from pathlib import Path

import numpy as np

from analyser.clock import to_frame
from analyser.forms import Merged, Shot, VideoInfo
from analyser.runs import run_cmd, tool

SIGLIP = "google/siglip2-base-patch16-224"
DUPLICATE = 0.95


def sample_frames(info: VideoInfo) -> list[int]:
    """One frame per second: frame of second k, for k = 0, 1, 2, ... (how Gemini samples)."""
    out, k = [], 0
    while (f := to_frame(k, info)) < info.frames:
        out.append(f)
        k += 1
    return out


def choose_frames(start: int, end: int, info: VideoInfo, rule: str = "first-middle-last") -> list[int]:
    if rule == "one-per-second":
        return [f for f in sample_frames(info) if start <= f < end]
    if rule == "every-frame":
        return list(range(start, end))
    length_s = (end - start) * info.fps_den / info.fps_num
    if length_s <= 10:
        picks = [start, (start + end - 1) // 2, end - 1]
    else:
        step = round(3 * info.fps)
        picks = list(range(start, end, step))[:19]
        picks.append(end - 1)
    out = []
    for f in picks:
        if f not in out:
            out.append(f)
    return out[:20]


def keep_distinct(emb: np.ndarray, threshold: float = DUPLICATE) -> list[int]:
    """Indices kept. The first is always kept; a frame is dropped when its cosine similarity to the
    last kept frame is >= threshold."""
    if len(emb) == 0:
        return []
    e = emb / np.linalg.norm(emb, axis=1, keepdims=True)
    kept = [0]
    for i in range(1, len(e)):
        if float(e[i] @ e[kept[-1]]) < threshold:
            kept.append(i)
    return kept


@lru_cache(maxsize=1)
def _siglip():
    from transformers import AutoModel, AutoProcessor

    return AutoModel.from_pretrained(SIGLIP).eval(), AutoProcessor.from_pretrained(SIGLIP)


def embed(paths: list[Path]) -> np.ndarray:
    import torch
    from PIL import Image

    model, proc = _siglip()
    out = []
    for i in range(0, len(paths), 16):
        imgs = [Image.open(p).convert("RGB") for p in paths[i:i + 16]]
        with torch.no_grad():
            feats = model.get_image_features(**proc(images=imgs, return_tensors="pt"))
        feats = getattr(feats, "pooler_output", feats)
        out.append(feats.float().numpy())
    return np.concatenate(out) if out else np.zeros((0, 1))


def target_size(info: VideoInfo) -> tuple[int, int]:
    box = (1280, 720) if info.width >= info.height else (720, 1280)
    scale = min(1.0, box[0] / info.width, box[1] / info.height)
    return max(2, int(info.width * scale) // 2 * 2), max(2, int(info.height * scale) // 2 * 2)


def select_expr(frames: list[int]) -> str:
    """ffmpeg select expression for sorted frame numbers; runs of frames become one between(),
    so a shot's every frame does not make hundreds of terms (that ran ffmpeg out of memory)."""
    runs, start = [], None
    for a, b in zip(frames, frames[1:] + [None]):
        start = a if start is None else start
        if b != a + 1:
            runs.append((start, a))
            start = None
    return "+".join(f"eq(n\\,{a})" if a == b else f"between(n\\,{a}\\,{b})" for a, b in runs)


def extract(run_dir: Path, info: VideoInfo, frames: list[int]) -> dict[int, Path]:
    """Extract the given frames as JPEGs at frames/f-<n>.jpg, resized to fit 1280x720."""
    out_dir = Path(run_dir) / "frames"
    out_dir.mkdir(exist_ok=True)
    todo = sorted({f for f in frames if not (out_dir / f"f-{f:05d}.jpg").exists()})
    w, h = target_size(info)
    for i in range(0, len(todo), 200):
        chunk = todo[i:i + 200]
        sel = select_expr(chunk)
        tmp = out_dir / "tmp-%04d.jpg"
        run_cmd([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i",
                 str(Path(run_dir) / "video.mp4"), "-vf", f"select='{sel}',scale={w}:{h}",
                 "-fps_mode", "passthrough", "-q:v", "3", str(tmp)], "frames")
        for k, f in enumerate(chunk):
            (out_dir / f"tmp-{k + 1:04d}.jpg").rename(out_dir / f"f-{f:05d}.jpg")
    return {f: out_dir / f"f-{f:05d}.jpg" for f in frames}


def pick_frames(run_dir: Path, info: VideoInfo, merged: Merged, rule: str,
                dedupe: bool = True, max_per_shot: int = 30) -> list[Shot]:
    chosen = {s.id: choose_frames(s.start_frame, s.end_frame, info, rule) for s in merged.shots}
    if rule == "every-frame":  # spread an upper bound evenly when a shot is long
        for sid, fr in chosen.items():
            if len(fr) > max_per_shot:
                idx = np.linspace(0, len(fr) - 1, max_per_shot).round().astype(int)
                chosen[sid] = [fr[i] for i in idx]
    paths = extract(run_dir, info, [f for fr in chosen.values() for f in fr])
    shots = []
    for s in merged.shots:
        fr = chosen[s.id]
        if dedupe and len(fr) > 1:
            fr = [fr[i] for i in keep_distinct(embed([paths[f] for f in fr]))]
        shots.append(s.model_copy(update={"frames": fr}))
    return shots
