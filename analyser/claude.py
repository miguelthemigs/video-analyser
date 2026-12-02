"""One way to call Claude: a fixed form in, a parsed form (or a reason) out, and a cost log."""

import base64
import time
from pathlib import Path

import anthropic
from pydantic import BaseModel

from analyser.forms import CallLog
from analyser.pricing import cost_usd

EFFORT = "medium"  # the same for every call, so model comparisons are fair


def image_block(path: Path) -> dict:
    data = base64.standard_b64encode(Path(path).read_bytes()).decode()
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}}


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def make_client() -> anthropic.Anthropic:
    from dotenv import load_dotenv

    load_dotenv()
    return anthropic.Anthropic(max_retries=3)


def ask(client, model: str, system: str, content: list[dict], form: type[BaseModel], step: str,
        attempt: int) -> tuple[BaseModel | None, CallLog, str | None]:
    """Returns (answer, log, reason). reason is set when there is no usable answer: an API error,
    a refusal, a cut-off answer, or an answer that does not fit the form. No server-side model
    fallback: a silent switch of model would spoil the model comparison."""
    images = sum(1 for b in content if b.get("type") == "image")
    t0 = time.time()
    try:
        r = client.messages.parse(model=model, max_tokens=16000, output_config={"effort": EFFORT},
                                  system=system, messages=[{"role": "user", "content": content}],
                                  output_format=form)
    except anthropic.APIError as e:
        log = CallLog(step=step, model=model, input_tokens=0, output_tokens=0, images=images,
                      cost_usd=0.0, seconds=round(time.time() - t0, 2), attempt=attempt,
                      error=type(e).__name__)
        return None, log, f"API error: {type(e).__name__}: {str(e)[:200]}"
    except Exception as e:  # the answer did not validate against the form
        log = CallLog(step=step, model=model, input_tokens=0, output_tokens=0, images=images,
                      cost_usd=0.0, seconds=round(time.time() - t0, 2), attempt=attempt,
                      error=type(e).__name__)
        return None, log, f"answer does not fit the form: {str(e)[:200]}"
    u = r.usage
    tin = (u.input_tokens or 0) + (getattr(u, "cache_read_input_tokens", 0) or 0) + \
          (getattr(u, "cache_creation_input_tokens", 0) or 0)
    log = CallLog(step=step, model=model, input_tokens=tin, output_tokens=u.output_tokens or 0,
                  images=images, cost_usd=round(cost_usd(model, tin, u.output_tokens or 0), 6),
                  seconds=round(time.time() - t0, 2), attempt=attempt)
    if r.stop_reason == "refusal":
        return None, log, "refused"
    if r.stop_reason == "max_tokens":
        return None, log, "answer was cut off (max_tokens)"
    if r.parsed_output is None:
        return None, log, "no answer in the form"
    return r.parsed_output, log, None
