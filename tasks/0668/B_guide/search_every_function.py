"""0668 extra check: does the guide's own search find each function entry?

For every entry of the function list: search its title (what the owner calls it) in the built guide's index, the
way the page and the app search (core/guide_search.Search). Pass = the entry's guide anchor is among the first 3
results (the rule tests/data/guide_questions.json uses); also report top 10 and not found.
Run: ~/venv/bin/python tasks/0668/B_guide/search_every_function.py
"""
import collections, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import build_guide
from fresing_render.core import guide_search as GS
from fresing_render.core import functions as F

_t, body = build_guide.body_html(build_guide.read_source())
entries, _ = build_guide.index_entries(body)
ids = {e["id"] for e in entries}
alias = {e["id"]: e["alias"] for e in entries if "alias" in e}   # an anchor that is an alias lands on its section
s = GS.Search(entries)
res = collections.Counter()
rows = []
for fid, f in sorted(F.FUNCTIONS.items()):
    if not f.guide:
        res["no anchor"] += 1; rows.append(("no anchor", fid, f.title, "")); continue
    if f.guide not in ids:
        res["anchor not in index"] += 1; rows.append(("anchor not in index", fid, f.title, f.guide)); continue
    want = alias.get(f.guide, f.guide)
    got = [r.id for r in s.find(f.title, 10)]
    if want in got[:3]: res["top 3"] += 1; continue
    where = "top 10" if want in got else "not found"
    res[where] += 1
    rows.append((where, fid, f.title, f.guide + "  got: " + ", ".join(got[:3])))
print(dict(res), "of", len(F.FUNCTIONS))
for r in sorted(rows):
    print(" | ".join(r))
