from pathlib import Path

import pytest

from tests.clips.make_clips import make_clips

OUT = Path(__file__).parent / "clips" / "out"


@pytest.fixture(scope="session")
def clips() -> dict[str, Path]:
    return make_clips(OUT)
