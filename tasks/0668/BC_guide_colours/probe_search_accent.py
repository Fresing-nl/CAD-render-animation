"""0668 B+C: one accented letter finds 20 rows, one plain letter none (core/guide_search, the page and the app).

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_search_accent.py
"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import build_guide
from fresing_render.core import guide_search as GS
out = build_guide.build(os.path.join(tempfile.mkdtemp(), build_guide.GUIDE_FILE))
s = GS.Search(GS.read_page_index(open(out, encoding="utf-8").read()))
for q in ["e", "é", "ë", "è", "a", "ä", "ü", "ö", "ø", "x", "ĳ"]:
    r = s.find(q) if hasattr(s, "find") else s.search(q)
    print(repr(q), len(r), [getattr(x, "id", x)[:30] if not isinstance(x, dict) else x.get("id") for x in r[:3]])
print(repr(GS.tokens("é")) if hasattr(GS, "tokens") else "", repr(GS.words("é")) if hasattr(GS, "words") else "")
