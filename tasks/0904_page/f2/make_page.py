"""Task 0904f2: the owner's page (index.html beside this file) from its texts, the app's own names of the things and the pictures in img/
(``masts.py``, ``things.py``). ``~/venv/bin/python make_page.py``. Style and buttons are 0904f's (``../f``)."""

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import rail_side_types as ST  # noqa: E402

CSS = (HERE.parent / "f" / "page.css").read_text("utf-8") + (
    ".four{margin:.4rem 0 1rem;padding-left:1.1rem;max-width:62rem}.four li{margin:.15rem 0}.all{margin-bottom:14px}"
    ".kind p{margin:.3rem 0 0}.kind b{font-weight:600}:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}")
JS = (HERE.parent / "f" / "page.js").read_text("utf-8").replace('"0904f"', '"0904f2"')
e = html.escape
GREY = "The same without colour"


def lines(meant, reached, without, after):
    """The owner's four lines (tasks/OWNER-PAGES.md)."""
    rows = (("Meant to reach", meant), ("Reached", reached), ("Not part of it", without), ("Next", after))
    return '<ul class="four">' + "".join(f"<li><b>{k}:</b> {e(v)}</li>" for k, v in rows) + "</ul>"


def pic(name, words, size=(1200, 750)):
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(words)}"></a>'
            f"<figcaption>{e(words)}</figcaption></figure>")


def kind(name, id):
    """A picture with the app's own plain name and sentence."""
    k = ST.KINDS[id]
    return (f'<figure class="kind"><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="640" height="400" loading="lazy" alt="{e(k.words)}"></a>'
            f"<figcaption><b>{e(k.words)}</b><p>{e(k.about)}</p></figcaption></figure>")


def small(name, words):
    return pic(name, words, (640, 400))


def row(cls, *p):
    return f'<div class="{cls}">' + "".join(p) + "</div>"


