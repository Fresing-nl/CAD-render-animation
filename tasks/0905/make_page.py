"""The picture page of the trains (task 0905b): ``~/venv/bin/python tasks/0905/make_page.py`` reads ``tasks/0905_page/b/img`` and ``measured.json`` and writes ``index.html``.
The pictures: ``tools/train_sheet.py``; the numbers: ``--measure`` (tests/train_measure.py, half a minute)."""
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = os.path.join(ROOT, "tasks/0905_page/b")
MEASURED = os.path.join(PAGE, "measured.json")
if "--measure" in sys.argv:
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import train_measure as T
    json.dump({"sizes": T.table(), "steps": T.steps(), "wagon": T.table(T.wagon_sizes(), T.WAGON)}, open(MEASURED, "w"), indent=1)
got = json.load(open(MEASURED))
old = open(os.path.join(ROOT, "tasks/0883_page/b/index.html"), encoding="utf-8").read()                 # the same dress and the same answer bar
style, script = re.search(r"<style>.*?</style>", old, re.S)[0], re.search(r"<script>.*?</script>", old, re.S)[0].replace("0883b", "0905b")
esc = html.escape


def pic(name, text, cls=""):
    w, h = subprocess.check_output(["identify", "-format", "%w %h", os.path.join(PAGE, "img", name + ".jpg")], text=True).split()
    return f'<figure><a href="img/{name}.jpg"><img{cls} src="img/{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{esc(text)}"></a><figcaption>{esc(text)}</figcaption></figure>'


def grid(n, *pics):
    return f'<div class="g{n}">' + "".join(pic(*p) for p in pics) + "</div>"


mm = lambda x: f"{x:,}"                                                                                  # noqa: E731
WHERE = {"O": "published", "S": "standard", "P": "photo"}
def table(rows):
    """Real and drawn sizes beside one another."""
    out = ""
    for n, real, ours, off, src, _good in rows:
        r = mm(real) if isinstance(real, int) else f"at least {mm(real[0])}" if real[1] == 9999 else f"{mm(real[0])} – {mm(real[1])}"
        out += f"<tr><td>{esc(n)}</td><td class=n>{r}</td><td class=n>{mm(ours)}</td><td class=n>{'inside' if not isinstance(real, int) else f'{off:+d}' if off else '0'}</td><td>{WHERE[src]}</td></tr>"
    return f'<div class="t"><table><tr><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{out}</table></div>'


def links(*rows):
    return " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for u, t in rows)


