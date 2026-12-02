"""prepare: the check before anything is measured.

Refuses videos over 60 s, makes a constant-frame-rate copy (so frame numbers and seconds agree)
and pulls out one mono 32 kHz audio file.
"""

import json
from fractions import Fraction
from pathlib import Path

from analyser.forms import VideoInfo
from analyser.runs import StepFailed, run_cmd, save_json, tool

MAX_SECONDS = 60.0


def probe(path: Path) -> dict:
    p = run_cmd([tool("ffprobe"), "-v", "error", "-show_streams", "-show_format", "-of", "json",
                 str(path)], "prepare")
    return json.loads(p.stdout)


def count_frames(path: Path) -> int:
    p = run_cmd([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets",
                 "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(path)],
                "prepare")
    return int(p.stdout.strip().split(",")[0])


def prepare(video: Path, run_dir: Path) -> VideoInfo:
    video = Path(video)
    if not video.exists():
        raise StepFailed("prepare", f"no such file: {video}")
    try:
        facts = probe(video)
    except StepFailed as e:
        raise StepFailed("prepare", f"not a video file ({e.reason})") from None
    vstreams = [s for s in facts.get("streams", []) if s.get("codec_type") == "video"
                and s.get("disposition", {}).get("attached_pic", 0) == 0]
    if not vstreams:
        raise StepFailed("prepare", "no video stream")
    v = vstreams[0]
    has_audio = any(s.get("codec_type") == "audio" for s in facts["streams"])
    duration = float(facts.get("format", {}).get("duration") or v.get("duration") or 0)
    if duration > MAX_SECONDS + 0.05:
        raise StepFailed("prepare", f"video is {duration:.1f} s; the limit is 60 s")

    rate = Fraction(v.get("avg_frame_rate") or "0/1")
    if rate <= 0:
        rate = Fraction(v.get("r_frame_rate") or "25/1")
    rate = rate.limit_denominator(1001)
    out = Path(run_dir) / "video.mp4"
    run_cmd([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
             "-map", "0:v:0", "-fps_mode", "cfr", "-r", f"{rate.numerator}/{rate.denominator}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
             "-an", str(out)], "prepare")
    if has_audio:
        run_cmd([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
                 "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "32000", str(Path(run_dir) / "audio.wav")],
                "prepare")

    info = VideoInfo(file=video.name, frames=count_frames(out), fps_num=rate.numerator,
                     fps_den=rate.denominator, width=int(v["width"]), height=int(v["height"]),
                     has_audio=has_audio)
    save_json(run_dir, "prepare.json", info)
    return info
