"""Scoring in code against the truth (docs/evaluation/grading.md §2.3). Pure functions over plain
lists, so Part 3 can feed Gemini's output through the same code."""

import re
from dataclasses import dataclass

from pydantic import BaseModel

from analyser.forms import ShotResult
from analyser.lab.truth import Probe, Truth, TruthRange

# Tolerances in frames (grading §2.2, proposed): T = accurate, W = found at all (1 s)
TOL = {"cut": 2, "word": 5, "word_tts": 3, "range": 10, "silence": 5, "beat": 2}


def match_points(found: list[int], truth: list[int], window: int) -> list[tuple[int, int]]:
    """One-to-one (truth, found) pairs within window, closest first, earliest truth on a tie."""
    pairs = sorted((abs(f - t), t, f) for t in truth for f in found if abs(f - t) <= window)
    used_t, used_f, out = set(), set(), []
    for _, t, f in pairs:
        if t not in used_t and f not in used_f:
            used_t.add(t)
            used_f.add(f)
            out.append((t, f))
    return sorted(out)


class EventScore(BaseModel):
    truth: int
    found: int
    matched_w: int  # pairs within W
    tp_t: int  # pairs within T
    precision: float
    recall: float
    f1: float
    recall_w: float
    f1_w: float
    share_accurate: float  # of pairs within W, share within T
    median_abs_err: float | None
    mean_abs_err: float | None
    max_abs_err: int | None
    bias: float | None
    missed: list[int]
    extra: list[int]


def _f1(p: float, r: float) -> float:
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def score_events(found: list[int], truth: list[int], tol: int, window: int) -> EventScore:
    pairs = match_points(found, truth, window)
    errs = [f - t for t, f in pairs]
    tp = sum(1 for e in errs if abs(e) <= tol)
    nt, nf = len(truth), len(found)
    if nt == 0 and nf == 0:
        p = r = f1 = rw = f1w = 1.0
    else:
        p = tp / nf if nf else 0.0
        r = tp / nt if nt else 0.0
        f1 = _f1(p, r) if nt else 0.0
        rw = len(pairs) / nt if nt else 0.0
        f1w = _f1(len(pairs) / nf if nf else 0.0, rw) if nt else 0.0
    srt = sorted(abs(e) for e in errs)
    return EventScore(
        truth=nt, found=nf, matched_w=len(pairs), tp_t=tp, precision=round(p, 4),
        recall=round(r, 4), f1=round(f1, 4), recall_w=round(rw, 4), f1_w=round(f1w, 4),
        share_accurate=round(tp / len(pairs), 4) if pairs else (1.0 if nt == 0 else 0.0),
        median_abs_err=float(srt[len(srt) // 2]) if srt else None,
        mean_abs_err=round(sum(srt) / len(srt), 2) if srt else None,
        max_abs_err=max(srt) if srt else None,
        bias=round(sum(errs) / len(errs), 2) if errs else None,
        missed=sorted(set(truth) - {t for t, _ in pairs}),
        extra=sorted(set(found) - {f for _, f in pairs}))


def norm(text: str) -> str:
    return re.sub(r"[^\w' ]+", " ", text.lower()).replace("_", " ").strip()


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen " \
        "fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
# British and American spellings of the same word count as the same word (scorer v2)
UK_US = {"harbour": "harbor", "colour": "color", "colours": "colors", "favourite": "favorite",
         "centre": "center", "metre": "meter", "metres": "meters", "theatre": "theater",
         "neighbour": "neighbor", "grey": "gray", "organise": "organize", "realise": "realize",
         "travelled": "traveled", "programme": "program", "labour": "labor", "behaviour": "behavior"}


def number_word(tok: str) -> str:
    """'7' -> 'seven', '42' -> 'forty two' (0-99); anything else unchanged (scorer v2)."""
    if not tok.isdigit() or len(tok) > 2:
        return tok
    n = int(tok)
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])


def word_tokens(text: str, v2: bool = True) -> list[str]:
    toks = norm(text).split()
    if not v2:
        return toks
    out = []
    for tok in toks:
        out += number_word(tok).split()
    return [UK_US.get(x, x) for x in out]


def norm_words(texts: list[str]) -> list[str]:
    return [w for t in texts for w in norm(t).split()]


