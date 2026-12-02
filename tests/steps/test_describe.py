import anthropic
import httpx2 as httpx
import pytest

from analyser.forms import (AllShotsForm, Merged, Shot, ShotDescription, ShotResult, SoundTag,
                            SummaryForm, Structure, TranscriptWord, VideoInfo)
from analyser.steps.describe_all import check_all, describe_all
from analyser.steps.describe_shot import check_shot, describe_shot
from analyser.steps.summary import check_summary, summarise
from tests.fakes import FakeClaude

INFO = VideoInfo(file="x", frames=150, fps_num=25, fps_den=1, width=64, height=36, has_audio=True)
MERGED = Merged(shots=[Shot(id=1, start_frame=0, end_frame=50, words=[0], sounds=[0]),
                       Shot(id=2, start_frame=50, end_frame=100),
                       Shot(id=3, start_frame=100, end_frame=150)],
                transcript=[TranscriptWord(id="w1", text="hello", start_frame=10, end_frame=20,
                                           shots=[1])],
                sounds=[SoundTag(id="s1", label="Bell", kind="effect", start_frame=0, end_frame=9,
                                 score=0.9)])


def d(i, **k):
    base = dict(shot_id=i, location="studio", subjects="a red wall", action="nothing moves",
                framing="wide", text_on_screen=[], speaker="nobody")
    return ShotDescription(**base | k)


@pytest.fixture
def run_dir(tmp_path):
    (tmp_path / "frames").mkdir()
    for f in (0, 25, 49, 50, 100):
        (tmp_path / "frames" / f"f-{f:05d}.jpg").write_bytes(b"jpg")
    return tmp_path


def shot(i, frames):
    return MERGED.shots[i - 1].model_copy(update={"frames": frames})


def api_error():
    req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.APIConnectionError(request=req)


def test_good_answer_is_ok(run_dir):
    r, logs = describe_shot(FakeClaude([d(1)]), "claude-opus-5-5", shot(1, [0, 25, 49]), MERGED,
                            INFO, run_dir)
    assert (r.status, r.attempts, len(logs)) == ("ok", 1, 1) and logs[0].cost_usd > 0
    assert logs[0].images == 3


def test_empty_action_retries_then_ok(run_dir):
    fake = FakeClaude([d(1, action=" "), d(1)])
    r, _ = describe_shot(fake, "claude-opus-5-5", shot(1, [0]), MERGED, INFO, run_dir)
    assert r.attempts == 2 and r.status == "ok"
    assert "rejected: empty action" in fake.requests[1]["messages"][0]["content"][-1]["text"]


def test_wrong_shot_id_twice_is_failed(run_dir):
    r, _ = describe_shot(FakeClaude([d(7), d(7)]), "claude-opus-5-5", shot(1, [0]), MERGED, INFO,
                         run_dir)
    assert r.status == "failed" and "7" in r.failure


def test_api_error_counts_as_rejected_answer(run_dir):
    r, logs = describe_shot(FakeClaude([api_error(), d(1)]), "claude-opus-5-5", shot(1, [0]),
                            MERGED, INFO, run_dir)
    assert r.status == "ok" and r.attempts == 2 and logs[0].error


def test_refusal_counts_as_rejected_answer(run_dir):
    r, _ = describe_shot(FakeClaude(["refusal", "refusal"]), "claude-opus-5-5", shot(1, [0]),
                         MERGED, INFO, run_dir)
    assert r.status == "failed" and r.failure == "refused"


def test_request_has_images_before_text_and_no_times(run_dir):
    fake = FakeClaude([d(1)])
    describe_shot(fake, "claude-opus-5-5", shot(1, [0, 25]), MERGED, INFO, run_dir)
    content = fake.requests[0]["messages"][0]["content"]
    assert [c["type"] for c in content] == ["image", "image", "text"]
    assert "hello" in content[-1]["text"] and "Bell" in content[-1]["text"]
    assert "frame" not in content[-1]["text"].lower() and " s " not in content[-1]["text"]
    assert fake.requests[0]["output_config"] == {"effort": "medium"}


def test_shot_without_frames_is_failed_without_a_call(run_dir):
    fake = FakeClaude([])
    r, logs = describe_shot(fake, "claude-opus-5-5", shot(2, []), MERGED, INFO, run_dir)
    assert r.status == "failed" and fake.requests == [] and logs == []


