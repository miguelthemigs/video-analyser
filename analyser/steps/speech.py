"""speech: Parakeet (parakeet-mlx) turns the audio into words with times, on the Mac."""

import re
from functools import lru_cache
from pathlib import Path

from analyser.clock import to_frame
from analyser.forms import VideoInfo, Word

MODEL = "mlx-community/parakeet-tdt-0.6b-v3"


@lru_cache(maxsize=1)
def _model():
    from parakeet_mlx import from_pretrained

    return from_pretrained(MODEL)


def _clean(text: str) -> str:
    return re.sub(r"^[^\w']+|[^\w']+$", "", text.strip())


def tokens_to_words(sentences, info: VideoInfo) -> list[Word]:
    """Join sub-word tokens into words. A token starting with a space starts a new word.
    A word starts at its first token's start and ends at its last token's end."""
    words: list[dict] = []
    for si, sent in enumerate(sentences):
        for tok in sent.tokens:
            text = tok.text
            new_word = text.startswith(" ") or not words or words[-1]["sentence"] != si
            if new_word:
                words.append({"text": text.strip(), "start": tok.start, "end": tok.end,
                              "sentence": si})
            else:
                words[-1]["text"] += text
                words[-1]["end"] = tok.end
    out = []
    for w in words:
        text = _clean(w["text"])
        if not text:
            continue
        start = to_frame(w["start"], info)
        end = max(start + 1, to_frame(w["end"], info))
        out.append(Word(id=f"w{len(out) + 1}", text=text, start_frame=start,
                        end_frame=min(end, info.frames), sentence=w["sentence"]))
    return out


def transcribe(run_dir: Path, info: VideoInfo) -> list[Word]:
    if not info.has_audio:
        return []
    result = _model().transcribe(str(Path(run_dir) / "audio.wav"))
    return tokens_to_words(result.sentences, info)
