"""Writes web/src/types.ts from the Pydantic forms, so the screens can never drift from the backend
(design section 2). Run: uv run python -m analyser.typegen"""

from pathlib import Path

from pydantic import BaseModel

from analyser.forms import Timeline

OUT = Path(__file__).resolve().parent.parent / "web" / "src" / "types.ts"


def ts_type(s: dict) -> str:
    if "$ref" in s:
        return s["$ref"].rsplit("/", 1)[-1]
    if "anyOf" in s:
        return " | ".join(ts_type(x) for x in s["anyOf"])
    if "enum" in s:
        return " | ".join(f'"{v}"' for v in s["enum"])
    if "const" in s:
        return f'"{s["const"]}"'
    t = s.get("type")
    if t == "array":
        inner = ts_type(s.get("items", {}))
        return f"({inner})[]" if "|" in inner else f"{inner}[]"
    return {"string": "string", "integer": "number", "number": "number", "boolean": "boolean",
            "null": "null"}.get(t, "unknown")


def interface(name: str, s: dict) -> str:
    # These types describe the JSON the backend writes, and model_dump writes every field,
    # so a field with a default is still always there.
    lines = [f"  {k}: {ts_type(v)};" for k, v in s["properties"].items()]
    return f"export interface {name} {{\n" + "\n".join(lines) + "\n}\n"


def generate(model: type[BaseModel] = Timeline) -> str:
    schema = model.model_json_schema(mode="serialization")
    defs = {**schema.get("$defs", {}), model.__name__: schema}
    head = "// Generated from analyser/forms.py by analyser/typegen.py. Do not edit by hand.\n\n"
    return head + "\n".join(interface(n, d) for n, d in sorted(defs.items()))


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(generate())
    print(OUT)
