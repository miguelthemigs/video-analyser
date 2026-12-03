"""va serve: the backend for the four screens (design section 2).

The frontend only shows. Routes:
  POST /api/runs              start a run (the video and the settings)
  GET  /api/runs/{id}/events  follow it live: every LangGraph step as it starts and finishes (SSE)
  GET  /api/runs              list the runs
  GET  /api/runs/{id}         open one: run.json, timeline.json, and the step events
  GET  /api/runs/{id}/files/… the run's own files (the video, the frames)
Runs are the folders directly under runs/ (the lab's runs live in sub-folders and are not listed).
"""

import asyncio
import json
import re
import threading
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from analyser.forms import RunSettings
from analyser.runs import StepFailed, new_run_dir

WEB = Path(__file__).resolve().parent.parent / "web" / "dist"
MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}
VIDEO_TYPES = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def slim_event(chunk: dict, t0: float) -> dict:
    """One LangGraph task (start or finish) as the small event the running screen draws."""
    ev = {"t": round(time.time() - t0, 2), "step": chunk["name"], "task": chunk["id"]}
    if "input" in chunk:  # a task started
        ev["kind"] = "start"
        inp = chunk.get("input")
        if isinstance(inp, dict) and isinstance(inp.get("shot"), dict):
            ev["shot"] = inp["shot"]["id"]
        return ev
    if chunk.get("error"):
        err = chunk["error"]
        return {**ev, "kind": "failed", "reason": getattr(err, "reason", None) or str(err)}
    r = chunk.get("result") or {}
    log = (r.get("steps") or [{}])[0]
    ev.update(kind="done", note=log.get("note", ""), seconds=log.get("seconds"))
    if r.get("calls"):
        ev["calls"] = [{k: c.get(k) for k in ("model", "input_tokens", "output_tokens", "images",
                                              "cost_usd", "attempt", "error")} for c in r["calls"]]
    if r.get("described"):
        ev["described"] = [{k: d.get(k) for k in ("shot_id", "status", "attempts", "failure")}
                           for d in r["described"]]
        if chunk["name"] == "describe_shot":
            ev["shot"] = r["described"][0]["shot_id"]
    if chunk["name"] == "frames":
        ev["shots"] = [{k: s.get(k) for k in ("id", "start_frame", "end_frame", "frames")}
                       for s in r.get("shots", [])]
    if chunk["name"] == "merge":
        ev["shots"] = [{k: s.get(k) for k in ("id", "start_frame", "end_frame")}
                       for s in r["merged"]["shots"]]
    if chunk["name"] == "prepare":
        ev["video"] = r.get("video")
    return ev


class Live:
    """The events of one run in progress, kept in memory and in events.jsonl."""

    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.events: list[dict] = []
        self.done = False
        self.lock = threading.Lock()

    def add(self, ev: dict):
        with self.lock:
            self.events.append(ev)
            with open(self.run_dir / "events.jsonl", "a") as f:
                f.write(json.dumps(ev) + "\n")


