"""Scoring for the embedding proof of concept: P@1, recall@3, same-vs-different separation (AUC)
and the zoom order test. Pure numpy, tested on fake vectors."""

import numpy as np


def _norm(x: np.ndarray) -> np.ndarray:
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def retrieval(vecs: np.ndarray, labels: list[str], groups: list[str]) -> dict:
    """Leave-one-group-out retrieval: each clip is a query; its references are the clips of OTHER
    groups (another photo / another source segment), so a match must come from the property."""
    v = _norm(vecs)
    sims = v @ v.T
    p1 = r3 = n = 0
    for i in range(len(v)):
        refs = [j for j in range(len(v)) if groups[j] != groups[i]]
        if not refs:
            continue
        order = sorted(refs, key=lambda j: -sims[i, j])
        p1 += labels[order[0]] == labels[i]
        r3 += any(labels[j] == labels[i] for j in order[:3])
        n += 1
    same, diff = [], []
    for i in range(len(v)):
        for j in range(i + 1, len(v)):
            if groups[i] == groups[j]:
                continue
            (same if labels[i] == labels[j] else diff).append(sims[i, j])
    return {"p_at_1": round(p1 / n, 4), "recall_at_3": round(r3 / n, 4), "auc": round(auc(same, diff), 4),
            "gap": round(float(np.mean(same) - np.mean(diff)), 4) if same and diff else None, "queries": n}


def auc(pos: list[float], neg: list[float]) -> float:
    """Probability that a same-class pair scores higher than a different-class pair (ties 0.5)."""
    if not pos or not neg:
        return float("nan")
    p, q = np.array(pos)[:, None], np.array(neg)[None, :]
    return float(((p > q).sum() + 0.5 * (p == q).sum()) / (p.size * q.size))


def order_test(vecs: np.ndarray, labels: list[str], groups: list[str],
               a: str = "zoom in", b: str = "zoom out") -> float | None:
    """Zoom in and zoom out are the same frames in reverse. For each such clip, is it closer to
    the mean of its own class (other photos) than to the mean of the reverse class?"""
    v = _norm(vecs)
    right = total = 0
    for i, lab in enumerate(labels):
        if lab not in (a, b):
            continue
        other = b if lab == a else a
        own = [j for j in range(len(v)) if labels[j] == lab and groups[j] != groups[i]]
        rev = [j for j in range(len(v)) if labels[j] == other and groups[j] != groups[i]]
        if not own or not rev:
            continue
        right += float(v[i] @ v[own].mean(0)) > float(v[i] @ v[rev].mean(0))
        total += 1
    return round(right / total, 4) if total else None
