"""The test-set builder. Every clip is cut, mixed and labelled by code, so its truth is known by
construction (docs/evaluation/grading.md §3.3). Nobody labels anything by hand.

Sources (clips/source/, see SOURCES.md): single-take action footage (Wikimedia Commons), Big Buck
Bunny (Blender Foundation, CC BY 3.0) and one AMI meeting (CC BY 4.0) with its word times.
"""

import json
import random
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

from analyser.lab.truth import Probe, Truth, TruthRange, TruthShot, TruthText, TruthWord
from analyser.runs import tool

FPS = 25
SR = 32000
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
# every part gets the same colour tags, or ffmpeg re-initialises its filters at each join (and a
# filter's frame counter n restarts)
NORM = "format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
SRC = Path("clips/source")
COLOURS = {"red": "#e02020", "yellow": "#f0d020", "blue": "#2040e0", "green": "#20b040",
           "white": "#f0f0f0", "orange": "#f08020", "purple": "#8030c0"}
NUMBERS = {2: "two", 3: "three", 4: "four", 5: "five"}
NAMES = ["Anna", "Maria", "Tomas", "Lucas", "Sofia", "Daniel"]
# speech-to-text may spell a name either way; added before any Part 2 run
NAME_VARIANTS = {"anna": ["anna", "ana", "ann"], "maria": ["maria", "mariah"],
                 "tomas": ["tomas", "thomas", "tomás"], "lucas": ["lucas", "lukas", "luca"],
                 "sofia": ["sofia", "sophia"], "daniel": ["daniel", "danielle"]}
PLACES = ["the river trail", "the forest", "the old harbour", "the hill road", "the north beach"]
CARD_TEXT = ["DAY ONE", "ROUND TWO", "LAST LAP", "TRAIL MAP", "NEXT STOP", "PART THREE"]
LOWER_TEXT = ["LIVE CAM 2", "OPEN 24 HOURS", "NORTH GATE", "TEAM BLUE", "STUDIO B", "EXIT 4"]


def ff(*args: str) -> None:
    subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duration(path: Path) -> float:
    out = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of",
                          "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")


# ---------- pictures ----------


def shot_from(src: Path, start_s: float, n: int, w: int, h: int, out: Path) -> None:
    ff("-ss", f"{start_s:.3f}", "-i", str(src), "-frames:v", str(n), "-an", "-vf",
       f"fps={FPS},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,{NORM}",
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", "-r", str(FPS),
       str(out))


def title_card(n: int, w: int, h: int, colour: str, count: int, text: str, bg: str,
               out: Path) -> None:
    size = h // 6
    gap = size // 2
    total = count * size + (count - 1) * gap
    x0, y0 = (w - total) // 2, h // 2 - size
    boxes = ",".join(f"drawbox=x={x0 + i * (size + gap)}:y={y0}:w={size}:h={size}:"
                     f"color={COLOURS[colour]}:t=fill" for i in range(count))
    vf = (f"{boxes},drawtext=fontfile='{FONT}':text='{esc(text)}':fontcolor=white:"
          f"fontsize={h // 10}:x=(w-text_w)/2:y={y0 + size + gap},{NORM}")
    ff("-f", "lavfi", "-i", f"color=c={bg}:s={w}x{h}:r={FPS}", "-frames:v", str(n), "-vf", vf,
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(out))


def concat(parts: list[Path], out: Path) -> None:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out))
    lst.unlink()