steps = "".join(f"<tr><td>{esc(n)}</td><td class=n>{mm(ours)}</td></tr>" for n, ours, _least in got["steps"])
C = "https://commons.wikimedia.org/wiki/File:"
LOCO = ((C + "MRCE_193_850_m%C3%BCnchen_2013_2.JPG", "Corner, couplings, bogie"), (C + "RAILPOOL_193_803_Harburg.JPG", "Corner from the other side"), (C + "NS_Vectron.png", "From the side"))
WAGON = ((C + "Gueterwagen_Sgns-481.jpg", "Wagon from the side"), (C + "Containerzug_100_7207.jpg", "Container train from the corner"), ("https://en.wikipedia.org/wiki/Intermodal_container", "Containers"))
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905b – Goods locomotive and container wagon</title><meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905b – Goods locomotive and container wagon</h1><p>The locomotive you said yes to, now with a side that is not empty and everything you can choose on it, and the container wagon in the same look. Nothing to approve: tick what you like, or write what should change, and press Copy my answer.</p></div></header>
<main class="band"><div class="in"><section class="d" id="d1"><label class="h"><input type="checkbox" value="goods locomotive"><h2>The goods locomotive, with your remarks</h2></label>
<p>New: a large Fr emblem in the middle, joints between the sheets, a slight wave in them, small covers, the number, a name and small print behind the cab door.</p>
{pic("corner", "The standard, with the name Noorderlicht typed in")}
<h3>Three looks for the side</h3>{grid(3, ("side", "Covers – the standard"), ("gr_side", "Air grilles"), ("pl_side", "Plain"))}
<h3>What stands in the middle</h3><p>The Fr emblem, your own logo, a word you type, or nothing. White or dark by itself, whichever stands out on the paint.</p>{grid(2, ("wo_side", "A word"), ("door", "Number, name and small print"))}
<h3>Paint: twelve schemes, every colour free</h3>{grid(3, ("p_one_corner", "One colour"), ("p_front_corner", "Front in another colour"), ("p_stripe_corner", "Stripe along"), ("p_halves_corner", "Two halves"), ("p_works_corner", "Works, worn"), ("p_broad_corner", "Broad band"))}
<p>Your own company's colours and logo (brand kit) are one of the twelve.</p>
<h3>Other parts</h3>{grid(2, ("lamp", "Lamps: round – the standard"), ("au_lamp", "Lamps: slim"), ("coupling", "Buffers and screw coupling – the standard"), ("au_coupling", "Automatic coupler; both together is possible too"))}
<p>Also to choose: number (typed, or counting up when several stand in a train), one or both pantographs up, plough, boxes on the roof and under the floor, dirt.</p>
<h3>From all sides</h3>{grid(2, ("cab", "Cab from the corner"), ("face", "From the front"), ("rear", "The other end"), ("high", "From above"), ("low", "From a person's eye, close by"), ("panto_up", "One pantograph at the wire"))}
<h3>Lamps on, and the lighter shapes</h3>{grid(2, ("d_corner_dusk", "Dusk, driving forward: three white"), ("d_rear_dusk", "Two red behind"), ("near_cab", "Normal shape, used from about 15 m"), ("light_corner", "Traffic shape, used from about 70 m"))}
<label class="r">What should change?<input type="text" data-n="1"></label></section>
<section class="d" id="d2"><label class="h"><input type="checkbox" value="container wagon"><h2>Container wagon with containers</h2></label>
<p>Real ones to hold beside it: {links(*WAGON)}. The names on the containers are typed in and invented.</p>
{pic("w_corner", "60 ft wagon with a 40 ft and a 20 ft container")}
<h3>Close by</h3>{grid(2, ("w_side", "From the side"), ("w_cam1", "Doors, buffers, steps and the shunter's pole"), ("w_cam2", "Bogie: springs, axle boxes, brake pipe"), ("w_cam4", "The other end"), ("w_cam3", "Number, owner's mark, levers"), ("wc_corner", "Other choices: colour, number, three 20 ft containers with other names"))}
<h3>Depth, in one grey</h3>{grid(2, ("w_cam2_grey", "Bogie"), ("w_cam1_grey", "Doors and end"))}
<h3>The lighter shapes</h3>{grid(2, ("wn_corner", "Normal, used from about 15 m"), ("wl_corner", "Traffic, used from about 70 m"))}
<h3>To choose</h3><p>Length for 40, 60, 80 or 90 ft; containers of 20, 30, 40 and 45 ft, usual or tall, in ten colours or the wagon's own, each with its own number and owner's name; the wagon's number and mark, colour, wear and dirt, buffers or automatic coupler. 
What does not fit is refused with a sentence. Under every container's foot stands a pin, however you load the wagon.</p>
<label class="r">What should change?<input type="text" data-n="2"></label></section>
<section class="d" id="d3"><h2>Measured</h2><p>All in millimetres. "Photo" means measured by us in a photo, good to about 50 mm.</p><p>Photos of the real locomotive: {links(*LOCO)}.</p>
<div class="g2"><div><h3>Locomotive</h3>{table(got["sizes"])}</div><div><h3>Container wagon</h3>{table(got["wagon"])}<h3>Steps in depth, locomotive</h3><div class="t"><table><tr><th>Step</th><th class=n>Ours</th></tr>{steps}</table></div></div></div></section></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
print(len(body), "characters")