def part(n, title, four, *body):
    return (f'<section class="d" id="p{n}"><label class="h"><input type="checkbox" id="c{n}" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'{lines(*four)}{"".join(body)}<input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


OK = "after your OK it goes in as it is. What you remark on is mended first."
parts = [
    part(1, "Dutch mast", ("more detail on the masts, as you asked on 30 December.",
                           "concrete foot, base plate with bolts, a strap to the rail, number plate, warning sign, clamps at the beam, streaks where rain runs down.",
                           "a comparison with photos: I could not lay any beside it. Please judge by eye.", OK),
         row("two", pic("before_foot", "Before: what you saw on 28 December"), pic("nl_foot", "Now: the foot"), pic("nl_foot_grey", GREY),
             pic("nl_signs", "Number and warning sign"), pic("nl_beam", "How the wire hangs under the beam"), pic("nl_20m", "From 20 m"))),
    part(2, "German mast with an arm", ("the same for posts with an arm.", "tubes with clamps, insulators with their discs, ties, and the foot.",
                                        "the arms of Belgium, France, Britain and America have no picture here; they are made of the same pieces.", OK),
         row("two", pic("before_arm", "Before: what you saw on 28 December"), pic("de_arm", "Now: the arm"), pic("de_foot", "The foot"), pic("de_20m", "From 20 m"))),
    part(3, "Weights and switches", ("the parts that move or are worked by hand.", "wheel, ropes, weights with their guide and guard; a switch on the mast with its rod and box.",
                                     "the weights do not move with the temperature, and the switch does not open.", OK),
         row("two", pic("weights", "Weights that keep the wire tight"), pic("wheel", "Their wheel"), pic("switch_top", "A switch on top of the mast"),
             pic("switch_low", "Its box below"))),
    part(4, "Old lattice mast and tram mast", ("older and lighter masts too.", "angles, crossed bars and rivets on the old one; foot with its bolts and a number plate on the tram's.",
                                               "wooden and concrete masts.", OK),
         row("two", pic("old_foot", "Old lattice mast, the foot"), pic("old_beam", "Its lattice beam"), pic("tram_foot", "Tram mast"))),
    part(5, "Signals that change", ("signals at the right places that change in a film.",
                                    "six countries, on the side where each country has them, and a low signal for slow tracks. A signal can turn red behind a train.",
                                    "signals on a bridge over the tracks. The number box under the Dutch signal stays dark. Changing by a train is tried in numbers only; "
                                    "trains that you can see drive come with task 0905e.", OK),
         row("three", small("changes_stop", "Stop"), small("changes_caution", "Careful"), small("changes_go", "Go: the same signal later in the film")),
         row("two", pic("signal_NL", "Netherlands"), pic("signal_near_NL", "Close"), pic("signal_DE", "Germany"), pic("signal_near_DE", "Close")),
         row("three", small("signal_BE", "Belgium, left of the track"), small("signal_FR", "France, left"), small("signal_GB", "Britain, left"), small("signal_US", "America"),
             kind("low_signal", "low_signal"))),
    part(6, "Platforms", ("a platform where people can get on and off.",
                          "edge, line, ribbed strip for blind people, lamps, shelter, benches, stairs, railing; between two tracks too, and low ones for trams. No mast stands in one.",
                          "roofs over the whole platform, bridges and tunnels for walkers. The platform between two tracks has a slope at its end, no stairs. People on it are not there.", OK),
         row("two", pic("platform", "Two platforms"), pic("platform_grey", GREY), pic("platform_edge", "The edge with its strip"), pic("platform_track", "From the track"),
             pic("platform_back", "From behind, with stairs"), pic("island", "Between two tracks, in a bend"), pic("tram_stop", "A tram stop"))),
    part(7, "Boards, boxes and cables", ("the small things that stand along every line.", "seven of them. The app puts them down by itself, by what the track is for.",
                                         "stop boards and boards before a crossing. Crossings are task 0904e.", OK),
         row("all", kind("km", "km"), kind("speed", "speed"), kind("balise", "balise"), kind("cabinet", "cabinet"), kind("house", "house"), kind("km", "trough"),
             kind("end_board", "end_board"))),
    part(8, "Fences and noise walls", ("something along the line that keeps people out or the noise in.", "four fences and five noise walls, as long and as high as you want.",
                                       "gates and doors in them, climbing plants, graffiti.", OK),
         row("all", *(kind(k, k) for k in (*ST.FENCES, *ST.WALLS)))),
    part(9, "All together", ("a whole station with sidings, put down by the app.", "only the platform was placed by hand. Everything else stands there by itself, and each piece can be moved, "
                             "added or taken away.", "the buttons: you cannot do this in the app yet. They come on the page of the tracks, task 0904c's.", OK),
         row("two", pic("yard", "From above"), pic("yard_low", "From lower down"))),
]
rows = "\n".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{e(c.strip())}</td>' for i, c in enumerate(r.split("|"))) + "</tr>"
                 for r in (HERE / "numbers.txt").read_text("utf-8").strip().splitlines())
tail = f"""<section><h2>What it costs</h2><p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 simple parts.</p>
<table><tr><th></th><th class="n">1 km</th><th class="n">25 km</th></tr>
{rows}</table></section>
<section><h2>Good to know</h2><ul><li>The small parts are drawn only close to the camera. From farther away the masts are as simple as before.</li>
<li>Many sizes come from open sources, the others are estimates; the list says which.</li>
<li>It looks right, but it is no design tool: nothing here is worked out for strength or safety.</li></ul></section>"""
TOP = lines("masts with more detail, and everything that stands beside a track: signals, boards, platforms, fences, noise walls.",
            "all of it, in the nine parts below.",
            "buttons in the app. I could not compare with real photos.",
            "after your OK it goes into the app; then the page of the tracks gets its buttons.")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Beside the track</title>
<meta name="claude:search" content="Pictures of what stands beside a railway in a rendering app: overhead line masts in detail, signals that change, platforms, boards, cabinets, fences, noise walls. A person ticks what looks right, writes remarks and copies the picks.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Beside the track</h1><p>Masts in more detail, signals, platforms, fences. Tick what looks right to you, write a remark where something is off,
press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in"><section>{TOP}</section>{''.join(parts)}{tail}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
