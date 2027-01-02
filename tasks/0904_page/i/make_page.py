"""Task 0904i: the owner's page (index.html beside this file) from its texts and the pictures in img/ (``make_pictures.py``).
``~/venv/bin/python make_page.py``. Style and buttons are 0904b's (``../b``)."""

import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = (HERE.parent / "b" / "page.css").read_text("utf-8") + (":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.four{margin:.4rem 0 1rem;padding-left:1.1rem;"
                                                             "max-width:62rem}.four li{margin:.15rem 0}.scroll{overflow-x:auto}th.n{white-space:normal}td.n,th.n{padding-left:14px}figcaption b{color:var(--ink)}")
JS = (HERE.parent / "b" / "page.js").read_text("utf-8").replace('"0904b"', '"0904i"')
e = html.escape


def pic(name, title, words=""):
    alt = f"{title}: {words}" if words else title
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="960" height="600" loading="lazy" alt="{e(alt)}"></a>'
            f"<figcaption><b>{e(title)}</b>{'. ' + e(words) if words else ''}</figcaption></figure>")


def lines(meant, reached, without, after):
    """The owner's four lines (tasks/OWNER-PAGES.md)."""
    rows = (("Meant to reach", meant), ("Reached", reached), ("Not part of it", without), ("Next", after))
    return '<ul class="four">' + "".join(f"<li><b>{k}:</b> {v}</li>" for k, v in rows) + "</ul>"


OK = "it goes in as it is after your OK."


