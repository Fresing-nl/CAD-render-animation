"""Task 0904f: the owner's page (index.html beside this file) from its texts, the app's own names of the kinds and the pictures in img/.
``~/venv/bin/python make_page.py``."""

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import rail_wire_types as WT  # noqa: E402

CSS = (HERE / "page.css").read_text("utf-8") + """
.kind p{margin:.3rem 0 0}.kind b{font-weight:600}.all{margin-bottom:14px}"""
JS = (HERE / "page.js").read_text("utf-8")
e = html.escape


def pic(name, words, wide=True):
    w, h = (1200, 750) if wide else (640, 400)
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{e(words)}"></a>'
            f"<figcaption>{e(words)}</figcaption></figure>")


def kind(k):
    return (f'<figure class="kind"><a href="img/kind_{k.id}.jpg"><img src="img/kind_{k.id}.jpg" width="640" height="400" loading="lazy" alt="{e(k.words)}"></a>'
            f"<figcaption><b>{e(k.words)}</b><p>{e(k.about)}</p></figcaption></figure>")


def part(n, title, text, body):
    return (f'<section class="d" id="p{n}"><label class="h"><input type="checkbox" id="c{n}" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{text}</p>{body}<input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


def row(cls, *p):
    return f'<div class="{cls}">' + "".join(p) + "</div>"


parts = [
    part(1, "The Dutch line", "Steel gates over both tracks, two contact wires, a wire above that carries them, a thick feeder wire along the top. "
         "This is what a main line in the Netherlands gets by itself.",
         row("two", pic("main_eye", "At eye height"), pic("main_arm", "How the wire hangs under the gate"), pic("main_foot", "The foot of a post"),
             pic("main_grey", "The same without colour"))),
    part(2, "A train can touch the wire", "The app knows at every metre how high the wire is and how far left or right it lies. The red bow is only a test piece; "
         "it always touches. The wire swings left and right on purpose, as real ones do, so that a train's bow wears evenly.",
         '<div class="one"><video src="img/ride.mp4" poster="img/ride.jpg" width="800" height="450" controls loop muted playsinline '
         'aria-label="A red bow runs along under the wire"></video></div>' + row("two", pic("bow", "Eight places along the track"), pic("weights", "Every 1.4 km a wire ends: weights keep it tight"))),
    part(3, "Posts with an arm", "For lines where each track has its own post. In a bend the posts stand closer together and the wire is pulled outwards.",
         row("two", pic("arm_close", "The arm, close"), pic("bend", "In a bend"), pic("arm_grey", "The same without colour"))),
    part(4, "Turnouts and stations", "At a turnout the wire of the second track begins by itself. Over many tracks side by side the app makes one wide gate, or wires "
         "from post to post, as each country does.",
         row("two", pic("turnout", "At a turnout: two wires at one gate"), pic("turnout_close", "The same, close"), pic("station", "Six tracks, a wide gate"),
             pic("station_ropes", "Six tracks, wires across instead of a gate"))),
    part(5, "All kinds of overhead line", f"All {len(WT.LINES)} in the list, with the name the app will show. Which one is usual follows from the country and what the track is for; "
         "you can take any other.", row("all", *(kind(k) for k in WT.LINES.values()))),
    part(6, "Third rail", "For metros and some railways without a wire. At a turnout it stops, or goes on at the other side.",
         row("two", *(kind(k) for k in WT.THIRDS.values()), pic("third_turnout", "At a turnout"))),
    part(7, "Changed by hand", "A post can be moved, taken away or added. The wire, the arms and the track beside it follow.",
         row("three", pic("hand_1", "As the app puts them", False), pic("hand_2", "The nearest pair of posts moved 22 m", False), pic("hand_3", "The same pair taken away", False))),
    part(8, "Colour and age", "Zinc, green and grey steel; new, used and old.",
         row("three", pic("colour_zinc", "Zinc, used", False), pic("colour_green", "Green, old", False), pic("colour_grey", "Grey, used", False))),
    part(9, "From the air", "Five kilometres of double track with a yard.", row("one", pic("air", "From 34 m up"))),
]
rows = "\n".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{e(c.strip())}</td>' for i, c in enumerate(r.split("|"))) + "</tr>"
                 for r in (HERE / "numbers.txt").read_text("utf-8").strip().splitlines())
tail = f"""<section><h2>What it costs</h2><p>Measured on the 4-core test machine without a graphics card, beside a project of 25,000 parts.</p>
<table><tr><th></th><th class="n">1 km</th><th class="n">25 km</th></tr>
{rows}</table></section>
<section><h2>Not there yet</h2><ul><li>There is no button in the app yet: task 0904c.</li>
<li>Signals, platforms, buffer stops, fences and noise walls come next, as a task of their own (0904f2).</li>
<li>In a turnout the rails still run through each other, and the ballast there shows black patches. For these pictures I took the black patches out by hand; task 0904d makes the turnouts anew.</li>
<li>Many sizes come from open sources, the others are estimates. The pictures were not laid beside photos of real lines; please judge them by eye.</li>
<li>It looks right, but it is no design tool: nothing here is worked out for strength or safety.</li></ul></section>"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Overhead line</title>
<meta name="claude:search" content="Pictures of railway overhead lines and third rails made by an app: gates, posts with arms, turnouts, stations, trams. A person ticks what looks right, writes remarks and copies the picks.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<header class="band top"><div class="in"><h1>Overhead line and third rail</h1><p>The posts, arms and wires above a track, put there by the app itself. Tick what looks right to you, write a remark
where something is off, press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in">{''.join(parts)}{tail}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
missing = [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()]
print(len(page), "characters; missing pictures:", missing or "none")
