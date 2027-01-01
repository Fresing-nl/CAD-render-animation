"""The table of things for quays, ports and yards (task 1015d) in ``tasks/1015/YARD-THINGS.md``, written from the things themselves.

    ~/venv/bin/python tools/yard_things_table.py            # prints it
    ~/venv/bin/python tools/yard_things_table.py --write    # puts it in the note, between its two marks"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
NOTE = ROOT / "tasks" / "1015" / "YARD-THINGS.md"
A, B = "<!-- things: tools/yard_things_table.py -->", "<!-- /things -->"


def table() -> str:
    import bpy  # noqa: F401  (brings mathutils)
    from fresing_render.core import yard_things as G
    out = []
    for family in ("quay", "port", "yard", "traces"):
        ids = [t.id for t in importlib.import_module(f"fresing_render.core.yard_things.{family}").THINGS]
        out += [f"**{family}.py**", "", "| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for i in ids:
            t, a = G.things()[i], G.ask(i)
            q = G.info(a)
            size = " × ".join(f"{x:g}" for x in a["size"]) + ("" if t.least is None else " ↔")
            words = "; ".join(f"`{w}`: {', '.join(map(str, v))}" for w, v in t.choices.items()) or "–"
            out.append(f"| `{i}` | {size} | {words} | {q.at_wall} | {q.on} | {G.draw(a).triangles:,} | {G.draw(a, 'far').triangles} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    text = table()
    if "--write" in sys.argv:
        s = NOTE.read_text(encoding="utf-8")
        head, _, rest = s.partition(A)
        _, _, tail = rest.partition(B)
        NOTE.write_text(f"{head}{A}\n{text}{B}{tail}", encoding="utf-8")
    else:
        print(text)
