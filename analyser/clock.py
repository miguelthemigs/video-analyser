"""The frame number is the only clock. Seconds are derived from it, never stored."""

from analyser.forms import VideoInfo


def seconds(frame: int, info: VideoInfo) -> float:
    return frame * info.fps_den / info.fps_num


def to_frame(t: float, info: VideoInfo) -> int:
    """Nearest frame to a time in seconds (used only on tool output, never on Claude's)."""
    return int(round(t * info.fps_num / info.fps_den))