def align_words(found: list[str], truth: list[str]) -> tuple[int, int, list[tuple[int, int]]]:
    """Levenshtein alignment. Returns (edit distance, hits, (truth index, found index) pairs)."""
    n, m = len(truth), len(found)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1,
                          d[i - 1][j - 1] + (truth[i - 1] != found[j - 1]))
    i, j, pairs = n, m, []
    while i > 0 and j > 0:
        if truth[i - 1] == found[j - 1] and d[i][j] == d[i - 1][j - 1]:
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j - 1] + 1:
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return d[n][m], len(pairs), sorted(pairs)


class WordScore(BaseModel):
    truth: int
    found: int
    wer: float | None
    recall: float | None
    timed: int
    median_start_err: float | None
    share_start_within_t: float | None
    invented: int  # v1: words starting inside a no-speech stretch of 0.5 s or more;
    # v2: only words the alignment does not match to a real word
    invented_per_min: float | None
    scorer: int = 2


def score_words(found: list[tuple[str, int]], truth: Truth, tol: int, v2: bool = True) -> WordScore:
    """found: (text, start_frame) per output word (start -1 when untimed).
    v2 (after Part 1): numbers and UK/US spellings are normalised, and a word counts as invented
    only if it starts in a no-speech stretch AND matches no real word."""
    f_tokens, f_starts = [], []
    for text, start in found:
        for w in word_tokens(text, v2):
            f_tokens.append(w)
            f_starts.append(start)
    t_tokens, t_starts = [], []
    for w in truth.words:
        for tok in word_tokens(w.text, v2):
            t_tokens.append(tok)
            t_starts.append(w.start_frame)
    min_len = round(0.5 * truth.fps_num / truth.fps_den)
    stretches = [r for r in truth.no_speech if r.end_frame - r.start_frame >= min_len]
    matched = {j for _, j in align_words(f_tokens, t_tokens)[2]} if (v2 and t_tokens) else set()
    invented = sum(1 for j, s in enumerate(f_starts) if s is not None and s >= 0 and j not in matched
                   and any(r.start_frame <= s < r.end_frame for r in stretches))
    minutes = sum(r.end_frame - r.start_frame for r in stretches) * truth.fps_den / truth.fps_num / 60
    if not t_tokens:
        return WordScore(truth=0, found=len(f_tokens), wer=None, recall=None, timed=0,
                         median_start_err=None, share_start_within_t=None, invented=invented,
                         invented_per_min=round(invented / minutes, 2) if minutes else None,
                         scorer=2 if v2 else 1)
    dist, hits, pairs = align_words(f_tokens, t_tokens)
    errs = sorted(abs(f_starts[j] - t_starts[i]) for i, j in pairs
                  if t_starts[i] is not None and f_starts[j] is not None and f_starts[j] >= 0)
    return WordScore(truth=len(t_tokens), found=len(f_tokens), wer=round(dist / len(t_tokens), 4),
                     recall=round(hits / len(t_tokens), 4), timed=len(errs),
                     median_start_err=float(errs[len(errs) // 2]) if errs else None,
                     share_start_within_t=round(sum(e <= tol for e in errs) / len(errs), 4) if errs else None,
                     invented=invented,
                     invented_per_min=round(invented / minutes, 2) if minutes else None,
                     scorer=2 if v2 else 1)


class RangeScore(BaseModel):
    kind: str
    truth: int
    found: int
    found_overlap: int  # truth ranges overlapped by a found range of the same kind
    start_within_t: int
    end_within_t: int
    recall_w: float | None


def score_ranges(found: list[tuple[str, int, int]], truth: list[TruthRange], kind: str,
                 tol: int) -> RangeScore:
    tr = [r for r in truth if r.kind == kind]
    fr = [f for f in found if f[0] == kind]
    over = starts = ends = 0
    for r in tr:
        hits = [f for f in fr if f[1] < r.end_frame and r.start_frame < f[2]]
        if hits:
            over += 1
            if min(abs(f[1] - r.start_frame) for f in hits) <= tol:
                starts += 1
            if min(abs(f[2] - r.end_frame) for f in hits) <= tol:
                ends += 1
    return RangeScore(kind=kind, truth=len(tr), found=len(fr), found_overlap=over,
                      start_within_t=starts, end_within_t=ends,
                      recall_w=round(over / len(tr), 4) if tr else None)


# ---------- Part 2: descriptions ----------


def best_shot(start: int, end: int, shots: list[ShotResult]) -> ShotResult | None:
    best, ov = None, 0
    for s in shots:
        o = min(end, s.end_frame) - max(start, s.start_frame)
        if o > ov:
            best, ov = s, o
    return best


def _shot_text(s: ShotResult | None, fields=("location", "subjects", "action")) -> str:
    if s is None or s.status != "ok" or s.description is None:
        return ""
    d = s.description
    return " ".join(norm(getattr(d, f)) if isinstance(getattr(d, f), str)
                    else norm(" ".join(getattr(d, f))) for f in fields)


def probe_passes(p: Probe, shots: list[ShotResult], transcript: str, summary: str) -> bool:
    if p.where == "shot":
        hay = _shot_text(best_shot(p.start_frame, p.end_frame, shots),
                         ("location", "subjects", "action", "text_on_screen"))
        hays = [hay]
    elif p.where == "summary":
        hays = [norm(summary)]
    else:
        hays = [norm(transcript), norm(summary)]
    for hay in hays:
        words = set(hay.split())
        for g in p.groups:
            if not any((norm(x) in words) if " " not in norm(x) else (norm(x) in hay) for x in g):
                return False
    return True


@dataclass
class DescribeScore:
    shots: int
    ok: int
    failed: int
    no_frame: int
    framing_right: int
    framing_scored: int
    speaker_right: int
    speaker_scored: int
    text_found: int
    text_total: int
    invented_text: int
    probes_passed: int
    probes_total: int
    d: float | None  # the description score D (grading §2.3)
    thinning: float | None  # D-proxy first third minus last third (A's later shots thinner?)
    images: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    seconds: float


def score_descriptions(timeline: dict, truth: Truth) -> DescribeScore:
    shots = [ShotResult(**s) for s in timeline["shots"]]
    transcript = " ".join(w["text"] for w in timeline["transcript"])
    summary = (timeline.get("summary") or {}).get("summary", "") or ""
    fr = fs = sr = ss = 0
    per_shot_ok = []
    for ts in truth.shots:
        out = best_shot(ts.start_frame, ts.end_frame, shots)
        good = out is not None and out.status == "ok" and out.description is not None
        hits = []
        if ts.framing is not None:
            fs += 1
            hit = good and out.description.framing in ts.framing
            fr += hit
            hits.append(hit)
        if ts.speaker is not None:
            ss += 1
            hit = good and out.description.speaker == ts.speaker
            sr += hit
            hits.append(hit)
        per_shot_ok.append(sum(hits) / len(hits) if hits else (1.0 if good else 0.0))
    tf, inv = 0, 0
    for tt in truth.texts:
        out = best_shot(tt.start_frame, tt.end_frame, shots)
        toks = norm(tt.text).split()
        have = set(norm(" ".join(out.description.text_on_screen)).split()) \
            if out and out.status == "ok" and out.description else set()
        tf += all(t in have for t in toks)
    truth_tokens = set(norm(" ".join(t.text for t in truth.texts)).split())
    for s in shots:
        if s.status == "ok" and s.description:
            for txt in s.description.text_on_screen:
                if not set(norm(txt).split()) & truth_tokens:
                    inv += 1
    pp = sum(probe_passes(p, shots, transcript, summary) for p in truth.probes)
    parts = []
    if fs:
        parts.append(fr / fs)
    if ss:
        parts.append(sr / ss)
    if truth.texts:
        parts.append(tf / len(truth.texts))
    if truth.probes:
        parts.append(pp / len(truth.probes))
    third = max(1, len(per_shot_ok) // 3)
    thin = (sum(per_shot_ok[:third]) / third - sum(per_shot_ok[-third:]) / third) \
        if len(per_shot_ok) >= 3 else None
    calls = timeline["run"]["calls"]
    return DescribeScore(
        shots=len(shots), ok=sum(s.status == "ok" for s in shots),
        failed=sum(s.status == "failed" for s in shots),
        no_frame=sum(1 for s in shots if not s.frames), framing_right=fr, framing_scored=fs,
        speaker_right=sr, speaker_scored=ss, text_found=tf, text_total=len(truth.texts),
        invented_text=inv, probes_passed=pp, probes_total=len(truth.probes),
        d=round(sum(parts) / len(parts), 4) if parts else None,
        thinning=round(thin, 4) if thin is not None else None,
        images=sum(c["images"] for c in calls), input_tokens=sum(c["input_tokens"] for c in calls),
        output_tokens=sum(c["output_tokens"] for c in calls),
        cost_usd=round(sum(c["cost_usd"] for c in calls), 5),
        seconds=timeline["run"]["total_seconds"])