def test_check_shot():
    assert check_shot(d(1), 1) is None and check_shot(d(1, location=""), 1) == "empty location"


def test_a_one_call_for_all_shots(run_dir):
    fake = FakeClaude([AllShotsForm(shots=[d(1), d(2), d(3)])])
    rs, logs = describe_all(fake, "claude-opus-5-5", [shot(1, [0]), shot(2, [50]),
                                                      shot(3, [100])], MERGED, INFO, run_dir)
    assert [r.status for r in rs] == ["ok"] * 3 and len(fake.requests) == 1


def test_a_missing_shot_retries_whole_call(run_dir):
    fake = FakeClaude([AllShotsForm(shots=[d(1), d(3)]), AllShotsForm(shots=[d(1), d(2), d(3)])])
    rs, _ = describe_all(fake, "claude-opus-5-5", [shot(1, [0]), shot(2, [50]), shot(3, [100])],
                         MERGED, INFO, run_dir)
    assert "shot 2 (missing)" in fake.requests[1]["messages"][0]["content"][-1]["text"]
    assert [r.status for r in rs] == ["ok"] * 3 and rs[1].attempts == 2 and rs[0].attempts == 1


def test_a_keeps_passing_shots_after_second_failure(run_dir):
    bad = AllShotsForm(shots=[d(1), d(2, action=""), d(3)])
    rs, _ = describe_all(FakeClaude([bad, bad]), "claude-opus-5-5",
                         [shot(1, [0]), shot(2, [50]), shot(3, [100])], MERGED, INFO, run_dir)
    assert [r.status for r in rs] == ["ok", "failed", "ok"]


def test_a_request_labels_each_shot_before_its_frames(run_dir):
    fake = FakeClaude([AllShotsForm(shots=[d(1), d(2)])])
    describe_all(fake, "claude-opus-5-5", [shot(1, [0, 25]), shot(2, [50])], MERGED, INFO, run_dir)
    c = fake.requests[0]["messages"][0]["content"]
    assert [x["type"] for x in c] == ["text", "image", "image", "text", "image", "text"]
    assert c[0]["text"].startswith("Shot 1") and c[3]["text"].startswith("Shot 2")


def test_check_all_given_twice():
    assert check_all(AllShotsForm(shots=[d(1), d(1)]), [1]) == {1: "given twice"}


def summ(**k):
    return SummaryForm(**dict(summary="A red, then a yellow, then a blue picture.",
                              structure=Structure(beginning=[1], middle=[2], end=[3]),
                              locations=[]) | k)


def results(fail=()):
    return [ShotResult(shot_id=i, start_frame=0, end_frame=1, status="failed" if i in fail else "ok",
                       attempts=1, description=None if i in fail else d(i)) for i in (1, 2, 3)]


def test_summary_ok(tmp_path):
    form, status, logs = summarise(FakeClaude([summ()]), "claude-opus-5-5", MERGED, results(), INFO,
                                   tmp_path)
    assert status == "ok" and form.summary and len(logs) == 1


def test_unknown_shot_in_structure_retries(tmp_path):
    bad = summ(structure=Structure(beginning=[1], middle=[9], end=[3]))
    fake = FakeClaude([bad, summ()])
    _, status, _ = summarise(fake, "claude-opus-5-5", MERGED, results(), INFO, tmp_path)
    assert status == "ok" and "unknown shot ids [9]" in fake.requests[1]["messages"][0]["content"][-1]["text"]


def test_failed_summary_still_returns(tmp_path):
    form, status, _ = summarise(FakeClaude(["refusal", "refusal"]), "claude-opus-5-5", MERGED,
                                results(), INFO, tmp_path)
    assert form is None and status == "failed" and (tmp_path / "summary.json").exists()


def test_failed_shots_are_marked_in_the_input(tmp_path):
    fake = FakeClaude([summ()])
    summarise(fake, "claude-opus-5-5", MERGED, results(fail=(2,)), INFO, tmp_path)
    assert "shot 2: description failed" in fake.requests[0]["messages"][0]["content"][0]["text"]


def test_check_summary_empty():
    assert check_summary(summ(summary=" "), {1, 2, 3}) == "empty summary"