def create_app(runs_root: Path = Path("runs"), make_claude=None, steps=None) -> FastAPI:
    """make_claude and steps let the tests run the server on fakes, without a paid API."""
    runs_root = Path(runs_root)
    runs_root.mkdir(parents=True, exist_ok=True)
    live: dict[str, Live] = {}
    app = FastAPI(title="Video Analyser")

    def run_dir_of(run_id: str) -> Path:
        if not re.fullmatch(r"[\w.-]+", run_id) or not (runs_root / run_id).is_dir():
            raise HTTPException(404, "no such run")
        return runs_root / run_id

    def work(video: Path, rd: Path, settings: RunSettings, lv: Live):
        from analyser import graph
        t0 = time.time()
        try:
            claude = (make_claude or __import__("analyser.claude", fromlist=["x"]).make_client)()
            graph.run(video, rd, settings, claude=claude, steps=steps,
                      on_task=lambda ch, t: lv.add(slim_event(ch, t)))
            lv.add({"t": round(time.time() - t0, 2), "kind": "run_done"})
        except StepFailed as e:
            lv.add({"t": round(time.time() - t0, 2), "kind": "run_failed", "step": e.step,
                    "reason": e.reason})
        except Exception as e:  # noqa: BLE001 - the screen must always learn the run ended
            lv.add({"t": round(time.time() - t0, 2), "kind": "run_failed", "step": "run",
                    "reason": f"{type(e).__name__}: {e}"})
        finally:
            lv.done = True

    @app.post("/api/runs")
    async def start_run(video: UploadFile = File(...), arch: str = Form("a"),
                        shot_model: str = Form("claude-sonnet-5-5"),
                        summary_model: str = Form("claude-opus-5-5")):
        name = Path(video.filename or "video.mp4").name
        if Path(name).suffix.lower() not in VIDEO_TYPES:
            raise HTTPException(400, f"not a video file: {name}")
        if arch not in ("a", "b") or shot_model not in MODELS or summary_model not in MODELS:
            raise HTTPException(400, "unknown settings")
        settings = RunSettings(arch=arch, shot_model=shot_model, summary_model=summary_model)
        rd = new_run_dir(runs_root, Path(name))
        src = rd / "upload" / name
        src.parent.mkdir()
        src.write_bytes(await video.read())
        (rd / "settings.json").write_text(settings.model_dump_json())
        lv = live[rd.name] = Live(rd)
        threading.Thread(target=work, args=(src, rd, settings, lv), daemon=True).start()
        return {"id": rd.name}

    @app.get("/api/runs")
    def list_runs():
        out = []
        for d in sorted((p for p in runs_root.iterdir() if p.is_dir()), reverse=True):
            rj = d / "run.json"
            if rj.exists():
                r = json.loads(rj.read_text())
            elif d.name in live and not live[d.name].done:
                r = {"status": "running"}
            elif (d / "upload").is_dir():
                r = {"status": "stopped"}  # the server stopped while it ran
            else:
                continue
            tl = d / "timeline.json"
            length = json.loads(tl.read_text())["video"]["length_s"] if tl.exists() else None
            up = next((d / "upload").glob("*"), None) if (d / "upload").is_dir() else None
            out.append({"id": d.name, "video": r.get("video") or (up.name if up else d.name),
                        "status": r.get("status"), "settings": r.get("settings"),
                        "started": r.get("started"), "length_s": length, "shots": r.get("shots"),
                        "failed_shots": r.get("failed_shots"), "failed_step": r.get("failed_step"),
                        "reason": r.get("reason"), "cost_usd": r.get("total_cost_usd"),
                        "seconds": r.get("total_seconds")})
        return out

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str):
        d = run_dir_of(run_id)
        read = lambda n: json.loads((d / n).read_text()) if (d / n).exists() else None  # noqa: E731
        ev = d / "events.jsonl"
        # play the upload (it has the sound); video.mp4 is the silent steady-rate copy the tools read
        up = next((d / "upload").glob("*"), None) if (d / "upload").is_dir() else None
        source = (f"upload/{up.name}" if up else "video.mp4" if (d / "video.mp4").exists() else None)
        return {"id": run_id, "run": read("run.json"), "timeline": read("timeline.json"),
                "settings": read("settings.json") or (read("run.json") or {}).get("settings"),
                "source": source,
                "running": run_id in live and not live[run_id].done,
                "events": [json.loads(x) for x in ev.read_text().splitlines()] if ev.exists() else []}

    @app.get("/api/runs/{run_id}/events")
    async def events(run_id: str):
        d = run_dir_of(run_id)

        async def stream():
            sent, quiet = 0, 0.0
            while True:
                lv = live.get(run_id)
                if lv is None:  # not running in this server: replay what was saved, then stop
                    ev = d / "events.jsonl"
                    for line in (ev.read_text().splitlines() if ev.exists() else []):
                        yield f"data: {line}\n\n"
                    yield "event: end\ndata: {}\n\n"
                    return
                with lv.lock:
                    new = lv.events[sent:]
                    done = lv.done
                for e in new:
                    yield f"data: {json.dumps(e)}\n\n"
                sent += len(new)
                quiet = 0.0 if new else quiet + 0.25
                if quiet >= 5:  # a comment line keeps the connection open through long steps
                    yield ": still running\n\n"
                    quiet = 0.0
                if done and sent >= len(lv.events):
                    yield "event: end\ndata: {}\n\n"
                    return
                await asyncio.sleep(0.25)

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    @app.get("/api/runs/{run_id}/files/{path:path}")
    def files(run_id: str, path: str):
        d = run_dir_of(run_id).resolve()
        f = (d / path).resolve()
        if not f.is_relative_to(d) or not f.is_file():
            raise HTTPException(404, "no such file")
        return FileResponse(f)

    if WEB.is_dir():
        app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

        @app.get("/{rest:path}")
        def spa(rest: str):  # the screens are one page; every other path opens it
            return FileResponse(WEB / "index.html")

    return app


def main(host: str = "127.0.0.1", port: int = 8765, runs: str = "runs") -> int:
    import uvicorn
    if not WEB.is_dir():
        print("The screens are not built yet: cd web && npm install && npm run build")
    print(f"Video Analyser on http://{host}:{port}")
    uvicorn.run(create_app(Path(runs)), host=host, port=port, log_level="warning")
    return 0
