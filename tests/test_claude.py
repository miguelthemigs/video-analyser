from analyser.claude import ask, text_block
from analyser.forms import ShotDescription
from analyser.pricing import cost_usd
from tests.fakes import FakeClaude


def test_cost_opus():
    assert cost_usd("claude-opus-5-5", 1_000_000, 0) == 4.0
    assert cost_usd("claude-sonnet-5-5", 0, 1_000_000) == 10.0


def test_ask_refusal_gives_reason():
    form, log, reason = ask(FakeClaude(["refusal"]), "claude-opus-5-5", "s", [text_block("x")],
                            ShotDescription, "t", 1)
    assert form is None and reason == "refused" and log.input_tokens == 1000


def test_ask_counts_images():
    img = {"type": "image", "source": {}}
    _, log, _ = ask(FakeClaude(["refusal"]), "claude-opus-5-5", "s", [img, img, text_block("x")],
                    ShotDescription, "t", 1)
    assert log.images == 2
