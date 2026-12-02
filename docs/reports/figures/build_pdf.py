import sys, markdown, pathlib
src, out = sys.argv[1], sys.argv[2]
import re
text = pathlib.Path(src).read_text()
figdir = pathlib.Path(src).parent / "figures"
text = re.sub(r"FIG:([\w-]+)", lambda m: (figdir / f"{m.group(1)}.svg").read_text(), text)
body = markdown.markdown(text, extensions=["tables", "md_in_html", "fenced_code"])
css = """
@page { size: A4; margin: 16mm 17mm; }
body { font-family: -apple-system, "Helvetica Neue", Arial, sans-serif; font-size: 10.3pt; line-height: 1.45; color: #1f2328; }
h1 { font-size: 22pt; margin: 0 0 8px; padding-bottom: 6px; border-bottom: 1px solid #d8dee4; }
h2 { font-size: 15pt; margin: 0 0 8px; padding-bottom: 4px; border-bottom: 1px solid #d8dee4; }
p { margin: 0 0 8px; }
ul { margin: 0 0 8px; padding-left: 20px; } li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 4px 0 10px; font-size: 9.4pt; }
th, td { border: 1px solid #d0d7de; padding: 4px 7px; text-align: left; vertical-align: top; }
th { background: #f6f8fa; font-weight: 600; }
tr:nth-child(2n) td { background: #fbfcfd; }
code { font-family: ui-monospace, Menlo, monospace; font-size: 8.6pt; background: #f2f4f6; padding: 1px 4px; border-radius: 4px; }
em { color: #6b4e00; }
.page-break { break-after: page; }
.decision { border-left: 6px solid #d97706; background: #fff7ed; padding: 8px 14px; margin: 12px 0; border-radius: 4px; break-inside: avoid; }
.decision p { margin: 0; }
.decision p + p, .decision ul { margin-top: 6px; }
.decision ul { margin-bottom: 0; }
.decision strong:first-child { color: #9a3412; }
pre { background: #f6f8fa; border: 1px solid #d8dee4; border-radius: 6px; padding: 8px 10px; font-size: 8.4pt; line-height: 1.35; break-inside: avoid; white-space: pre-wrap; }
pre code { background: none; padding: 0; font-size: 8.4pt; }
.diagram { margin: 6px 0 10px; break-inside: avoid; }
.diagram svg { width: 100%; height: auto; }
h2 { break-after: avoid; }
table { break-inside: auto; } tr { break-inside: avoid; }

.compact { font-size: 9pt; line-height: 1.35; }
.compact p { margin: 0 0 5px; }
.compact table { font-size: 8.6pt; margin: 2px 0 8px; table-layout: fixed; }
.compact th, .compact td { padding: 2px 6px; }
.compact th:first-child, .compact td:first-child { width: 48%; }
.compact table, .compact p { break-inside: avoid; }

"""
title = sys.argv[3] if len(sys.argv) > 3 else "Video Analyser"
pathlib.Path(out).write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{css}</style></head><body>{body}</body></html>")
