import pytest

from analyser.lab.decide import decide, sign_p, wins_needed
from analyser.lab.one_fps import one_fps_cuts, unseen_shots
from analyser.lab.score import align_words, match_points, score_events, score_ranges, score_words
from analyser.lab.truth import Truth, TruthRange, TruthWord
from analyser.steps.prepare import prepare


def test_one_found_cut_cannot_match_two_truths():
    assert match_points([50], [37, 49], 25) == [(49, 50)]


def test_cut_late_by_one_is_accurate_late_by_ten_is_only_found():
    s = score_events([51, 110], [50, 100], tol=2, window=25)
    assert (s.matched_w, s.tp_t, s.max_abs_err, s.f1) == (2, 1, 10, 0.5)


def test_empty_cases():
    assert score_events([], [], 2, 25).f1 == 1.0
    assert score_events([10], [], 2, 25).f1 == 0.0
    assert score_events([], [10], 2, 25).f1 == 0.0


def test_wer_one_wrong_word():
    dist, hits, _ = align_words(["the", "quick", "fax"], ["the", "quick", "fox"])
    assert (dist, hits) == (1, 2)


def T(**k):
    return Truth(**dict(clip="c", kind="synthetic", source="construction", frames=250, fps_num=25,
                        fps_den=1) | k)


def test_word_timing_and_invented_words():
    t = T(words=[TruthWord(text="Hello", start_frame=10), TruthWord(text="world", start_frame=20)],
          no_speech=[TruthRange(kind="music", start_frame=100, end_frame=200)])
    s = score_words([("hello", 12), ("world", 30), ("um", 150)], t, tol=3)
    assert s.wer == 0.5 and s.share_start_within_t == 0.5 and s.invented == 1


def test_ranges_overlap_and_ends():
    s = score_ranges([("silence", 98, 151)], [TruthRange(kind="silence", start_frame=100,
                                                         end_frame=150)], "silence", 5)
    assert (s.found_overlap, s.start_within_t, s.end_within_t) == (1, 1, 1)


def test_sign_test_table():
    assert [wins_needed(n) for n in (4, 5, 8, 10, 12, 24)] == [None, 5, 7, 9, 10, 17]
    assert sign_p(7, 8) < 0.05 < sign_p(6, 8)


def test_decide_tie_goes_to_cheaper():
    v = decide("opus", "sonnet", [0.8] * 8, [0.8] * 8, "D", cost_x=[0.6] * 8, cost_y=[0.3] * 8)
    assert v.winner == "sonnet" and v.clearly_better is None


def test_decide_clear_winner_within_2x_cost():
    v = decide("b", "a", [0.9] * 8, [0.5] * 8, "D", cost_x=[0.4] * 8, cost_y=[0.25] * 8)
    assert v.winner == "b" and v.wins_x == 8


def test_decide_too_expensive_without_margin():
    v = decide("b", "a", [0.56] * 8, [0.5] * 8, "D", cost_x=[1.0] * 8, cost_y=[0.25] * 8)
    assert v.clearly_better == "b" and v.winner == "a"


def test_unseen_shot():
    assert unseen_shots([37, 49], 100, [0, 25, 50, 75]) == [(37, 49)]


def test_fast_cuts_at_one_fps(clips, tmp_path):
    info = prepare(clips["fast_cuts"], tmp_path)
    assert one_fps_cuts(tmp_path / "video.mp4", info) == [50]


def test_truth_rejects_cut_outside_video():
    with pytest.raises(ValueError):
        T(cuts=[250])


def test_v2_numbers_and_spellings_match():
    t = T(words=[TruthWord(text="Seven", start_frame=10), TruthWord(text="harbour", start_frame=20)])
    assert score_words([("7", 10), ("Harbor", 20)], t, tol=3).wer == 0.0
    assert score_words([("7", 10), ("Harbor", 20)], t, tol=3, v2=False).wer == 1.0


def test_v2_an_early_real_word_is_not_invented():
    t = T(words=[TruthWord(text="Hi", start_frame=30)],
          no_speech=[TruthRange(kind="effect", start_frame=0, end_frame=30)])
    assert score_words([("Hi", 24)], t, tol=3).invented == 0
    assert score_words([("Hi", 24)], t, tol=3, v2=False).invented == 1
    assert score_words([("Hi", 24), ("um", 5)], t, tol=3).invented == 1


def test_transnet_predictions_to_cuts():
    import numpy as np
    from analyser.lab.transnet import predictions_to_cuts
    pred = np.zeros(100)
    pred[36] = 0.9          # a hard cut: the new shot starts at 37
    pred[86:96] = 0.8       # a dissolve: the new shot starts after it
    assert predictions_to_cuts(pred) == [37, 96]
