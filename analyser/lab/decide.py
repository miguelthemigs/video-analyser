"""The decision rule (docs/evaluation/grading.md §2.5), in code.

Per clip d = M(X) - M(Y). A clip is a win for X if d >= delta, for Y if d <= -delta, else a tie.
X is clearly better when its wins pass a one-sided sign test at 5% and the mean d is above zero.
Then cost and time: a clear winner may cost and take up to 2x; above 2x cost it needs mean d >= 2
delta. No clear winner: the cheaper option (median cost), then the faster, then the default.
"""

import random
from dataclasses import asdict, dataclass
from math import comb

ALPHA = 0.05
DELTA = 0.05


def sign_p(wins: int, n: int) -> float:
    """P(X >= wins) for X ~ Binomial(n, 1/2): one-sided sign test."""
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def wins_needed(n: int, alpha: float = ALPHA) -> int | None:
    for w in range(n + 1):
        if sign_p(w, n) <= alpha:
            return w
    return None  # n <= 4: no winner can be declared


def bootstrap_ci(d: list[float], seed: int = 7, reps: int = 10000) -> tuple[float, float]:
    if not d:
        return (0.0, 0.0)
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(reps))
    return (round(means[int(0.025 * reps)], 4), round(means[int(0.975 * reps) - 1], 4))


def _median(x: list[float]) -> float:
    s = sorted(x)
    return (s[len(s) // 2] + s[(len(s) - 1) // 2]) / 2 if s else 0.0


@dataclass
class Verdict:
    x: str
    y: str
    metric: str
    delta: float
    clips: int
    wins_x: int
    wins_y: int
    ties: int
    needed: int | None
    mean_d: float
    ci95: tuple[float, float]
    clearly_better: str | None  # x, y or None
    cost_x: float
    cost_y: float
    time_x: float
    time_y: float
    winner: str
    reason: str

    def dict(self):
        return asdict(self)


def decide(x: str, y: str, mx: list[float], my: list[float], metric: str, *,
           cost_x: list[float] | None = None, cost_y: list[float] | None = None,
           time_x: list[float] | None = None, time_y: list[float] | None = None,
           default: str | None = None, delta: float = DELTA,
           lower_is_better: bool = False, max_time_ratio: float | None = 2.0,
           time_cap: float | None = None) -> Verdict:
    """time_cap (seconds per clip) replaces the 2x time ratio where the grading sets an absolute
    cap (Part 1: cut detection on every frame may take at most 30 s per clip)."""
    assert len(mx) == len(my)
    d = [(b - a) if lower_is_better else (a - b) for a, b in zip(mx, my)]
    wx = sum(v >= delta - 1e-12 for v in d)
    wy = sum(v <= -delta + 1e-12 for v in d)
    n = wx + wy
    need = wins_needed(n)
    mean_d = round(sum(d) / len(d), 4) if d else 0.0
    clear = None
    if need is not None and wx >= need and mean_d > 0:
        clear = x
    elif need is not None and wy >= need and mean_d < 0:
        clear = y
    cx, cy = _median(cost_x or [0.0]), _median(cost_y or [0.0])
    tx, ty = _median(time_x or [0.0]), _median(time_y or [0.0])
    if clear:
        win, lose = (x, y) if clear == x else (y, x)
        cw, cl = (cx, cy) if clear == x else (cy, cx)
        tw, tl = (tx, ty) if clear == x else (ty, tx)
        if cl > 0 and cw > 2 * cl and abs(mean_d) < 2 * delta:
            winner, reason = lose, f"{win} is clearly better but costs {cw / cl:.1f}x without a 2δ margin"
        elif max_time_ratio and tl > 0 and tw > max_time_ratio * tl:
            winner, reason = lose, f"{win} is clearly better but takes {tw / tl:.1f}x as long"
        elif time_cap is not None and tw > time_cap:
            winner, reason = lose, f"{win} is clearly better but takes {tw:.0f} s (cap {time_cap:.0f} s)"
        else:
            winner, reason = win, f"{win} is clearly better ({max(wx, wy)} of {n} clip wins, {need} needed)"
    else:
        why = "no clear difference" + (f" ({wx}-{wy}, {need} needed)" if need else
                                       f" (only {n} clips differ by δ; at least 5 are needed)")
        if cx > 0 or cy > 0:
            if max(cx, cy) > 0 and abs(cx - cy) / max(cx, cy) > 0.10:
                winner = x if cx < cy else y
                reason = f"{why}; the tie goes to the cheaper option"
            elif max(tx, ty) > 0 and abs(tx - ty) / max(tx, ty) > 0.10:
                winner = x if tx < ty else y
                reason = f"{why}; costs within 10%, the tie goes to the faster option"
            else:
                winner, reason = default or x, f"{why}; cost and time within 10%, the default stays"
        elif max(tx, ty) > 0 and abs(tx - ty) / max(tx, ty) > 0.10:
            winner = x if tx < ty else y
            reason = f"{why}; the tie goes to the faster option"
        else:
            winner, reason = default or x, f"{why}; the default stays"
    return Verdict(x=x, y=y, metric=metric, delta=delta, clips=len(d), wins_x=wx, wins_y=wy,
                   ties=len(d) - n, needed=need, mean_d=mean_d, ci95=bootstrap_ci(d),
                   clearly_better=clear, cost_x=round(cx, 5), cost_y=round(cy, 5),
                   time_x=round(tx, 2), time_y=round(ty, 2), winner=winner, reason=reason)
