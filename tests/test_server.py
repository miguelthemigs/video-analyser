"""The backend for the screens, run on fake steps: no models, no paid API."""

import time

from fastapi.testclient import TestClient

from analyser.server import create_app
from tests.test_graph import fake_steps


def app_on_fakes(tmp_path, **over):
    steps = fake_steps(summary=lambda c, mdl, m, rs, i, d: (None, "skipped", []), **over)
    return TestClient(create_app(tmp_path / "runs", make_claude=lambda: object(), steps=steps))


def wait_done(client, run_id, timeout=10):
    t = time.time()
    while time.time() - t < timeout:
        r = client.get(f"/api/runs/{run_id}").json()
        if not r["running"]:
            return r
        time.sleep(0.05)
    raise TimeoutError(run_id)


def start(client, name="clip.mp4", arch="b"):
    return client.post("/api/runs", files={"video": (name, b"not really a video", "video/mp4")},
                       data={"arch": arch})


def test_a_run_streams_every_step_and_is_listed(tmp_path):
    c = app_on_fakes(tmp_path)
    run_id = start(c).json()["id"]
    r = wait_done(c, run_id)
    kinds = {(e["kind"], e.get("step")) for e in r["events"]}
    for step in ("prepare", "ffmpeg", "speech", "sounds", "beats", "merge", "frames",
                 "describe_shot", "summary", "end"):
        assert ("start", step) in kinds and ("done", step) in kinds, step
    assert r["events"][-1]["kind"] == "run_done"
    shots = {e["shot"] for e in r["events"] if e.get("step") == "describe_shot"}
    assert shots == {1, 2, 3}  # one call per shot, each event names its shot
    assert r["timeline"]["video"]["frames"] == 150
    listed = c.get("/api/runs").json()
    assert [x["id"] for x in listed] == [run_id] and listed[0]["status"] == "done"
    # the saved events replay over the live route once the run is over
    body = c.get(f"/api/runs/{run_id}/events").text
    assert body.count("data: ") == len(r["events"]) + 1 and "event: end" in body


def test_a_failed_step_ends_the_run_and_says_why(tmp_path):
    def boom(*a):
        raise RuntimeError("broken file")
    c = app_on_fakes(tmp_path, ffmpeg=boom)
    r = wait_done(c, start(c).json()["id"])
    last = r["events"][-1]
    assert last["kind"] == "run_failed" and last["step"] == "ffmpeg" and "broken" in last["reason"]
    assert r["run"]["status"] == "failed"


def test_refuses_what_is_not_a_video_or_unknown_settings(tmp_path):
    c = app_on_fakes(tmp_path)
    assert start(c, name="notes.txt").status_code == 400
    assert start(c, arch="z").status_code == 400


def test_files_stay_inside_the_run(tmp_path):
    c = app_on_fakes(tmp_path)
    run_id = start(c).json()["id"]
    wait_done(c, run_id)
    assert c.get(f"/api/runs/{run_id}/files/run.json").status_code == 200
    assert c.get(f"/api/runs/{run_id}/files/..%2F..%2Fsecret").status_code == 404
    assert c.get("/api/runs/nope").status_code == 404
