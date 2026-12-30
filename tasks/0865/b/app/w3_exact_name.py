"""0865b: the guide (3 Looks > Describe the looks): "A part called just what you wrote is taken alone". And: a wish for steel parts."""
import sys, os; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)))
from fresing_render.core import look_words as L
for names, t in ((["SPINDLE", "SPINDLE HOUSING"], "spindle yellow"), (["PEDESTAL", "MAIN FRAME"], "pedestal yellow"), (["SKID", "MAIN FRAME", "BOOM"], "skid yellow"), (["MAIN FRAME", "SKID"], "skid yellow, frame grey"),
                 (["HATCH", "SIDE COVER"], "hatch yellow"), (["HOOD", "SIDE COVER"], "hood yellow"), (["MAIN FRAME"], "steel frame red"), (["MAIN FRAME"], "steel frame, red"), (["MAIN FRAME"], "paint the steel frame")):
    g = L.plan(t, [L.Part(n, n, "") for n in names]); print(names, repr(t), "->", [((l.material + " " + l.colour).strip(), l.keys) for l in g.lines], "| said:", g.problems + g.notes + [l.says for l in g.lines if l.says] or "NOTHING")
