import time

import pytest

from analyser.forms import (BeatsResult, FfmpegResult, RunSettings, ShotDescription, SummaryForm,
                            Structure, VideoInfo)
from analyser.graph import Steps, run
from analyser.runs import StepFailed
from tests.fakes import FakeClaude

INFO = VideoInfo(file="x.mp4", frames=150, fps_num=25, fps_den=1, width=64, height=36,
                 has_audio=True)


def fake_steps(sleep=0.0, cuts=(50, 100), **over):
    def slow(result):
        def f(*a, **k):
            time.sleep(sleep)
            return result
        return f
    s = Steps(prepare=lambda v, d: INFO, ffmpeg=slow(FfmpegResult(cuts=list(cuts))),
              speech=slow([]), sounds=slow([]), beats=slow(BeatsResult()),
              frames=lambda d, i, m, rule: [sh.model_copy(update={"frames": [sh.start_frame]})
                                            for sh in m.shots],
              describe_shot=None, cuts=None)
    for k, v in over.items():
        setattr(s, k, v)
    if s.describe_shot is None:
        from analyser.steps.describe_shot import describe_shot as real
        s.describe_shot = lambda c, mdl, shot, m, i, d: (real.__wrapped__ if False else _fake_desc)(shot)
    return s


def _fake_desc(shot):
    from analyser.forms import ShotResult
    return (ShotResult(shot_id=shot.id, start_frame=shot.start_frame, end_frame=shot.end_frame,
                       status="ok", attempts=1), [])


def test_four_tools_run_at_the_same_time(tmp_path):
    out = run(tmp_path / "x.mp4", tmp_path, RunSettings(), steps=fake_steps(0.3), describe=False)
    s = {x["step"]: x for x in out["steps"]}
    tools = [s[n] for n in ("ffmpeg", "speech", "sounds", "beats")]
    ends = [x["started_s"] + x["seconds"] for x in tools]
    assert max(ends) < 0.5  # 4 x 0.3 s one after another would end at 1.2 s
    assert s["merge"]["started_s"] >= max(ends) - 0.01  # merge waits for all four


def test_every_step_is_saved(tmp_path):
    run(tmp_path / "x.mp4", tmp_path, RunSettings(), steps=fake_steps(), describe=False)
    for name in ["cuts", "ffmpeg", "speech", "sounds", "beats", "merged", "timeline", "run"]:
        assert (tmp_path / f"{name}.json").exists(), name


def test_failed_tool_names_the_step(tmp_path):
    def boom(*a):
        raise RuntimeError("broken file")
    with pytest.raises(StepFailed) as e:
        run(tmp_path / "x.mp4", tmp_path, RunSettings(), steps=fake_steps(ffmpeg=boom),
            describe=False)
    assert e.value.step == "ffmpeg" and "broken file" in e.value.reason
    assert '"failed_step": "ffmpeg"' in (tmp_path / "run.json").read_text()


def _summary():
    return SummaryForm(summary="Three colours.", structure=Structure(beginning=[1], middle=[2],
                                                                    end=[3]), locations=[])


def test_shots_described_in_parallel_then_summary(tmp_path):
    from analyser.steps.describe_shot import describe_shot
    d = ShotDescription(shot_id=1, location="studio", subjects="red", action="none",
                        framing="wide", text_on_screen=[], speaker="nobody")
    answers = [lambda kw: d.model_copy(update={"shot_id": int(kw["messages"][0]["content"][-1]
                                                              ["text"].split()[1].rstrip("."))})
               for _ in range(3)] + [_summary()]
    fake = FakeClaude(answers, sleep=0.3)
    steps = fake_steps(describe_shot=describe_shot)
    (tmp_path / "frames").mkdir()
    for f in (0, 50, 100):
        (tmp_path / "frames" / f"f-{f:05d}.jpg").write_bytes(b"\xff\xd8jpg")
    t = time.time()
    out = run(tmp_path / "x.mp4", tmp_path, RunSettings(arch="b"), claude=fake, steps=steps)
    took = time.time() - t
    assert [r["status"] for r in sorted(out["described"], key=lambda r: r["shot_id"])] == ["ok"] * 3
    assert out["summary_status"] == "ok" and took < 0.9 + 0.3
    assert (tmp_path / "timeline.json").exists()


def test_graph_routes_by_arch(tmp_path):
    from analyser.forms import AllShotsForm
    from analyser.steps.describe_all import describe_all
    forms = AllShotsForm(shots=[ShotDescription(shot_id=i, location="l", subjects="s", action="a",
                                                framing="wide", text_on_screen=[],
                                                speaker="nobody") for i in (1, 2, 3)])
    fake = FakeClaude([forms, _summary()])
    (tmp_path / "frames").mkdir()
    for f in (0, 50, 100):
        (tmp_path / "frames" / f"f-{f:05d}.jpg").write_bytes(b"jpg")
    steps = fake_steps(describe_all=describe_all,
                       describe_shot=lambda *a: (_ for _ in ()).throw(AssertionError("B ran")))
    out = run(tmp_path / "x.mp4", tmp_path, RunSettings(arch="a"), claude=fake, steps=steps)
    assert len(fake.requests) == 2 and len(out["described"]) == 3


def test_no_cut_video_is_one_call(tmp_path):
    from analyser.steps.describe_shot import describe_shot
    d = ShotDescription(shot_id=1, location="l", subjects="s", action="a", framing="wide",
                        text_on_screen=[], speaker="nobody")
    fake = FakeClaude([d, SummaryForm(summary="x", structure=Structure(beginning=[1], middle=[],
                                                                       end=[]), locations=[])])
    (tmp_path / "frames").mkdir()
    (tmp_path / "frames" / "f-00000.jpg").write_bytes(b"jpg")
    run(tmp_path / "x.mp4", tmp_path, RunSettings(arch="b"), claude=fake,
        steps=fake_steps(cuts=(), describe_shot=describe_shot))
    assert len(fake.requests) == 2  # 1 shot + 1 summary


@pytest.mark.slow
def test_graph_runs_without_audio(clips, tmp_path):
    out = run(clips["no_audio"], tmp_path, RunSettings(), describe=False)
    assert out["words"] == [] and out["sounds"] == []


def test_defaults_are_the_measured_winners():
    s = RunSettings()
    assert (s.arch, s.frame_rule, s.shot_model, s.summary_model) == \
        ("a", "first-middle-last", "claude-sonnet-5-5", "claude-opus-5-5")
