"""ffmpeg: cuts (scdet), black ranges, silences, loudness every 100 ms."""

import re
from pathlib import Path

from analyser.clock import to_frame
from analyser.forms import FfmpegResult, FrameRange, LoudnessPoint, VideoInfo
from analyser.runs import run_cmd, tool

SCDET_THRESHOLD = 10.0
_NUM = r"(-?[\d.]+(?:e-?\d+)?|-?inf|nan)"


def scdet_log(video: Path, threshold: float = SCDET_THRESHOLD, select: str | None = None) -> str:
    vf = f"scdet=threshold={threshold}:sc_pass=1,metadata=print:file=-"
    if select:
        vf = f"{select},{vf}"
    p = run_cmd([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vf", vf, "-an",
                 "-f", "null", "-"], "ffmpeg")
    return p.stdout


def parse_scdet(log: str, info: VideoInfo) -> list[int]:
    cuts = {to_frame(float(t), info) for t in re.findall(r"lavfi\.scd\.time=" + _NUM, log)}
    return sorted(c for c in cuts if 0 < c < info.frames)


def parse_black(log: str, info: VideoInfo) -> list[FrameRange]:
    out = []
    for i, (s, e) in enumerate(re.findall(r"black_start:" + _NUM + r"\s+black_end:" + _NUM, log)):
        out.append(FrameRange(id=f"b{i + 1}", start_frame=to_frame(float(s), info),
                              end_frame=min(info.frames, to_frame(float(e), info))))
    return out


def parse_silence(log: str, info: VideoInfo) -> list[FrameRange]:
    starts = [float(x) for x in re.findall(r"silence_start:\s*" + _NUM, log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*" + _NUM, log)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else info.frames * info.fps_den / info.fps_num
        out.append(FrameRange(id=f"q{i + 1}", start_frame=max(0, to_frame(s, info)),
                              end_frame=min(info.frames, to_frame(e, info))))
    return out


def parse_loudness(log: str, info: VideoInfo) -> list[LoudnessPoint]:
    out = []
    for t, m in re.findall(r"pts_time:" + _NUM + r"\s*\n\s*lavfi\.r128\.M=" + _NUM, log):
        out.append(LoudnessPoint(frame=to_frame(float(t), info), lufs=max(-70.0, float(m))))
    return out


def measure_ffmpeg(run_dir: Path, info: VideoInfo) -> FfmpegResult:
    video = Path(run_dir) / "video.mp4"
    cuts_log = scdet_log(video)
    black = run_cmd([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vf",
                     "blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"], "ffmpeg").stderr
    silence_log, loud_log = "", ""
    if info.has_audio:
        audio = Path(run_dir) / "audio.wav"
        p = run_cmd([tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(audio), "-af",
                     "silencedetect=noise=-50dB:d=0.3,ebur128=metadata=1,"
                     "ametadata=print:key=lavfi.r128.M:file=-", "-f", "null", "-"], "ffmpeg")
        silence_log, loud_log = p.stderr, p.stdout
    logs = Path(run_dir) / "logs"
    logs.mkdir(exist_ok=True)
    (logs / "scdet.log").write_text(cuts_log)
    (logs / "audio.log").write_text(silence_log)
    return FfmpegResult(cuts=parse_scdet(cuts_log, info), black=parse_black(black, info),
                        silences=parse_silence(silence_log, info),
                        loudness=parse_loudness(loud_log, info))
