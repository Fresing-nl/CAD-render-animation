"""Task 0904b: the owner's page (index.html beside this file) from its texts and the pictures in img/.
``~/venv/bin/python make_page.py``."""

import html
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import rail_types as RT  # noqa: E402

CSS = (HERE / "page.css").read_text("utf-8")
JS = (HERE / "page.js").read_text("utf-8")
e = html.escape


def pic(name, words, wide=True):
    w, h = (1200, 750) if wide else (640, 400)
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(words)}"></a>'
            f"<figcaption>{e(words)}</figcaption></figure>")


def part(n, title, text, body):
    return (f'<section class="d" id="p{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{text}</p>{body}<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


def two(*p):
    return '<div class="two">' + "".join(p) + "</div>"


def three(*p):
    return '<div class="three">' + "".join(p) + "</div>"


ages = "".join(pic(f"age_{k}_{a}", f"{w}, {b}", False) for a, b in (("new", "new"), ("used", "used"), ("old", "old"))
               for k, w in (("main", "Main line"), ("yard", "Old yard"), ("port", "Port")))
kinds = "".join(pic(f"kind_{k}", t.words, False) for k, t in RT.TYPES.items())
parts = [
    part(1, "The ride along the rail", "Five seconds, 1.5 m above the ground, a little faster than walking. Look at the stones and the sleepers: nothing should "
         "shimmer or jump. The real stones turn into a plain surface about 100 m away; that should not be visible.",
         '<div class="one"><video src="img/ride.mp4" poster="img/ride.jpg" width="800" height="450" controls loop muted playsinline '
         'aria-label="A ride along the main line"></video></div>'),
    part(2, "Main line on concrete sleepers", "Rails with the true outline, bright on top and rusty at the sides, clips and rubber pads, welds, real stones.",
         two(pic("main_eye", "At eye height"), pic("main_close", "Close"), pic("main_clip", "One fastening"), pic("main_grey", "The same without colour"))),
    part(3, "Old yard track on timber", "Bolted joints, baseplates, split sleepers that lie a little crooked, dirt and oil between the stones, weeds.",
         two(pic("yard_eye", "At eye height"), pic("yard_joint", "A bolted joint"), pic("yard_oil", "Dirt, oil and weeds"), pic("yard_grey", "The same without colour"))),
    part(4, "Port track in paving", "Grooved rails between concrete slabs, and a crane rail beside them.",
         two(pic("port_eye", "At eye height"), pic("port_close", "Rail and groove"), pic("port_crane", "Crane rail"), pic("port_grey", "The same without colour"))),
    part(5, "New, used, old", "Each of the three in the app's three ages. How bright the rail is and how much dirt and weeds there are can also be set by themselves.",
         f'<div class="three">{ages}</div>'),
    part(6, "From far away", "Five kilometres of double track with a yard, drawn from the same settings.",
         two(pic("far_air", "From 45 m up"), pic("far_high", "From 330 m up"))),
    part(7, "All other kinds of track", f"The same drawing for all {len(RT.TYPES)} kinds in the list.", f'<div class="all">{kinds}</div>'),
]
NUMBERS = """<section><h2>What it costs</h2><p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 parts.</p>
<table><tr><th></th><th class="n">no track</th><th class="n">1 km</th><th class="n">25 km</th></tr>
%ROWS%</table>
<p>On your PC with its graphics card these times will be shorter; that is an expectation, not a measurement.</p></section>
<section><h2>Not there yet</h2><ul><li>In a turnout only the long sleepers are right; the rails still run through each other: task 0904d.</li><li>There is no button in the app yet: task 0904c.</li>
<li>Sizes marked as estimates in 0904p's list are still estimates. The pictures were not laid beside photos of real track; please judge them by eye.</li></ul></section>"""
rows = (HERE / "numbers.txt").read_text("utf-8").strip().splitlines()
NUMBERS = NUMBERS.replace("%ROWS%", "\n".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{e(c.strip())}</td>' for i, c in enumerate(r.split("|"))) + "</tr>" for r in rows))
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Railway track</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Railway track: how it looks</h1><p>Three tracks first: a main line, an old yard, a port. Tick what looks right to you, write a remark where something is off,
press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large. Turnouts, signals and overhead line follow after your answer.</p></div></header>
<main class="band"><div class="in">{''.join(parts)}{NUMBERS}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in __import__("re").findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
