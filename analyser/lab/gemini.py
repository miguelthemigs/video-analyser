"""The Gemini runner (Part 3): the whole clip goes to Gemini, which fills the same outputs as our
analyser. Gemini at its defaults (1 frame per second); its times are seconds, converted by code."""

import json
import os
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from analyser.forms import CallLog

MODEL = "gemini-4-carbon"
PRICE = (4.0, 20.0)  # $ per 1M tokens in / out (thinking counts as output), pricing page 2 Dec 2026

PROMPT = """You analyse a short video for a video editor. Fill the form:
- summary: a few sentences on what the video shows and says.
- shots: every shot (one continuous camera take between two cuts), in order, covering the whole
  video. For each: start and end time in seconds; location; subjects (who and what, with colours
  and counts when clear); action; framing (close-up, medium or wide); every piece of readable text
  on screen, copied exactly; speaker ("on-screen person" if a person seen in the shot speaks,
  "voiceover" if speech is heard but the speaker is not seen, "nobody" if nobody speaks).
- words: every spoken word, in order, with the time in seconds at which it starts.
- sounds: music and sound effects (not speech), each with start and end time in seconds.
Be as precise with times as you can."""


class GShot(BaseModel):
    start_s: float
    end_s: float
    location: str
    subjects: str
    action: str
    framing: Literal["close-up", "medium", "wide"]
    text_on_screen: list[str]
    speaker: Literal["voiceover", "on-screen person", "nobody"]


class GWord(BaseModel):
    text: str
    start_s: float


class GSound(BaseModel):
    kind: Literal["music", "effect"]
    label: str
    start_s: float
    end_s: float


class GeminiAnswer(BaseModel):
    summary: str
    shots: list[GShot]
    words: list[GWord] = Field(default_factory=list)
    sounds: list[GSound] = Field(default_factory=list)


def client():
    from dotenv import load_dotenv
    from google import genai

    load_dotenv()
    return genai.Client(api_key=os.environ["GOOGLE_AI_KEY"])


def run_gemini(c, video: Path, out_dir: Path) -> tuple[GeminiAnswer | None, CallLog, str | None]:
    from google.genai import types

    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    f = c.files.upload(file=str(video))
    try:
        while f.state and f.state.name == "PROCESSING":
            time.sleep(2)
            f = c.files.get(name=f.name)
        r = c.models.generate_content(
            model=MODEL, contents=[f, PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json",
                                               response_schema=GeminiAnswer))
    finally:
        try:
            c.files.delete(name=f.name)
        except Exception:
            pass
    u = r.usage_metadata
    tin = u.prompt_token_count or 0
    tout = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
    log = CallLog(step="gemini", model=MODEL, input_tokens=tin, output_tokens=tout, images=0,
                  cost_usd=round((tin * PRICE[0] + tout * PRICE[1]) / 1e6, 6),
                  seconds=round(time.time() - t0, 2), attempt=1)
    ans, reason = None, None
    try:
        ans = r.parsed if isinstance(r.parsed, GeminiAnswer) else GeminiAnswer.model_validate_json(r.text)
    except Exception as e:
        reason = f"answer does not fit the form: {str(e)[:200]}"
    (out_dir / "call.json").write_text(log.model_dump_json(indent=1))
    (out_dir / "raw.txt").write_text(r.text or "")
    if ans:
        (out_dir / "answer.json").write_text(ans.model_dump_json(indent=1))
    return ans, log, reason
