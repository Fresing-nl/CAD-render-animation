"""0865b, repeated by the reviewer with sentences of his own: rows on 'don't … list', plain steel, exact names, 'cover the …'."""
import sys, os; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)))
from fresing_render.core import look_words as L
N = ["BOOM", "BOOM COVER", "MAIN FRAME", "PEDESTAL", "HOOK", "SKID"]
for t in ("frame yellow, do not paint the boom, hook and pedestal green", "do not paint the hook green", "verf de giek, haak en sokkel niet groen", "please paint the steel frame blue", "steel frame: blue",
          "paint our steel frame and make it blue", "cover the boom with yellow paint", "skid green"):
    g = L.plan(t, [L.Part(n, n, "") for n in N])
    print(repr(t), "->", [((l.material + " " + l.colour).strip(), l.keys) for l in g.lines], "| said:", list(g.problems) + list(g.notes) + [l.says for l in g.lines if l.says] or "NOTHING")