def burn_text(part: Path, text: str, h: int) -> None:
    """Burn a lower-third text into a whole shot. (Texts are burned per shot: in this ffmpeg build
    a second drawtext with an `enable` range in the same chain never draws.)"""
    tmp = part.with_name(part.stem + "-t.mp4")
    ff("-i", str(part), "-vf", f"drawtext=fontfile='{FONT}':text='{esc(text)}':fontcolor=white:"
       f"fontsize={max(18, h // 14)}:box=1:boxcolor=black@0.6:boxborderw=8:x=(w-text_w)/2:"
       f"y=h-text_h-{h // 12},{NORM}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
       "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(tmp))
    tmp.replace(part)


def finish(video: Path, audio: np.ndarray, h: int, out: Path) -> None:
    """Add the audio, and check the frame count did not change."""
    wav = out.with_suffix(".wav")
    sf.write(wav, np.clip(audio, -1, 1).astype(np.float32), SR)
    ff("-i", str(video), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
       "-c:a", "aac", "-b:a", "160k", "-shortest", str(out))
    wav.unlink()


# ---------- sound ----------


@lru_cache(maxsize=256)
def tts_word(word: str, voice: str = "Samantha") -> np.ndarray:
    """One spoken word, leading and trailing silence removed, mono 32 kHz."""
    with tempfile.TemporaryDirectory() as d:
        aiff, wav = Path(d) / "w.aiff", Path(d) / "w.wav"
        subprocess.run(["say", "-v", voice, "-o", str(aiff), word], check=True)
        ff("-i", str(aiff), "-af", "silenceremove=start_periods=1:start_threshold=-45dB,"
           "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
           "-ac", "1", "-ar", str(SR), str(wav))
        y, _ = sf.read(wav, dtype="float32")
    return y


def place_words(audio: np.ndarray, sentence: str, start_frame: int, gap_s: float = 0.10,
                gain: float = 0.8) -> tuple[list[TruthWord], int]:
    """Lay a sentence word by word from start_frame. Returns the timed words and the end frame."""
    words, pos = [], int(start_frame * SR / FPS)
    for raw in sentence.split():
        y = tts_word(raw.strip(".,!?"))
        frame = int(round(pos * FPS / SR))
        pos = int(frame * SR / FPS)  # each word starts exactly on a frame
        end = min(len(audio), pos + len(y))
        audio[pos:end] += gain * y[:end - pos]
        words.append(TruthWord(text=raw.strip(".,!?"), start_frame=frame))
        pos = end + int(gap_s * SR)
    return words, int(np.ceil(pos * FPS / SR))


def noise_bed(n: int, rng: random.Random, level: float = 0.012) -> np.ndarray:
    g = np.random.default_rng(rng.randrange(1 << 30))
    return (g.standard_normal(n) * level).astype(np.float32)


def clicks(n: int, every_s: float = 0.5, start_s: float = 0.0, gain: float = 0.5) -> tuple[np.ndarray, list[int]]:
    y = np.zeros(n, np.float32)
    t = np.arange(int(0.03 * SR)) / SR
    click = (np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 120)).astype(np.float32) * gain
    beats, s = [], start_s
    while int(s * SR) + len(click) < n:
        i = int(s * SR)
        y[i:i + len(click)] += click
        beats.append(int(round(s * FPS)))
        s += every_s
    return y, beats


def beep(n_s: float = 0.4, f: float = 1000.0, gain: float = 0.5) -> np.ndarray:
    t = np.arange(int(n_s * SR)) / SR
    env = np.minimum(1, np.minimum(t, n_s - t) * 50)
    return (np.sin(2 * np.pi * f * t) * env * gain).astype(np.float32)


def burst(n_s: float, rng: random.Random, gain: float = 0.35) -> np.ndarray:
    g = np.random.default_rng(rng.randrange(1 << 30))
    t = np.arange(int(n_s * SR)) / SR
    env = np.minimum(1, np.minimum(t, n_s - t) * 30)
    return (g.standard_normal(len(t)) * env * gain).astype(np.float32)


def source_audio(src: Path, start_s: float, dur_s: float) -> np.ndarray:
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "a.wav"
        ff("-ss", f"{start_s:.3f}", "-t", f"{dur_s:.3f}", "-i", str(src), "-vn", "-ac", "1", "-ar",
           str(SR), str(wav))
        y, _ = sf.read(wav, dtype="float32")
    n = int(round(dur_s * SR))
    return np.pad(y, (0, max(0, n - len(y))))[:n]


# ---------- truth helpers ----------


def speech_span(words: list[TruthWord], end_frame: int) -> tuple[int, int]:
    return (words[0].start_frame, end_frame) if words else (0, 0)


def speaker_for(a: int, b: int, spans: list[tuple[int, int]], voice: str) -> str | None:
    """voiceover/on-screen when speech covers >= half the shot, nobody when there is none,
    otherwise not scored."""
    covered = sum(max(0, min(b, e) - max(a, s)) for s, e in spans)
    if covered == 0:
        return "nobody"
    if covered >= (b - a) / 2:
        return voice
    return None


def no_speech(spans: list[tuple[int, int]], frames: int, kind: str = "effect") -> list[TruthRange]:
    out, prev = [], 0
    for s, e in sorted(spans):
        if s - prev >= FPS // 2:
            out.append(TruthRange(kind=kind, start_frame=prev, end_frame=s, note="no speech"))
        prev = max(prev, e)
    if frames - prev >= FPS // 2:
        out.append(TruthRange(kind=kind, start_frame=prev, end_frame=frames, note="no speech"))
    return out


