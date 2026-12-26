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
    json.dump({"sizes": T.table(), "steps": T.steps()}, open(MEASURED, "w"), indent=1)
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
sizes = "".join(f"<tr><td>{esc(n)}</td><td class=n>{mm(real) if isinstance(real, int) else ('at least ' + mm(real[0]) if real[1] == 9999 else mm(real[0]) + ' – ' + mm(real[1]))}</td><td class=n>{mm(ours)}</td>"
                f"<td class=n>{'inside' if not isinstance(real, int) else f'{off:+d}' if off else '0'}</td><td>{WHERE[src]}</td></tr>" for n, real, ours, off, src, _good in got["sizes"])
steps = "".join(f"<tr><td>{esc(n)}</td><td class=n>{mm(ours)}</td></tr>" for n, ours, _least in got["steps"])
C = "https://commons.wikimedia.org/wiki/File:"
LINKS = ((C + "MRCE_193_850_m%C3%BCnchen_2013_2.JPG", "Corner, couplings, bogie"), (C + "RAILPOOL_193_803_Harburg.JPG", "Corner from the other side"), (C + "NS_Vectron.png", "From the side"))
body = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0905b – The goods locomotive</title><meta name="viewport" content="width=device-width,initial-scale=1">{style}</head><body>
<header class="band top"><div class="in"><h1>0905b – The goods locomotive</h1><p>The look of our trains, first half. Open a photo of a real one beside it, look, then tick OK or write what should change, press Copy my answer and paste the line in the chat. After your OK the container wagon follows, and then all other trains are drawn this way.</p></div></header>
<main class="band"><div class="in"><section class="d" id="d1"><label class="h"><input type="checkbox" value="goods locomotive"><h2>Electric goods locomotive, four axles, two cabs</h2></label>
<p>Real ones to hold beside it: {" · ".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for u, t in LINKS)}. The face, lamps, grille, badge and number are our own on purpose; any colour can be chosen.</p>
{pic("corner", "The whole locomotive")}
<h3>Before and now</h3>{grid(2, ("plain_corner", "Before: the plain shapes of the frame (0905a)"), ("corner_small", "Now"))}
<h3>Depth, in one grey</h3><p>Low sun from the side, no colour to help: every piece must be told apart by its shadow alone.</p>{grid(2, ("cab_grey", "Cab"), ("coupling_grey", "Coupling, brake hoses, plough"), ("bogie_near_grey", "Bogie"), ("face_grey", "Face"))}
<h3>From all sides</h3>{grid(2, ("cab", "Cab from the corner"), ("face", "From the front"), ("side", "From the side"), ("rear", "The other end"), ("high", "From above"), ("low", "From a person's eye, close by"))}
<h3>Close by</h3>{grid(2, ("coupling", "Buffers, hook with screw and shackle, brake pipes with taps (red and yellow), plough"), ("bogie_near", "Bogie: springs, dampers, axle boxes, brake discs in the wheels, sand pipe, earth cables"), ("roof", "Roof: insulators, bus bar, main switch, walkways, lifting eyes"), ("panto", "Pantograph, folded"), ("panto_up", "Pantograph, at the wire"), ("door", "Door, handrails, step and ladder"), ("lamp", "Lamps, handle, step on the buffer box"), ("under", "Boxes and transformer under the floor"))}
<h3>At dusk</h3>{grid(2, ("d_corner_dusk", "Driving forward: three white in front"), ("d_rear_dusk", "Two red behind"))}
<h3>The lighter shapes</h3><p>Used by themselves when the camera is further away; each picture is much closer than they are ever seen.</p>{grid(2, ("near_cab", "Normal, from about 15 m"), ("light_corner", "Traffic, from about 70 m"))}
<h3>Measured</h3><p>All in millimetres. "Photo" means we measured it in the photos above, good to about 50 mm. The maker's own drawing could not be opened from here.</p>
<div class="g2"><div class="t"><table><tr><th>Size</th><th class=n>Real</th><th class=n>Ours</th><th class=n>Off by</th><th>From</th></tr>{sizes}</table></div>
<div class="t"><table><tr><th>Step in depth</th><th class=n>Ours</th></tr>{steps}</table></div></div>
<label class="r">What should change?<input type="text" data-n="1"></label></section></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" aria-label="Anything else" placeholder="Anything else"><button id="copy">Copy my answer</button></div></div>{script}</body></html>
"""
open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8").write(body)
print(len(body), "characters")
