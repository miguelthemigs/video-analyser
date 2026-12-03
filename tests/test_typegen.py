"""The screens' TypeScript types are generated from the Python forms and must not drift."""

from analyser.typegen import OUT, generate


def test_types_ts_matches_the_forms():
    assert OUT.read_text() == generate(), "run: uv run python -m analyser.typegen"