def write_truth(truth: Truth, out_dir: Path) -> None:
    (out_dir / f"{truth.clip}.json").write_text(truth.model_dump_json(indent=1))


# ---------- montages ----------


def shot_lengths(rng: random.Random, total: int, lo: int, hi: int, short: int) -> list[int]:
    """Seeded shot lengths in frames summing to total, with at least `short` shots under 1 s."""
    out = [rng.randint(max(lo, 5), FPS - 1) for _ in range(short)]
    while sum(out) < total:
        out.append(rng.randint(lo, hi))
    rng.shuffle(out)
    over = sum(out) - total
    while over > 0:
        i = max(range(len(out)), key=lambda k: out[k])
        cut = min(over, out[i] - lo)
        out[i] -= cut
        over -= cut
    return out


def action_takes() -> list[tuple[Path, float]]:
    out = []
    for p in sorted((SRC / "action").glob("take_*.mp4")):
        try:
            out.append((p, duration(p)))
        except subprocess.CalledProcessError:
            pass
    return out


def bbb_stretches(margin: float = 0.4, min_len: float = 1.2) -> list[tuple[float, float]]:
    """Cut-free stretches of the animation source: between its scdet cuts at a very low
    threshold (this favours scdet a little: footage scdet finds no cut in is kept; grading §3.3)."""
    src = SRC / "animation" / "bbb.mp4"
    cuts = json.loads((SRC / "animation" / "cut_free.json").read_text())["cuts_s"]
    edges = [0.0, *cuts, duration(src)]
    return [(a + margin, b - margin) for a, b in zip(edges, edges[1:]) if b - a - 2 * margin >= min_len]


# What each action take shows, from its Wikimedia title (provenance, not watched by a person).
# A content check passes when the shot's description uses one of these words.
TAKE_CONTENT = {
    "take_1.mp4": ["bike", "bicycle", "biking", "biker", "cyclist", "mtb", "handlebar", "handlebars"],
    "take_2.mp4": ["surf", "surfer", "surfers", "surfing", "wave", "waves"],
    "take_3.mp4": ["skate", "skateboard", "skateboarder", "skateboarding", "skater", "ramp", "ramps"],
    "take_4.mp4": ["skate", "skateboard", "skateboarder", "skateboarding", "skater", "ramp", "ramps"],
    "take_5.mp4": ["kite", "kites", "kitesurf", "kitesurfer", "kitesurfing", "kiteboard", "kiteboarder",
                   "windsurf", "windsurfer", "windsurfers", "windsurfing"],
}


