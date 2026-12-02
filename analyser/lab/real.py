"""Real labelled videos: the answers come from the datasets' own human labels, not from us and not
from an AI. BBC Planet Earth (shot borders) and Perception Test (single takes, sound events)."""

import json
import subprocess
from pathlib import Path

from analyser.clock import to_frame
from analyser.lab.truth import Truth, TruthRange, write_truth_file
from analyser.runs import tool
from analyser.steps.prepare import prepare

REAL = Path("clips/real")
OUT = Path("clips/real-testset")
PE = {"bbc_01": "01_From_Pole_to_Pole.txt", "bbc_02": "02_Mountains.txt"}
STARTS = [5000, 20000, 40000, 60000]  # committed in the Part 3 expectation
LEN = 500  # 20 s at 25 fps


def planet_earth() -> list[Truth]:
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for ep, labels in PE.items():
        shots = [tuple(map(int, line.split())) for line in (REAL / "planet_earth" / labels).read_text().split("\n") if line.strip()]
        for a in STARTS:
            clip = f"pe-{ep[-2:]}-{a}"
            dst = OUT / f"{clip}.mp4"
            # frame-exact window: decode from the start, keep frames a .. a+LEN-1
            subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
                            "-i", str(REAL / "planet_earth" / f"{ep}.mp4"), "-map", "0:v:0", "-map", "0:a:0",
                            "-vf", f"select='between(n,{a},{a + LEN - 1})',setpts=N/FRAME_RATE/TB",
                            "-af", f"atrim=start={a / 25}:duration={LEN / 25},asetpts=PTS-STARTPTS",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-r", "25", str(dst)],
                           check=True)
            cuts = sorted({s - a for s, e in shots if a < s < a + LEN})
            gaps = [(s - a, s - pe) for (ps, pe), (s, e) in zip(shots, shots[1:]) if a < s < a + LEN and s - pe > 1]
            t = Truth(clip=clip, kind="real", source="dataset:BBC Planet Earth shot labels (Baraldi et al.)",
                      frames=LEN, fps_num=25, fps_den=1, cuts=cuts,
                      notes=f"episode {ep}, frames {a}-{a + LEN - 1}; {len(gaps)} gradual transitions "
                            f"(cut = first frame of the new shot)")
            write_truth_file(t, OUT)
            out.append(t)
    return out


def perception() -> list[Truth]:
    OUT.mkdir(parents=True, exist_ok=True)
    labels = json.loads((REAL / "perception" / "sample.json").read_text())
    out = []
    for vid, rec in labels.items():
        src = REAL / "perception" / "videos" / f"{vid}.mp4"
        clip = f"pt-{vid.split('_')[1]}"
        dst = OUT / f"{clip}.mp4"
        subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
                        "-c", "copy", str(dst)], check=True)
        tmp = OUT / f".{clip}-probe"
        tmp.mkdir(exist_ok=True)
        info = prepare(dst, tmp)  # the same frame clock the analyser will use
        ranges = []
        for s in rec.get("sound_localisation") or []:
            if s["label"] == "Muted":
                continue
            a, b = (to_frame(us / 1e6, info) for us in s["timestamps"])
            if b > a:
                ranges.append(TruthRange(kind="effect", start_frame=a, end_frame=min(b, info.frames),
                                         note=s["label"]))
        t = Truth(clip=clip, kind="real", source="dataset:Perception Test (CC BY 4.0)",
                  frames=info.frames, fps_num=info.fps_num, fps_den=info.fps_den, cuts=[],
                  ranges=ranges, notes="single take (no cuts); human sound labels" if ranges else
                  "single take (no cuts)")
        write_truth_file(t, OUT)
        out.append(t)
        for f in tmp.iterdir():
            f.unlink()
        tmp.rmdir()
    return out
