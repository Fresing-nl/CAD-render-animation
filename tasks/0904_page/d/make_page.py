"""Task 0904d: the owner's page (index.html beside this file) from its texts, ``core/rail_kinds.py`` and the pictures in img/.
``~/venv/bin/python make_page.py``."""

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import rail_kinds as RK  # noqa: E402

CSS = (HERE / "page.css").read_text("utf-8")
JS = (HERE / "page.js").read_text("utf-8")
e = html.escape


# the ways a train can take, as a sketch: grey = the tracks, blue = the ways between them (0 0 200 50)
X = ["M0 40 L200 10", "M0 10 L200 40"]
SKETCH = {
    "turnout": (["M0 35 H200"], ["M60 35 C100 35 120 10 200 10"]), "fast": (["M0 35 H200"], ["M30 35 C110 35 150 20 200 14"]),
    "wye": (["M0 25 H60"], ["M60 25 C100 25 130 8 200 8", "M60 25 C100 25 130 42 200 42"]),
    "three_way": (["M0 25 H200"], ["M50 25 C90 25 120 6 200 6", "M50 25 C90 25 120 44 200 44"]),
    "crossover": (["M0 10 H200", "M0 40 H200"], ["M50 40 C85 40 115 10 150 10"]),
    "scissors": (["M0 10 H200", "M0 40 H200"], ["M50 40 C85 40 115 10 150 10", "M50 10 C85 10 115 40 150 40"]),
    "crossing": (X, []), "single_slip": (X, ["M20 37 C80 28 120 28 180 37"]),
    "double_slip": (X, ["M20 37 C80 28 120 28 180 37", "M20 13 C80 22 120 22 180 13"]),
    "tram": (["M0 38 H200"], ["M60 38 C105 38 125 25 130 4"]),
    "gauntlet": (["M0 8 H30 C60 8 60 22 80 22 H120 C140 22 140 8 170 8 H200", "M0 42 H30 C60 42 60 28 80 28 H120 C140 28 140 42 170 42 H200"], []),
}


def sketch(k):
    if k not in SKETCH:
        return ""
    a, b = SKETCH[k]
    return ('<svg class="s" viewBox="-4 0 208 50" aria-hidden="true">' + "".join(f'<path d="{d}"/>' for d in a) + "".join(f'<path class="w" d="{d}"/>' for d in b) + "</svg>")


def pic(name, words, wide=True, title="", more=""):
    w, h = (1200, 750) if wide else (960, 600)
    head = f"<b>{e(title)}</b>" if title else ""
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(title or words)}"></a>'
            f"<figcaption>{head}{more}{e(words)}</figcaption></figure>")


def part(n, title, text, body):
    return (f'<section class="d" id="p{n}"><label class="h"><input id="c{n}" type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{text}</p>{body}<input id="r{n}" type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


def two(*p):
    return '<div class="two">' + "".join(p) + "</div>"


def kind(i, k):
    moves = f" What moves: {k.moves}." if k.moves else "" if "nothing moves" in k.words else " Nothing moves."
    return pic(k.id, k.words + moves, False, f"4.{i} · {k.name}", sketch(k.id))


kinds = "".join(kind(i, k) for i, k in enumerate(RK.KINDS.values(), 1))
STOPS = {"rails": "buffer", "timber": "stop_timber", "frame": "stop_frame", "block": "stop_block", "sand": "stop_sand", "shoes": "stop_shoes"}
things = pic("turnout_hand", "Moved by hand. The weight holds the blades on their side; the lantern turns with them and shows which way they lie.", False,
             "Hand lever and lantern") + "".join(pic(STOPS[k], w, False, n) for k, (n, w) in RK.THINGS.items() if k in STOPS)
parts = [
    part(1, "The clip: blades going over", "Eight seconds. First the scissors crossover, then the double slip; each goes over and back. Look at the rod between the two blades, "
         "and whether the blade lies tight against the rail at the end.",
         '<div class="one"><video src="img/blades.mp4" poster="img/blades.jpg" width="960" height="540" controls loop muted playsinline '
         'aria-label="The blades of a scissors crossover and a double slip going over"></video></div>'),
    part(2, "Scissors crossover from close by", "Two tracks side by side, and a train can change over either way in one short place.",
         two(pic("scissors_blades", "The blades of one end, with the machine that moves them"), pic("scissors_frogs", "The middle, where all rails cross"),
             pic("scissors_eye", "Along the track"), pic("scissors_grey", "The same without colour"))),
    part(3, "Double slip from close by", "Two tracks cross, and a train can also change over, on both sides.",
         two(pic("slip_blades", "Four blades side by side at one end"), pic("slip_middle", "The middle"), pic("slip_eye", "Along the track"),
             pic("slip_grey", "The same without colour"))),
    part(4, "Every kind there is", f"All {len(RK.KINDS)} kinds, each with its plain name and what it is for. These names and pictures will stand in the list you pick from "
         "in the app. The sketch shows the ways a train can take: "
         "grey the tracks, blue the ways between them. Is a name unclear? Write its number and a better word.",
         f'<div class="all">{kinds}{pic("crossing_square", "Crossings work at any angle.", False, "The crossing, steeper")}'
         f'{pic("turnout_concrete", "The larger ones lie on long concrete sleepers.", False, "The turnout, longer, on concrete")}</div>'),
    part(5, "What can stand beside it", "The app puts there what is usual for the kind of track; you can change it for each turnout.", f'<div class="all">{things}</div>'),
]
NUMBERS = """<section><h2>What was checked</h2><p>A calculated wheel rolled over every kind, both ways: it never touches where it should not and never drops into a gap that is too wide.</p>
<p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 parts:</p>
<table><tr><th></th><th class="n">time</th></tr>%ROWS%</table>
<p>On your PC this will be shorter; that is an expectation, not a measurement.</p></section>
<section><h2>Not there yet</h2><ul><li>There is no button in the app yet: that is task 0904c.</li><li>A turnout where a wide and a narrow track part is not made; it is very rare.</li>
<li>Sizes marked as estimates in 0904p's list are still estimates. The pictures were not laid beside photos of real turnouts; please judge them by eye.</li></ul></section>"""
rows = (HERE / "numbers.txt").read_text("utf-8").strip().splitlines()
NUMBERS = NUMBERS.replace("%ROWS%", "\n".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{e(c.strip())}</td>' for i, c in enumerate(r.split("|"))) + "</tr>" for r in rows))
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Turnouts and crossings</title>
<meta name="claude:search" content="Review page for railway turnouts and crossings in Fresing Render: a clip of blades going over, close-up renders of a scissors crossover and a double slip, and a picture with a plain name for every kind. Tick what looks right, write remarks, copy the picks.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Turnouts and crossings: how they look and move</h1><p>Tick what looks right to you, write a remark where something is off,
press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in">{''.join(parts)}{NUMBERS}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
