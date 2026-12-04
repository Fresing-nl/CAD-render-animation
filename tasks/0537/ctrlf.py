"""Task 0537: how many times a reader presses Enter in the browser's Ctrl+F before reaching the right section today.

    ~/venv/bin/python tasks/0537/ctrlf.py <index.json from build_proto.py index> tasks/0537/queries.json
Counts the hits of the typed words (as the browser does: the exact text, any case) in the page's text before the first
hit inside one of the wanted sections. "-" = the browser finds nothing (a typo, or words that never stand together).
"""
import json
import sys

secs = json.load(open(sys.argv[1], encoding="utf-8"))
rows = []
for q, want in json.load(open(sys.argv[2], encoding="utf-8")):
    n, found = 0, None
    for s in secs:
        text = (s["t"] + " " + s["x"]).lower()
        c = text.count(q.lower())
        if s["id"] in want and c:
            found = n + 1
            break
        n += c
    total = sum((s["t"] + " " + s["x"]).lower().count(q.lower()) for s in secs)
    rows.append((q, found, total))
    print(f"{q:28s} Enter presses: {found if found else '-':>4}   hits in the guide: {total}")
ok = [r for r in rows if r[1]]
print(f"found: {len(ok)}/{len(rows)}; first hit right: {sum(1 for r in ok if r[1] == 1)}; median presses when found: "
      f"{sorted(r[1] for r in ok)[len(ok) // 2]}")
