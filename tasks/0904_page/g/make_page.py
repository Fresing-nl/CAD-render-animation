"""Task 0904g: the owner's page (index.html beside this file) from its texts and the pictures in img/ (``make_pictures.py``).
``~/venv/bin/python make_page.py``. Style and buttons are 0904b's (``../b``)."""

import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = (HERE.parent / "b" / "page.css").read_text("utf-8") + ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}.four{margin:.4rem 0 1rem;padding-left:1.1rem;max-width:62rem}.four li{margin:.15rem 0}"
JS = (HERE.parent / "b" / "page.js").read_text("utf-8").replace('"0904b"', '"0904g"')
e = html.escape


def pic(name, words):
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="960" height="600" loading="lazy" alt="{e(words)}"></a>'
            f"<figcaption>{e(words)}</figcaption></figure>")


def lines(meant, reached, without, after):
    """The owner's four lines (tasks/OWNER-PAGES.md)."""
    rows = (("Meant to reach", meant), ("Reached", reached), ("Not part of it", without), ("Next", after))
    return '<ul class="four">' + "".join(f"<li><b>{k}:</b> {v}</li>" for k, v in rows) + "</ul>"


FOUR = {
    1: ("a bridge for the most usual case, over a road or a dip.", "that, for one track or several side by side. The app lifts a track that lies too low over a street.",
        "a road that goes over the track.", "it goes in as it is after your OK."),
    2: ("an older steel bridge on beams.", "that, in two sorts: open on timbers, or closed with stones.", "rivets and bolts one by one.", "it goes in as it is after your OK."),
    3: ("a big steel bridge the train drives through, for wide water.", "that, short and long. It reaches past a river's banks by itself.",
        "a bridge that lifts or turns. If you drag an end back into a river's bank, the track hangs in the air there.", "the lifting or turning one, as a task of its own, when you want it."),
    4: ("a tunnel the train goes into, into the dark.", "that, for one or two tracks, in stone, brick or concrete, with its hill cut open for it.", "lamps, signs and niches inside.",
        "it goes in as it is after your OK."),
    5: ("upright walls where a slope has no room.", "that, beside a track in a cutting and on a dam, on one side or both.", "walls away from a track.", "it goes in as it is after your OK."),
    6: ("a dam or a cutting that is not bare grass.", "drains at the foot and stairs down the slope.", "bushes and fences beside the track.", "it goes in as it is after your OK."),
    7: ("a track in a workshop hall, with a pit and spare wheels.", "that, and a door where the track goes through the wall.",
        "the pit opens only the floor of the app's own hall or studio, not of your own model. Lifting jacks are not there.", "it goes in as it is after your OK."),
    8: ("a quay with tracks and the rails of a port crane.", "the rails with their stops, at the distance you set, beside tracks in paving.", "the port crane itself.",
        "it goes in as it is after your OK."),
}


def part(n, title, text, *pics):
    return (f'<section class="d" id="p{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{text}</p>{lines(*FOUR[n])}<div class="two">{"".join(pic(*p) for p in pics)}</div>'
            f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


GREY = "The same without colour"
parts = [
    part(1, "Concrete bridge", "The usual one over a road, a dip or another track. One bridge carries all tracks that run side by side.",
         ("concrete_eye", "From the valley"), ("concrete_eye_grey", GREY), ("concrete_end", "Where it meets the dam"), ("concrete_track", "Along the track"),
         ("road_eye", "Over a street: the app lifted the track until a truck fits under it")),
    part(2, "Steel beam bridge", "Two steel beams under the rails, on timbers with a second pair of rails inside. Or a closed deck with stones on it.",
         ("girder_eye", "On timbers, green"), ("girder_eye_grey", GREY), ("girder_under", "From below"), ("girder_track", "Along the track"),
         ("trough_eye", "Closed deck with stones, blue")),
    part(3, "Steel lattice bridge", "The train drives through a steel frame. For wide water.",
         ("truss_eye", "One span of 100 m"), ("truss_eye_grey", GREY), ("truss_in", "From the driver's place"), ("truss_near", "Where it stands on the bank"),
         ("river_eye", "Short, over a river")),
    part(4, "Tunnel", "The portal stands in the hill, behind it a real tube. The train goes into the dark and comes out at the other end.",
         ("tunnel_eye", "Two tracks, natural stone"), ("tunnel_eye_grey", GREY), ("tunnel_in", "Just inside"), ("tunnel_far", "In its hill"),
         ("tunnel_brick", "One track, brick"), ("tunnel_concrete", "One track, concrete")),
    part(5, "Retaining walls", "Upright walls where there is no room for a slope, in a cutting or on a dam, on one side or both.",
         ("wall_cut", "Brick walls in a cutting"), ("wall_cut_grey", GREY), ("wall_dam", "A concrete wall on a dam")),
    part(6, "Drains and stairs", "What a dam or a cutting really has: a ditch or gutter at its foot, stairs down the slope.",
         ("bank_cut", "In a cutting"), ("bank_dam", "On a dam"), ("bank_dam_grey", GREY)),
    part(7, "Track in a hall", "An inspection pit with lamps and steps, stands with spare wheels, and a door where the track goes through the wall.",
         ("hall_in", "Pit and wheel stands"), ("hall_in_grey", GREY), ("pit_in", "Down in the pit"), ("stands_near", "Wheels on their stand"),
         ("hall_out", "The door, from outside")),
    part(8, "Track on a quay with a port crane's rails", "Two tracks in paving; beside them the thick rails a port crane drives on, with stops at the ends. The distance can be set. "
         "The crane itself is not in this task.",
         ("port_eye", "Along the quay"), ("port_eye_grey", GREY), ("port_near", "The stop at the rail's end")),
]
rows = [r.split("|") for r in (HERE / "numbers.txt").read_text("utf-8").strip().splitlines()]
table = "".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{e(c.strip())}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
NUMBERS = f"""<section><h2>What it costs</h2><p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 simple parts.</p>
<table>{table}</table><p>On your PC with its graphics card pictures will be faster; that is an expectation, not a measurement.</p></section>
<section><h2>Good to know</h2><ul><li>In the app: Fresing &gt; Surroundings maker…, Outdoor, step 10 Railway tracks. Pick a picture, press <b>Put it on a track</b>, click on the track. Drag its ends in the view.</li>
<li>Not in this task: a bridge that lifts or turns, and a road over a track.</li>
<li>The pit opens the floor of the app's own hall or studio. It does not cut your own model.</li>
<li>Most sizes are estimates; no search gave them. The list says which: <code>tasks/0904/REF-track.md</code>, part 7. No strength is worked out.</li></ul></section>"""
TOP = lines("a railway that can cross roads and water, go through a hill, and end in a hall or on a quay.",
            "all eight parts below can be put on a track with one click and changed afterwards.",
            "a bridge that lifts or turns, a road over a track, the port crane. Most sizes are estimates: no search gave them.",
            "after your OK it goes into the next version. What you remark on is mended first.")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Railway bridges and tunnels</title><meta name="claude:search" content="Pictures of eight things a railway track can get in a rendering app: concrete, steel beam and lattice bridges, tunnel, retaining walls, drains and stairs, a hall with an inspection pit, a quay with a port crane's rails. A person ticks what looks right, writes remarks and copies the line. A review page with large pictures, coloured and grey."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Railway bridges, tunnels, hall and quay</h1><p>Eight things a track can get. Tick what looks right to you, write a remark where something is off,
press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in"><section>{TOP}</section>{''.join(parts)}{NUMBERS}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
