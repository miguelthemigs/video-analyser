"""Mistral Multimodal Embed proof of concept: build clips with known properties, embed them four
ways, score retrieval in code (docs/research/mistral-embeddings.md §5). Local, $0."""

import json
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

from analyser.lab.embed_score import order_test, retrieval
from analyser.runs import tool

SRC = Path("clips/source")
OUT = Path("clips/embed-poc")
REPO = "mistralai/Mistral-Multimodal-Embed-1B"
REVISION = "bfdaf7bd6fd65a1c3c5cbb3cecf884ce153751ff"  # pinned: the model code at this revision was read
STILLS = [("take_1", 3), ("take_1", 9), ("take_2", 4), ("take_2", 12), ("take_3", 8),
          ("take_4", 10), ("take_5", 6), ("take_5", 18), ("bbb", 20), ("bbb", 70)]
MOVES = {  # zoompan over one still, 100 frames (4 s at 25 fps)
    "static": "z=1.3:x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'",
    "pan left": "z=1.3:x='(iw-iw/zoom)*(1-on/99)':y='(ih-ih/zoom)/2'",
    "pan right": "z=1.3:x='(iw-iw/zoom)*on/99':y='(ih-ih/zoom)/2'",
    "zoom in": "z='1+0.5*on/99':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'",
    "zoom out": "z='1.5-0.5*on/99':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'",
}
LOOKS = {
    "neutral": "null",
    "black and white": "hue=s=0",
    "sepia": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131",
    "warm": "colorbalance=rs=.35:gs=.1:bs=-.35:rm=.25:bm=-.25",
    "cool": "colorbalance=rs=-.35:bs=.35:rm=-.25:bm=.25",
    "high contrast": "eq=contrast=1.7:saturation=1.3",
}
CONTENT = {  # class -> (source file, start seconds) for 5 clips of 4 s
    "bike": [("action/take_1.mp4", s) for s in (0.5, 2.5, 4.5, 6.5, 8.5)],
    "surf": [("action/take_2.mp4", s) for s in (0.5, 3.5, 6.5, 9.5, 12)],
    "skate": [("action/take_3.mp4", 2), ("action/take_3.mp4", 10), ("action/take_3.mp4", 18),
              ("action/take_4.mp4", 4), ("action/take_4.mp4", 14)],
    "kite": [("action/take_5.mp4", s) for s in (0.5, 5, 10, 15, 20)],
    "cartoon": [("animation/bbb.mp4", s) for s in (5, 25, 45, 62, 80)],
    "meeting": [("podcast/room.mp4", 5), ("podcast/overhead.mp4", 20), ("podcast/cam_D.mp4", 10),
                ("podcast/cam_B.mp4", 30), ("podcast/room.mp4", 45)],
}


def ff(*a):
    subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *a], check=True)


def build() -> list[dict]:
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    with tempfile.TemporaryDirectory() as d:
        for i, (src, t) in enumerate(STILLS):
            path = SRC / ("animation/bbb.mp4" if src == "bbb" else f"action/{src}.mp4")
            still = Path(d) / f"s{i}.png"
            ff("-ss", str(t), "-i", str(path), "-frames:v", "1", "-vf", "scale=1920:1080", str(still))
            for move, expr in MOVES.items():
                out = OUT / f"move-p{i}-{move.replace(' ', '_')}.mp4"
                ff("-i", str(still), "-vf", f"zoompan={expr}:d=100:s=640x360:fps=25", "-frames:v",
                   "100", "-pix_fmt", "yuv420p", str(out))
                items.append({"set": "camera", "file": str(out), "label": move, "group": f"p{i}"})
            for look, vf in LOOKS.items():
                out = OUT / f"look-p{i}-{look.replace(' ', '_')}.mp4"
                ff("-i", str(still), "-vf", f"zoompan=z=1:d=100:s=640x360:fps=25,{vf}", "-frames:v",
                   "100", "-pix_fmt", "yuv420p", str(out))
                items.append({"set": "colour", "file": str(out), "label": look, "group": f"p{i}"})
    for label, clips in CONTENT.items():
        for k, (src, t) in enumerate(clips):
            out = OUT / f"content-{label}-{k}.mp4"
            ff("-ss", str(t), "-i", str(SRC / src), "-t", "4", "-an", "-vf", "scale=640:360,fps=25",
               "-pix_fmt", "yuv420p", str(out))
            items.append({"set": "content", "file": str(out), "label": label, "group": f"{label}-{k}"})
    (OUT / "items.json").write_text(json.dumps(items, indent=1))
    return items