def part(n, title, four, cols, *pics):
    return (f'<section class="d" id="p{n}"><label class="h"><input type="checkbox" id="c{n}" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'{lines(*four)}<div class="{cols}">{"".join(pic(*p) for p in pics)}</div>'
            f'<input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


parts = [
    part(1, "Four put together", ("bridges and tunnels as you would meet them, with everything that stands round them.",
                                  "four scenes: an old town, a high valley, wide water and a new line. Stairs, fences, signs, drains and bushes are the app's own.",
                                  "trees and grass come from the plants step, not from the bridge. No trains stand on the tracks here.", OK), "two",
         ("old_town", "Old town", "Brick arches over a street, moss on the end wall"), ("old_town_grey", "The same without colour"),
         ("old_town_steel", "Old town, the steel one", "Track between two girders"), ("high_valley", "High valley", "A stone viaduct comes out of a tunnel"),
         ("wide_water", "Wide water", "A lattice bridge with its wire"), ("new_line", "New line", "Concrete, noise walls, a slanted tunnel mouth")),
    part(2, "Bridges of concrete, stone and brick", ("many more kinds than the one concrete bridge of before.", "six, each built as real ones are: bearings, joints, arch rings, end walls, drains.",
                                                     "the strength is not worked out. Which distances they carry are estimates.", OK), "two",
         ("concrete", "Concrete box bridge", "Most new lines"), ("beams", "Concrete beams", "Ready-made beams on columns"), ("brick_arch", "Brick arch", "Over a street in an old town"),
         ("stone_arch", "Stone arch", "Over a small river"), ("viaduct", "Viaduct of many arches", "High over a valley"), ("viaduct_grey", "The same without colour"),
         ("concrete_arch", "Concrete arch", "One wide arch over a deep valley")),
    part(3, "Bridges of steel and timber", ("steel bridges of all ages, riveted and welded, and a timber one.", "eight kinds.", "strength, as above.", OK), "two",
         ("girder", "Steel beams under the track"), ("half_through", "Track between two girders", "Where there is little height over a street"), ("truss", "Steel lattice bridge"),
         ("warren", "Welded lattice bridge"), ("warren_grey", "The same without colour"), ("bow", "Lattice bridge with a bent top"), ("steel_arch", "Steel arch over the track"),
         ("stayed", "Bridge on stay ropes", "For the widest water"), ("trestle", "Timber trestle", "Mine and forest lines"), ("trestle_grey", "The same without colour")),
    part(4, "Bridges that open for ships, and a small one under the dam", ("the lifting and the turning bridge you could not get before, and a way through for a brook.", "all three stand there, closed.",
                                                                          "they do not move yet. Their overhead line goes straight across, a real one has a gap.",
                                                                          "making them open in an animation is a task of its own, when you want it."), "two",
         ("lift", "Lift bridge"), ("swing", "Swing bridge"), ("culvert", "Box under the dam", "A pipe or a small brick arch is there too")),
    part(5, "Eight tunnel mouths", ("tunnels that look like their time and place.", "all eight. The two ends of a tunnel can differ.", "a station or a side tunnel inside.", OK), "two",
         ("mouth_wings", "Concrete with side walls"), ("mouth_stone", "Cut stone with pillars"), ("mouth_stone_grey", "The same without colour"), ("mouth_brick", "Brick horseshoe"),
         ("mouth_rock", "Hole in the rock"), ("mouth_hood", "Slanted tube", "For fast trains"), ("mouth_cover", "Covered cutting"), ("mouth_gallery", "Gallery against snow"),
         ("mouth_ramp", "Ramp under the street")),
    part(6, "The overhead line, from a passing train", ("the wire no longer goes through a tunnel's roof, its posts no longer stand in the walls.",
                                                        "in a tunnel the wire hangs low from the roof, on a lattice bridge from its frame. Tried with every sort of line the app has, on 3 km of track.",
                                                        "the masts in more detail (0904f2, waits for your OK).", OK), "two",
         ("train_bridge", "Onto the lattice bridge"), ("train_tunnel", "Into the tunnel")),
    part(7, "Few, Usual, Many", ("things beside a bridge that come by themselves, as many as you like.", "three steps. More only adds: what stood there stays. Nothing stands in a train's way, on a road or in the water.",
                                 "you cannot take away one single bush; the step is for the whole bridge.", OK), "three",
         ("amount_few", "Few"), ("amount_usual", "Usual"), ("amount_many", "Many")),
    part(8, "Fresh, used, old", ("a bridge that shows its age.", "rust, soot, moss, streaks and patches. Paint by others on the walls can be switched off.",
                                 "on stone, fresh and used look nearly the same.", OK), "three",
         ("care_fresh", "Fresh paint"), ("care_used", "Used"), ("care_old", "Old")),
]
rows = [r.split("|") for r in (HERE / "numbers.txt").read_text("utf-8").strip().splitlines()]
table = "".join("<tr>" + "".join(f'<t{"h" if k == 0 else "d"}{" class=n" if i else ""}>{e(c.strip())}</t{"h" if k == 0 else "d"}>' for i, c in enumerate(r)) + "</tr>" for k, r in enumerate(rows))
NUMBERS = f"""<section><h2>What it costs</h2><p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 simple parts, with a tunnel on the track too. A bridge of 200 m costs about what the short one
of before cost: a little more memory, and up to 0.3 s more to put it there. Your PC should be faster; that is an expectation, not a measurement.</p><div class="scroll"><table>{table}</table></div></section>
<section><h2>How it works in the app</h2><ul><li>Fresing &gt; Surroundings maker…, Outdoor, step 10 Railway tracks. Leave <b>The one that fits</b>, press <b>Put it on a track</b>, click on the track. The page says
which one it took and why.</li><li>Click the bridge, then its picture on the page, to take another kind. One that cannot carry the distance is refused, and the page says why.</li>
<li>Also mended: the slope of the dam no longer lies on the street beside a bridge.</li></ul></section>"""
TOP = lines("many kinds of railway bridge and tunnel in place of one of each, with what stands round them, and more real.",
            "17 kinds of bridge and 8 kinds of tunnel mouth. The app proposes the one that fits, and you can choose every one.",
            "the lift and the swing bridge do not move yet. Which distances fit, and how often things stand there, are estimates.",
            "after your OK it goes into the next version. What you remark on is mended first.")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Railway bridge kinds</title><meta name="claude:search" content="Pictures of 17 kinds of railway bridge and 8 kinds of tunnel mouth made by a rendering app: concrete, brick, stone, steel lattice, stay ropes, lift, swing, timber trestle. Also few to many plants and signs, and fresh to old paint. A person ticks what looks right, writes remarks and copies the line. A review page with large pictures, coloured and grey."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Railway bridges and tunnels of many kinds</h1><p>Tick what looks right to you, write a remark where something is off, press <b>Copy my picks</b> and paste the line in
the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in"><section>{TOP}</section>{''.join(parts)}{NUMBERS}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
