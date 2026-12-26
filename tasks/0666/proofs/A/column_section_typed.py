"""The page's Column section field is free text ('for example HEA 300'); a section the table does not know is
silently replaced by the size table's and no problem is said. And the roof lights' typed width is silently narrowed."""
from _common import MW, W, example, say

print("known sections:", sorted(W.SECTIONS)[:12], "…", len(W.SECTIONS))
for typed in ("HEA 300", "HEA300", "hea 300", "HEB 300", "IPE 300", "HEA 1000"):
    sc = example()
    MW.set_room(sc, "hall", column_section=typed)
    h, b, *_ = W._section(typed, 9.0)
    used = next((k for k, v in W.SECTIONS.items() if v[:2] == (h, b)), "?")
    said = [p for p in MW.problems(sc) if "section" in p.lower() or "column" in p.lower()]
    say("FOUND" if used != typed and not said else "fine",
        f"typed '{typed}': drawn as {used}; problems about it: {said or 'none'}")
sc = example()
MW.set_room(sc, "hall", roof_lights=2, light_width=8.0)
bands = W._light_bands
print("hall roof light width typed 8.0 m; the page field still shows:", MW.get(sc).room("hall").light_width)