def frames16(path: str):
    """16 evenly spaced frames, in order, as PIL images (as the model card does)."""
    from PIL import Image
    n = int(subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets",
                            "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path],
                           capture_output=True, text=True).stdout.strip())
    idx = np.linspace(0, n - 1, 16).round().astype(int)
    raw = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt",
                          "rgb24", "-"], capture_output=True, check=True).stdout
    h, w = 360, 640
    arr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    return [Image.fromarray(arr[i]) for i in idx], arr[idx]


def embed_all(items: list[dict]) -> dict[str, np.ndarray]:
    import cv2
    import torch
    from transformers import AutoImageProcessor, AutoModel

    from analyser.steps.frames import _siglip

    model = AutoModel.from_pretrained(REPO, revision=REVISION, trust_remote_code=True, dtype=torch.float32).eval()
    img_proc = AutoImageProcessor.from_pretrained(REPO, revision=REVISION, trust_remote_code=True)
    vid_proc = AutoImageProcessor.from_pretrained(REPO, revision=REVISION, trust_remote_code=True, size=224)
    s_model, s_proc = _siglip()
    out = {"c_video": [], "c_mean": [], "s_mean": [], "hist": [], "flow": []}
    times = []
    for it in items:
        imgs, arr = frames16(it["file"])
        t0 = time.time()
        with torch.inference_mode():
            video = torch.stack(vid_proc(imgs)["pixel_values"])
            out["c_video"].append(model.get_video_features([video])[0].float().numpy())
        times.append(time.time() - t0)
        with torch.inference_mode():
            px = img_proc(imgs)["pixel_values"]
            out["c_mean"].append(model.get_image_features(px).float().numpy().mean(0))
            sf = s_model.get_image_features(**s_proc(images=imgs, return_tensors="pt"))
            sf = getattr(sf, "pooler_output", sf)
            sf = sf / sf.norm(dim=-1, keepdim=True)
            out["s_mean"].append(sf.float().numpy().mean(0))
        hsv = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2HSV) for f in arr])
        out["hist"].append(np.concatenate([np.histogram(hsv[..., c], bins=16, range=(0, 256))[0]
                                           for c in range(3)]).astype(float) + 1e-6)
        grey = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (160, 90)) for f in arr]
        seq = []
        for a, b in zip(grey, grey[1:]):
            fl = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            div = np.gradient(fl[..., 0], axis=1) + np.gradient(fl[..., 1], axis=0)
            seq += [fl[..., 0].mean(), fl[..., 1].mean(), div.mean() * 50]
        out["flow"].append(np.array(seq) + 1e-6)
    vecs = {k: np.stack(v) for k, v in out.items()}
    vecs["_seconds_per_clip"] = np.array(times)
    return vecs


def score(items: list[dict], vecs: dict[str, np.ndarray]) -> dict:
    res = {}
    for s in ("content", "camera", "colour"):
        idx = [i for i, it in enumerate(items) if it["set"] == s]
        labels = [items[i]["label"] for i in idx]
        groups = [items[i]["group"] for i in idx]
        res[s] = {}
        methods = ["c_video", "c_mean", "s_mean"] + (["hist"] if s == "colour" else ["flow"] if s == "camera" else [])
        for m in methods:
            r = retrieval(vecs[m][idx], labels, groups)
            if s == "camera":
                r["order_test"] = order_test(vecs[m][idx], labels, groups)
            res[s][m] = r
    t = vecs["_seconds_per_clip"]
    res["speed"] = {"c_video_seconds_per_clip_mean": round(float(t.mean()), 2),
                    "c_video_seconds_per_clip_max": round(float(t.max()), 2)}
    return res


if __name__ == "__main__":
    items = build()
    print(len(items), "clips built", flush=True)
    vecs = embed_all(items)
    np.savez(OUT / "vectors.npz", **vecs)
    res = score(items, vecs)
    Path("docs/reports/data/embed-poc.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