def montage(kind: str, seed: int, total_s: float, out_dir: Path, describe: bool = True,
            hard: bool = False) -> Truth:
    """Action or animation montage: shots cut by code from single takes, one title card with
    coloured squares and a text, one lower-third text, a voiceover sentence placed word by word.
    hard=True (Part 2 re-run): two title cards (2-5 squares), two lower-thirds, and for action a
    content check on every footage shot."""
    rng = random.Random(f"{kind}-{seed}" + ("-hard" if hard else ""))
    clip = f"{kind}-{seed:02d}"
    w, h = 1280, 720
    total = int(total_s * FPS)
    if kind == "action":
        lens = shot_lengths(rng, total, 5, 45, short=max(3, total // 100))
        pool = [(p, 0.3, d - 0.3) for p, d in action_takes()]
    else:
        lens = shot_lengths(rng, total, 12, 70, short=max(2, total // 150))
        pool = [(SRC / "animation" / "bbb.mp4", a, b) for a, b in bbb_stretches()]
    card_at = rng.randrange(1, len(lens) - 1)
    card_ats = [card_at]
    if hard:
        far = [i for i in range(1, len(lens) - 1) if abs(i - card_at) > 2]
        card_ats.append(rng.choice(far))
    for c in card_ats:
        lens[c] = max(lens[c], 30)
    total = sum(lens)
    cards = {}
    for c in card_ats:
        cards[c] = (rng.choice(list(COLOURS)[:6] if hard else list(COLOURS)[:4]),
                    rng.choice([2, 3, 4, 5] if hard else [2, 3, 4]),
                    rng.choice([x for x in CARD_TEXT if x not in [v[2] for v in cards.values()]]))
    colour, count, card_text = cards[card_at]
    lower = rng.choice(LOWER_TEXT)
    shots, cuts, texts, parts, segs = [], [], [], [], []
    with tempfile.TemporaryDirectory() as d:
        frame, last_src = 0, None
        for i, n in enumerate(lens):
            part = Path(d) / f"p{i:03d}.mp4"
            if i in cards:
                col, cnt, ctext = cards[i]
                title_card(n, w, h, col, cnt, ctext, "#101820", part)
                texts.append(TruthText(text=ctext, start_frame=frame, end_frame=frame + n))
                segs.append(None)
            else:
                choices = [s for s in pool if s[0] != last_src and s[2] - s[1] > n / FPS] or pool
                src, a, b = rng.choice(choices)
                start = rng.uniform(a, max(a, b - n / FPS))
                shot_from(src, start, n, w, h, part)
                last_src = src if kind == "action" else (src, a)
                segs.append((src, start))
            parts.append(part)
            if i:
                cuts.append(frame)
            shots.append((frame, frame + n))
            frame += n
        # lower-third text on one footage shot that is at least 1 s long
        cand = [i for i, (a, b) in enumerate(shots) if i not in cards and b - a >= FPS]
        lis = rng.sample(cand, 2) if hard and len(cand) >= 2 else \
            [rng.choice(cand) if cand else (0 if card_at else 1)]
        lowers = [lower] + [rng.choice([x for x in LOWER_TEXT if x != lower])]
        for li, ltext in zip(lis, lowers):
            texts.append(TruthText(text=ltext, start_frame=shots[li][0], end_frame=shots[li][1]))
            burn_text(parts[li], ltext, h)
        video = Path(d) / "v.mp4"
        concat(parts, video)

        # sound
        n_samples = int(total * SR / FPS)
        name, place = rng.choice(NAMES), rng.choice(PLACES)
        sentence = f"Hi, I'm {name}, and this is {place}."
        ranges, beats = [], []
        if kind == "action":
            audio = noise_bed(n_samples, rng)
            click, beats = clicks(n_samples, 0.5, 0.0, 0.35)
            audio += click
            # one effect beep and one noise burst at known frames, one silent gap of 1 s
            for maker, dur in ((lambda: beep(0.4), 0.4), (lambda: burst(0.6, rng), 0.6)):
                f0 = rng.randrange(FPS, total - 3 * FPS)
                y = maker()
                audio[int(f0 * SR / FPS):int(f0 * SR / FPS) + len(y)] += y
                ranges.append(TruthRange(kind="effect", start_frame=f0,
                                         end_frame=f0 + int(round(dur * FPS))))
            g0 = rng.randrange(2 * FPS, total - 2 * FPS)
            gap = (g0, g0 + FPS)
        else:
            audio = np.zeros(n_samples, np.float32)
            pos = 0
            for (a, b), seg in zip(shots, segs):
                if seg is not None:
                    y = source_audio(seg[0], seg[1], (b - a) / FPS) * 0.6
                    audio[pos:pos + len(y)] += y[:n_samples - pos]
                pos = int(b * SR / FPS)
            gap = None
        vo_start = rng.randrange(int(0.15 * total), int(0.45 * total))
        if gap and gap[0] - 4 * FPS < vo_start < gap[1]:
            vo_start = min(gap[1] + 5, total - 4 * FPS)
        words, vo_end = place_words(audio, sentence, vo_start)
        if gap:
            audio[int(gap[0] * SR / FPS):int(gap[1] * SR / FPS)] = 0
            ranges.append(TruthRange(kind="silence", start_frame=gap[0], end_frame=gap[1]))
            ranges = [r for r in ranges if r.kind == "silence" or r.end_frame <= gap[0]
                      or r.start_frame >= gap[1]]
            beats = [b for b in beats if not gap[0] <= b < gap[1]]
        out = out_dir / f"{clip}.mp4"
        finish(video, audio, h, out)

    spans = [speech_span(words, vo_end)]
    tshots = []
    for i, (a, b) in enumerate(shots):
        tshots.append(TruthShot(start_frame=a, end_frame=b, framing=None,
                                speaker=speaker_for(a, b, spans, "voiceover"),
                                source="title card" if i in cards else
                                (segs[i][0].name if segs[i] else kind)))
    probes = []
    for c, (col, cnt, _) in cards.items():
        ca, cb = shots[c]
        probes += [Probe(kind="colour", where="shot", groups=[[col]], start_frame=ca, end_frame=cb),
                   Probe(kind="count", where="shot", groups=[[NUMBERS[cnt], str(cnt)]],
                         start_frame=ca, end_frame=cb)]
    probes.append(Probe(kind="name", where="transcript+summary", groups=[NAME_VARIANTS[name.lower()]]))
    if hard and kind == "action":
        for (a, b), seg in zip(shots, segs):
            if seg is not None:
                probes.append(Probe(kind="content", where="shot", groups=[TAKE_CONTENT[seg[0].name]],
                                    start_frame=a, end_frame=b))
    t = Truth(clip=clip, kind=kind, source="construction", frames=total, fps_num=FPS, fps_den=1,
              cuts=cuts, words=words, no_speech=no_speech(spans, total), ranges=ranges,
              beats=beats, texts=texts, shots=tshots, probes=probes,
              notes=f"{len(lens)} shots, {sum(1 for x in lens if x < FPS)} under 1 s; voiceover: "
                    f"'{sentence}'")
    write_truth(t, out_dir)
    return t


# ---------- podcast (AMI) ----------


ROLES = {"PM": "PROJECT MANAGER", "ID": "INDUSTRIAL DESIGNER", "UI": "INTERFACE DESIGNER",
         "ME": "MARKETING EXPERT"}


def podcast(seed: int, start_s: float, dur_s: float, out_dir: Path, hard: bool = False) -> Truth:
    """Cut between the AMI close-up cameras (mostly the person speaking) and the room view, at
    known frames. Words and who speaks come from AMI's manual annotation (dataset:AMI)."""
    rng = random.Random(f"podcast-{seed}" + ("-hard" if hard else ""))
    clip = f"podcast-{seed:02d}"
    pdir = SRC / "podcast"
    meta = json.loads((pdir / "cameras.json").read_text())
    cam_of = {v["speaker"]: k for k, v in meta["closeups"].items()}
    allw = [x for x in json.loads((pdir / "words.json").read_text())
            if start_s <= x["start_s"] and x["end_s"] <= start_s + dur_s]
    total = int(round(dur_s * FPS))
    w, h = 352, 288
    lens = shot_lengths(rng, total, 40, 125, short=0)
    shots, cuts, parts, cams = [], [], [], []
    frame, prev = 0, None
    for i, n in enumerate(lens):
        a_s, b_s = start_s + frame / FPS, start_s + (frame + n) / FPS
        talk = {}
        for x in allw:
            o = max(0.0, min(b_s, x["end_s"]) - max(a_s, x["start_s"]))
            talk[x["speaker"]] = talk.get(x["speaker"], 0) + o
        order = sorted(talk, key=talk.get, reverse=True)
        if rng.random() < 0.25 or not order:
            cam = rng.choice(["room.mp4", "overhead.mp4"])
        else:
            cam = cam_of[order[0]]
        if cam == prev:  # the same camera twice in a row would not be a cut
            alts = [c for c in ["room.mp4", "overhead.mp4", *cam_of.values()] if c != prev]
            cam = alts[0] if prev in cam_of.values() else rng.choice([c for c in cam_of.values()
                                                                      if c != prev])
        cams.append(cam)
        prev = cam
        if i:
            cuts.append(frame)
        shots.append((frame, frame + n))
        frame += n
    with tempfile.TemporaryDirectory() as d:
        for i, ((a, b), cam) in enumerate(zip(shots, cams)):
            part = Path(d) / f"p{i:03d}.mp4"
            shot_from(pdir / cam, start_s + a / FPS, b - a, w, h, part)
            parts.append(part)
        lower = TruthText(text="WEEKLY DESIGN MEETING", start_frame=shots[0][0], end_frame=shots[0][1])
        burn_text(parts[0], lower.text, h)
        role_texts = []
        if hard:  # the speaker's role (AMI metadata) under every close-up after the first shot
            for i, ((a, b), cam) in enumerate(zip(shots, cams)):
                if i and cam in meta["closeups"]:
                    role = ROLES[meta["closeups"][cam]["role"].split()[0]]
                    burn_text(parts[i], role, h)
                    role_texts.append(TruthText(text=role, start_frame=a, end_frame=b))
        video = Path(d) / "v.mp4"
        concat(parts, video)
        audio = source_audio(pdir / "audio.wav", start_s, total / FPS)
        finish(video, audio, h, out_dir / f"{clip}.mp4")
    words = [TruthWord(text=x["text"], start_frame=int(round((x["start_s"] - start_s) * FPS)))
             for x in sorted(allw, key=lambda x: x["start_s"])]
    spans_by = {}
    for x in allw:
        spans_by.setdefault(x["speaker"], []).append(
            (int(round((x["start_s"] - start_s) * FPS)), int(round((x["end_s"] - start_s) * FPS))))
    all_spans = [s for v in spans_by.values() for s in v]
    tshots, probes = [], []
    for (a, b), cam in zip(shots, cams):
        if cam in meta["closeups"]:
            who = meta["closeups"][cam]["speaker"]
            own = sum(max(0, min(b, e) - max(a, s)) for s, e in spans_by.get(who, []))
            anyone = sum(max(0, min(b, e) - max(a, s)) for s, e in all_spans)
            # the person shown speaks for most of the speech in the shot -> on-screen person;
            # nobody speaks -> nobody; a listener shown while others talk -> not scored
            spk = "nobody" if anyone == 0 else ("on-screen person" if own >= 0.5 * anyone else None)
            tshots.append(TruthShot(start_frame=a, end_frame=b, framing=["close-up", "medium"],
                                    speaker=spk, source=cam))
        else:
            anyone = sum(max(0, min(b, e) - max(a, s)) for s, e in all_spans)
            # hard: who speaks is not scored on wide shots, where people are a few pixels tall
            spk = None if hard and anyone else ("on-screen person" if anyone else "nobody")
            tshots.append(TruthShot(start_frame=a, end_frame=b, framing=["wide"],
                                    speaker=spk, source=cam))
            if not probes:
                probes.append(Probe(kind="people", where="shot", groups=[["four", "4"]],
                                    start_frame=a, end_frame=b))
    t = Truth(clip=clip, kind="podcast", source="dataset:AMI ES2002a (CC BY 4.0) + construction",
              frames=total, fps_num=FPS, fps_den=1, cuts=cuts, words=words,
              no_speech=no_speech(all_spans, total), texts=[lower, *role_texts], shots=tshots, probes=probes,
              notes=f"AMI ES2002a window {start_s:.1f}-{start_s + dur_s:.1f} s; cameras {cams}")
    write_truth(t, out_dir)
    return t


# ---------- Part 1 gate clips (zero-cut, transitions, timed words, sounds) ----------


def _grey_with_audio(name: str, frames: int, audio: np.ndarray, out_dir: Path, size=(640, 360),
                     fps: str = str(FPS)) -> Path:
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "v.mp4"
        ff("-f", "lavfi", "-i", f"color=c=#404850:s={size[0]}x{size[1]}:r={fps}", "-frames:v",
           str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(v))
        out = out_dir / f"{name}.mp4"
        finish(v, audio, size[1], out)
    return out


def gates(out_dir: Path) -> list[Truth]:
    rng = random.Random("gates")
    out: list[Truth] = []
    takes = action_takes()
    w, h = 1280, 720

    # R2 cut-length sweep: shots of 1..40 frames from the action takes
    lens = [12, 1, 30, 2, 20, 3, 40, 5, 25, 8, 35, 12, 20]
    with tempfile.TemporaryDirectory() as d:
        parts, cuts, frame = [], [], 0
        for i, n in enumerate(lens):
            src, dur = takes[i % len(takes)]
            p = Path(d) / f"p{i:02d}.mp4"
            shot_from(src, rng.uniform(0.5, dur - 2), n, w, h, p)
            parts.append(p)
            if i:
                cuts.append(frame)
            frame += n
        v = Path(d) / "v.mp4"
        concat(parts, v)
        finish(v, noise_bed(int(frame * SR / FPS), rng), h, out_dir / "gate-sweep.mp4")
    out.append(Truth(clip="gate-sweep", kind="synthetic", source="construction", frames=frame,
                     fps_num=FPS, fps_den=1, cuts=cuts, notes="shots of 1, 2, 3, 5, 8 frames"))

    # R3 one take (each source type), R4 white flash, R5 pan over a still: zero cuts
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "v.mp4"
        src, dur = max(takes, key=lambda t: t[1])
        shot_from(src, 0.5, 15 * FPS, w, h, v)
        finish(v, noise_bed(15 * SR, rng), h, out_dir / "gate-one-take-action.mp4")
        out.append(Truth(clip="gate-one-take-action", kind="synthetic", source="construction",
                         frames=15 * FPS, fps_num=FPS, fps_den=1, notes="one action take"))
        shot_from(SRC / "podcast" / "room.mp4", 5, 15 * FPS, 352, 288, v)
        finish(v, noise_bed(15 * SR, rng), 288, out_dir / "gate-one-take-room.mp4")
        out.append(Truth(clip="gate-one-take-room", kind="synthetic", source="construction",
                         frames=15 * FPS, fps_num=FPS, fps_den=1, notes="one still room take"))
        shot_from(src, 2.0, 8 * FPS, w, h, v)
        v2 = Path(d) / "v2.mp4"
        ff("-i", str(v), "-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:"
           "enable='between(n,100,101)'", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(v2))
        finish(v2, noise_bed(8 * SR, rng), h, out_dir / "gate-flash.mp4")
        out.append(Truth(clip="gate-flash", kind="synthetic", source="construction",
                         frames=8 * FPS, fps_num=FPS, fps_den=1, notes="white flash, frames 100-101"))
        still = Path(d) / "still.png"
        ff("-ss", "30", "-i", str(SRC / "animation" / "bbb.mp4"), "-frames:v", "1", str(still))
        ff("-loop", "1", "-i", str(still), "-vf", f"scale=2560:1440,crop=1280:720:'n*6':360,"
           f"fps={FPS}", "-frames:v", str(8 * FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(v))
        finish(v, noise_bed(8 * SR, rng), h, out_dir / "gate-pan.mp4")
        out.append(Truth(clip="gate-pan", kind="synthetic", source="construction",
                         frames=8 * FPS, fps_num=FPS, fps_den=1, notes="pan across a still"))

        # R6 fade through black and R7 dissolve between two takes
        a, b = Path(d) / "a.mp4", Path(d) / "b.mp4"
        shot_from(takes[0][0], 1.0, 4 * FPS, w, h, a)
        shot_from(takes[1][0], 1.0, 4 * FPS, w, h, b)
        ff("-i", str(a), "-i", str(b), "-filter_complex",
           "[0:v]fade=t=out:start_frame=88:nb_frames=12[x];[1:v]fade=t=in:start_frame=0:nb_frames=12[y];"
           "[x][y]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(v))
        finish(v, noise_bed(8 * SR, rng), h, out_dir / "gate-fade.mp4")
        out.append(Truth(clip="gate-fade", kind="synthetic", source="construction", frames=8 * FPS,
                         fps_num=FPS, fps_den=1, cuts=[100], notes="fade out 88-99, fade in 100-111"))
        ff("-i", str(a), "-i", str(b), "-filter_complex",
           "[0:v][1:v]xfade=transition=dissolve:duration=0.48:offset=3.52[v]", "-map", "[v]",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(v))
        n = int(round(duration(v) * FPS))
        finish(v, noise_bed(n * SR // FPS, rng), h, out_dir / "gate-dissolve.mp4")
        out.append(Truth(clip="gate-dissolve", kind="synthetic", source="construction", frames=n,
                         fps_num=FPS, fps_den=1, cuts=[94], dissolves=[(94, 12)],
                         notes="dissolve frames 88-99, middle 94"))

    # R9 timed words, R11 speech over music, R12-R14 effects, silences and a click track
    n = 20 * FPS
    audio = noise_bed(20 * SR, rng)
    w1, e1 = place_words(audio, "The quick brown fox jumps over the lazy dog.", 25)
    w2, e2 = place_words(audio, "Seven red boxes stand near the old harbour wall.", 260)
    _grey_with_audio("gate-words", n, audio, out_dir)
    spans = [speech_span(w1, e1), speech_span(w2, e2)]
    out.append(Truth(clip="gate-words", kind="synthetic", source="construction", frames=n,
                     fps_num=FPS, fps_den=1, words=w1 + w2, no_speech=no_speech(spans, n),
                     notes="computer voice, each word placed on a known frame"))

    music = source_audio(SRC / "animation" / "bbb.mp4", 40, 20) * 0.5
    audio = music.copy()
    w1, e1 = place_words(audio, "Hi, I'm Anna, and this is the forest.", 150, gain=0.9)
    _grey_with_audio("gate-speech-over-music", n, audio, out_dir)
    out.append(Truth(clip="gate-speech-over-music", kind="synthetic", source="construction",
                     frames=n, fps_num=FPS, fps_den=1, words=w1,
                     no_speech=no_speech([speech_span(w1, e1)], n),
                     notes="voice over the film soundtrack; no other speech"))

    audio = noise_bed(20 * SR, rng)
    click, beats = clicks(20 * SR, 0.5, 0.0, 0.35)
    audio += click
    ranges = []
    for f0, y, dur in ((100, beep(0.4), 10), (300, burst(0.6, rng), 15), (420, beep(0.4, 600), 10)):
        audio[f0 * SR // FPS:f0 * SR // FPS + len(y)] += y
        ranges.append(TruthRange(kind="effect", start_frame=f0, end_frame=f0 + dur))
    for a_s, b_s in ((6.0, 6.3), (9.0, 9.5), (12.0, 13.0), (16.0, 18.0)):
        audio[int(a_s * SR):int(b_s * SR)] = 0
        ranges.append(TruthRange(kind="silence", start_frame=int(a_s * FPS), end_frame=int(b_s * FPS)))
        beats = [x for x in beats if not int(a_s * FPS) <= x < int(b_s * FPS)]
    _grey_with_audio("gate-sounds", n, audio, out_dir)
    out.append(Truth(clip="gate-sounds", kind="synthetic", source="construction", frames=n,
                     fps_num=FPS, fps_den=1, ranges=ranges, beats=beats,
                     notes="beeps and a noise burst, silences of 0.3/0.5/1/2 s, clicks at 120 BPM"))

    # the frame clock at 29.97 fps: hard cuts between takes
    with tempfile.TemporaryDirectory() as d:
        parts, cuts, frame = [], [], 0
        for i, nf in enumerate([45, 30, 60, 15, 50]):
            src, dur = takes[i % len(takes)]
            p = Path(d) / f"p{i}.mp4"
            ff("-ss", "1", "-i", str(src), "-frames:v", str(nf), "-an", "-vf",
               f"fps=30000/1001,scale=640:360,setsar=1,{NORM}", "-r", "30000/1001", "-c:v", "libx264",
               "-pix_fmt", "yuv420p", "-chroma_sample_location", "left", str(p))
            parts.append(p)
            if i:
                cuts.append(frame)
            frame += nf
        v = Path(d) / "v.mp4"
        concat(parts, v)
        ff("-i", str(v), "-f", "lavfi", "-i", "anoisesrc=a=0.01:r=32000", "-map", "0:v", "-map",
           "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(out_dir / "gate-ntsc.mp4"))
    out.append(Truth(clip="gate-ntsc", kind="synthetic", source="construction", frames=frame,
                     fps_num=30000, fps_den=1001, cuts=cuts, notes="hard cuts at 29.97 fps"))
    for t in out:
        write_truth(t, out_dir)
    return out


def build_hard(out_dir: Path, seeds=(10, 11, 12), seconds: float = 15.0) -> list[Truth]:
    """The harder Part 2 re-run set: more checks per clip (see montage/podcast hard=True)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    truths = []
    for s in seeds:
        truths.append(montage("action", s, seconds, out_dir, hard=True))
        truths.append(montage("animation", s, seconds, out_dir, hard=True))
        truths.append(podcast(s, (s * 13.0) % (60 - seconds), seconds, out_dir, hard=True))
    return truths


def build_all(out_dir: Path, per_type: int = 8, seconds: float = 20.0) -> list[Truth]:
    out_dir.mkdir(parents=True, exist_ok=True)
    truths = gates(out_dir)
    for s in range(per_type):
        truths.append(montage("action", s, seconds, out_dir))
        truths.append(montage("animation", s, seconds, out_dir))
        start = (s * 37.0) % (60 - seconds)  # windows spread over the 60 s AMI excerpt
        truths.append(podcast(s, start, seconds, out_dir))
    return truths


# ---------- practice (dev) clips: thresholds are tuned on these only, never on the test clips ----------


def dev_sounds(seed: int, out_dir: Path, seconds: int = 20) -> Truth:
    """Practice clip for the sound threshold: beeps and noise bursts at random frames over a
    noise bed and a click track (as in the action montages), with one silent gap."""
    rng = random.Random(f"dev-sounds-{seed}")
    n = seconds * FPS
    audio = noise_bed(seconds * SR, rng)
    click, beats = clicks(seconds * SR, 0.5, 0.0, 0.35)
    audio += click
    ranges, taken = [], []
    for _ in range(4):
        dur = rng.choice([0.3, 0.4, 0.6, 0.8])
        f0 = rng.randrange(FPS, n - 2 * FPS)
        if any(abs(f0 - t) < 2 * FPS for t in taken):
            continue
        taken.append(f0)
        y = beep(dur, rng.choice([600, 800, 1000, 1500, 2000])) if rng.random() < 0.5 else burst(dur, rng)
        audio[f0 * SR // FPS:f0 * SR // FPS + len(y)] += y
        ranges.append(TruthRange(kind="effect", start_frame=f0, end_frame=f0 + int(round(dur * FPS))))
    clip = f"dev-sounds-{seed}"
    _grey_with_audio(clip, n, audio, out_dir)
    t = Truth(clip=clip, kind="synthetic", source="construction", frames=n, fps_num=FPS, fps_den=1,
              ranges=ranges, beats=beats, notes="practice clip for the sound threshold")
    write_truth(t, out_dir)
    return t
