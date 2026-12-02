"""A fake Claude client for tests. Tests never call a paid API."""

import threading
import time
from types import SimpleNamespace as NS


class FakeClaude:
    """answers: a list of form instances, the string "refusal", exceptions, or callables
    (kwargs -> one of those). Each call pops the next answer."""

    def __init__(self, answers: list, sleep: float = 0.0, tokens=(1000, 200)):
        self.answers = list(answers)
        self.requests: list[dict] = []
        self.sleep = sleep
        self.tokens = tokens
        self._lock = threading.Lock()
        self.messages = NS(parse=self._parse)

    def _parse(self, **kw):
        with self._lock:
            self.requests.append(kw)
            a = self.answers.pop(0) if self.answers else None
        if self.sleep:
            time.sleep(self.sleep)
        if callable(a) and not isinstance(a, type):
            a = a(kw)
        if isinstance(a, Exception):
            raise a
        usage = NS(input_tokens=self.tokens[0], output_tokens=self.tokens[1],
                   cache_read_input_tokens=0, cache_creation_input_tokens=0)
        if a == "refusal":
            return NS(stop_reason="refusal", parsed_output=None, usage=usage)
        return NS(stop_reason="end_turn", parsed_output=a, usage=usage)
