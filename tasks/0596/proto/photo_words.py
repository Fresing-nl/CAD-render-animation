"""Task 0596: adds the colour in plain words (the app's own ``colour_words.plain``: "Yellow", "Dark grey", "Dark blue")
to each row of photo_pick.json – a looser test than the exact RAL: does the photo at least get the colour family?

    ~/venv/bin/python photo_words.py <photo_pick.json>        (writes it back)
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from fresing_render.core import colour_words as C, ral  # noqa: E402

p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
for r in d["rows"]:
    if not r.get("seen_px"):
        continue
    r["plain_true"] = C.plain(ral.rgb_to_hex(ral.parse_colour(r["true"])[1]))
    for k in ("raw", "lit", "balanced"):
        r[k]["plain"] = C.plain(r[k]["hex"])
        r[k]["same_plain"] = r[k]["plain"] == r["plain_true"]
rows = [r for r in d["rows"] if r.get("seen_px")]
d["summary"] = {k: {"same_ral": sum(r[k]["same_ral"] for r in rows), "same_plain": sum(r[k]["same_plain"] for r in rows),
                    "de_median": sorted(r[k]["de_true"] for r in rows)[len(rows) // 2], "parts": len(rows)}
                for k in ("raw", "lit", "balanced")}
json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
print(json.dumps(d["summary"]))
