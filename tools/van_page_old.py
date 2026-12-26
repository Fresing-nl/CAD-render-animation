"""The page on which the owner looks at the two older vans (task 0887d): as ``van_page.py``, both vans on one page.

    ~/venv/bin/python tools/van_page_old.py tasks/0887_page/d

Reads ``img/*.jpg`` (made by ``tools/van_sheet.py``) and ``<van>_measures.json`` (``tools/van_measure_old.py``) in that folder. No picture of a real vehicle is on it, only links."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [p for p in (ROOT, os.path.join(ROOT, "tools")) if p not in sys.path]
import van_page as P  # noqa: E402

COMMONS = "https://commons.wikimedia.org/wiki/"
KEY = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'
READ = ("The real numbers were read from photographs: the camera of each photo was worked out from 40 to 50 points, then the outlines were read through it (within 5 to 8 mm). Ours were measured on the finished van. "
        "Asked: within 30 mm, and within 2° for a slope.")


def two(folder):
    pic = lambda names, cols="two": P.pictures(folder, names, cols)                                             # noqa: E731
    out = []
    for i, name, short in (("old", "The old working van", "o"), ("large_old", "The large van, ten years older", "c")):
        with open(os.path.join(folder, i + "_measures.json"), encoding="utf-8") as f:
            m = json.load(f)
        q = lambda *a, s=short: [(f"{s}_{n}", t) for n, t in a]                                                 # noqa: E731
        old = i == "old"
        face = [("lamp", "Lamp, grille, bumper"), ("behind", "Rear lamp, hinges, bumper"), ("screen", "Windscreen in its rubber, wipers" if old else "Windscreen, bonnet, wipers"), ("door", "Door window, mirror on its bow" if old else "Door window, mirror")]
        builds = ([("b1", "5.40 m, low roof"), ("b2", "5.40 m, high roof, windows all round"), ("b3", "4.84 m, crew van"), ("b4", "Pick-up, 5.40 m"), ("b5", "Pick-up with two rows of seats, 6.56 m"), ("b6", "With a box, 6.56 m")] if old else
                  [("b1", "5.25 m, low roof"), ("b2", "5.91 m, extra-high roof, windows all round"), ("b3", "6.94 m, crew van"), ("b4", "Pick-up"), ("b5", "Pick-up with two rows of seats, twin rear wheels"), ("b6", "7.34 m, high roof")])
        fronts = ([("f0", "As it comes: dark grey steel bumper, round lamps, black grille"), ("f1", "Chrome bumper with horns, square lamps, bright bars"), ("f2", "Light grey bumper with black caps, square lamps, painted grille"), ("f3", "Chrome bumper, round lamps, painted grille")] if old else
                  [("f0", "As it comes: grey bumper with fog lamps, black grille"), ("f1", "Painted bumper, lamps of its first years, five grey blades"), ("f2", "Bumper with steps, dark lamps with a row of lights, bright lines"), ("f3", "Painted bumper, dark lamps, black grille")])
        out += [
            (i, name, "Left: the shape there was. Right: the new one, from the same place in the same light. Click a picture to see it large.", pic(q(("before", "Before"), ("corner", "Now")))),
            (i + "_sides", name + ": from all sides", "", pic(q(("front", "Front"), ("side", "Side"), ("rear", "Rear corner"), ("back", "Rear")))),
            (i + "_close", name + ": close", "Badge, name, the grille's pattern and the light in the lamps are our own.", pic(q(*face))),
            (i + "_fronts", name + ": fronts to choose", "Bumper, headlamps and grille are chosen one by one; these are four of the ways they go together.", pic(q(*fronts))),
            (i + "_builds", name + ": lengths, roofs, builds", "Doors, screen and lamps are the same pieces on all of them; only the load space grows." + (" Closed: two lengths (4.84 and 5.40 m), two roofs; as a pick-up also 6.56 m." if old else " Four lengths (5.25, 5.91, 6.94 and 7.34 m), three roofs."), pic(q(("sizes", "Front to back: every length" + (", then the high roof" if old else ", and the three roofs"))), "one") + pic(q(*builds), "three")),
            (i + "_grey", name + ": grey, and at dusk", "One grey and a low sun: only the shape speaks. Below: lamps on.", pic(q(("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("dusk_corner", "Lamps on"), ("dusk_rear", "From behind")))),
            (i + "_table", name + ": measured", READ, KEY + f'<div class="two">{"".join(P.drawing(k, v) for k, v in m["lines"].items())}</div>' + P.glass(m) + "<h3>How far a piece stands before or behind its neighbour</h3>" + P.steps(m))]
    out.append(("levels", "Both: near and far", "The same van at the levels the app takes by distance: Close-up at most 200,000 triangles, Normal 60,000, Traffic 12,000, further away 1,500.",
                pic([("o_levels", "From the right: Close-up, Normal, Traffic, further away"), ("c_levels", "From the right: Close-up, Normal, Traffic, further away")])))
    intro = ("<p>Two vans drawn again: the <b>old working van</b> after the Volkswagen LT of 1975 to 1995, and the <b>large van of ten years ago</b> after the Volkswagen Crafter of 2006 to 2016. Proportions, glass, pillars and doors are the real ones'; "
             "badge, name, grille and the lamps' light are ours. Their paint is dull and a little faded, as on vans of that age.</p>"
             "<p>Tick what is good, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    links = [("Volkswagen LT, photos", COMMONS + "Category:Volkswagen_LT_(1st_generation)", " – the old working van"), ("LT 28 from the side", COMMONS + "File:Seitenansicht_VW_LT28_2024-08-22.jpg", " – measured from this one"),
             ("LT pick-ups", COMMONS + "Category:Volkswagen_LT_(1st_generation)_flatbed_trucks", ""), ("Volkswagen Crafter of 2006 to 2016, photos", COMMONS + "Category:Volkswagen_Crafter_(1st_generation)", " – the large van of ten years ago")]
    page = P.page("Two older vans", intro, out, links)
    return page.replace('"0887b"', '"0887d"')


def main(argv=None):
    folder = (argv or sys.argv[1:])[0]
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(two(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
