import numpy as np

from analyser.lab.embed_score import auc, order_test, retrieval


def test_retrieval_perfect_and_leave_group_out():
    # two classes, two photos each; vectors point by class
    v = np.array([[1, 0], [1, 0.1], [0, 1], [0.1, 1]], float)
    r = retrieval(v, ["a", "a", "b", "b"], ["p1", "p2", "p1", "p2"])
    assert r["p_at_1"] == 1.0 and r["auc"] == 1.0


def test_retrieval_by_picture_not_property_fails():
    # vectors point by photo, not by class: leave-one-photo-out leaves only chance (0.5 here)
    v = np.array([[1, 0], [0, 1], [1, 0.05], [0.05, 1]], float)
    r = retrieval(v, ["a", "a", "b", "b"], ["p1", "p2", "p1", "p2"])
    assert r["p_at_1"] <= 0.5


def test_auc_ties_count_half():
    assert auc([1.0], [1.0]) == 0.5 and auc([2.0], [1.0]) == 1.0


def test_order_test():
    v = np.array([[1, 0], [0, 1], [1, 0.1], [0.1, 1]], float)
    assert order_test(v, ["zoom in", "zoom out", "zoom in", "zoom out"], ["p1", "p1", "p2", "p2"]) == 1.0
    same = np.array([[1, 0]] * 4, float)  # an order-blind embedder
    assert order_test(same, ["zoom in", "zoom out", "zoom in", "zoom out"], ["p1", "p1", "p2", "p2"]) == 0.0
