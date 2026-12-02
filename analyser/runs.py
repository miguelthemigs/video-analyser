"""Run folders, saving, and the error every step raises."""

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel


class StepFailed(Exception):
    def __init__(self, step: str, reason: str):
        super().__init__(f"{step} failed: {reason}")
        self.step = step
        self.reason = reason


def new_run_dir(root: Path, video: Path, tag: str = "") -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]
    name = f"{stamp}-{video.stem}" + (f"-{tag}" if tag else "")
    d = Path(root) / name
    d.mkdir(parents=True, exist_ok=False)
    return d


def to_jsonable(obj):
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode="json")
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(o) for o in obj]
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    return obj


def save_json(run_dir: Path, name: str, obj) -> Path:
    p = Path(run_dir) / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(to_jsonable(obj), indent=2))
    return p


def load_json(path: Path):
    return json.loads(Path(path).read_text())


def tool(name: str) -> str:
    """Path of ffmpeg / ffprobe. Found on PATH, or in ~/.local/bin."""
    found = shutil.which(name) or str(Path.home() / ".local/bin" / name)
    if not Path(found).exists():
        raise StepFailed("prepare", f"{name} is not installed")
    return found


def run_cmd(args: list[str], step: str) -> subprocess.CompletedProcess:
    p = subprocess.run(args, capture_output=True, text=True)
    if p.returncode != 0:
        raise StepFailed(step, (p.stderr or p.stdout).strip().splitlines()[-1][:300]
                         if (p.stderr or p.stdout).strip() else f"exit {p.returncode}")
    return p
