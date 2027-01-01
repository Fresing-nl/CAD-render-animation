"""Put matching Cycles frames side by side. Arguments: before directory, after directory, REF-l.md."""
from html import escape
from pathlib import Path
import re
import sys

from PIL import Image

HERE = Path(__file__).parent
before, after, findings = map(Path, sys.argv[1:])
links = dict(re.findall(r"^\[(\w+)\]: (https://.*)$", findings.read_text(encoding="utf-8"), re.M))
links["170"] = "https://commons.wikimedia.org/wiki/File:SchoolFence.jpg"
groups = [
    ("street", "From the pavement", [
        ("dutch", "Dutch terraces", "134", "Look along the low garden walls for the pedestrian gates. The two nearest houses change. The Manchester photograph shows a similar rhythm of terraces."),
        ("italian", "Italian street", "117", "Five nearby buildings gain relief. Look under the balconies and along the foot of the wall.")]),
    ("three", "Three metres away", [
        ("stone3", "Rubble and corner stones", "7", "The long arm of each corner stone alternates between the front and return."),
        ("cut3", "Dressed stone", "0", "Each sill comes forward of its wall. The joints stop at the reveals."),
        ("entry3", "Front steps", "125", "Follow the route from paving to the overhanging tread and the door."),
        ("balcony3", "Bracketed balcony", "118", "Follow the edge from the stone brackets to the folded lip and its outlet."),
        ("gate3", "Garden gate", "170", "A braced leaf swings into the garden. The hinge post carries its weight."),
        ("brick3", "A British corner", "100", "Look for the change between the long and short ends, then the dark base.")]),
    ("one", "One metre away", [
        ("stone1", "Broken beds", "158", "Small stones divide some courses. The flatter corner blocks meet across the turn."),
        ("step1", "Worn nosing", "121", "Compare the middle of the stone with its ends. The wear eases towards the riser."),
        ("sill1", "The underside of the sill", "136", "Look along the projecting nose for the groove that stops water tracking back to the wall."),
        ("rail1", "The railing foot", "129", "The corner post has a shoe, washers and nuts. The tiles fall towards the outer edge."),
        ("foot1", "The splash zone", "7", "The strip at the wall ends before the step. Look for low ventilation and plants in the joints."),
        ("hinge1", "Pales and gate hardware", "147", "The rails behind the fixed boards carry the nails. The straps turn with the gate around the fixed pins.")]),
    ("grey", "In one grey", [
        ("grey", "Balcony without colour", "113", "The rail, shoes, falls and outlet must work by shape and shadow alone.")])
]
header = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>1018l · At the front door</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1800px;padding:3vw;background:#f6f5f0;color:#242b28;font:17px/1.5 system-ui,sans-serif}
header{max-width:56rem;margin:2.2rem 0}h1,h2{font:normal clamp(38px,5.2vw,86px)/1.07 Georgia,serif;letter-spacing:-.04em;margin:.4em 0}
h2{font-size:clamp(29px,3.8vw,60px);padding-top:1em}h3{margin:1em 0 .45em;font-size:1.28rem}
header p{margin:.5em 0}a{color:#7b391c;text-underline-offset:.2em}
nav,small{font:600 .85rem/1.55 system-ui;letter-spacing:.07em;text-transform:uppercase}
nav{display:flex;flex-wrap:wrap;gap:1.6em;border-block:1px solid #bcbfb4;padding:1em 0}
figure{margin:0 0 2.8rem;break-inside:avoid}div{display:grid;grid-template-columns:1fr 1fr;gap:6px}
div a{position:relative;background:#d7d4ca}img{width:100%;height:auto;display:block}
span{position:absolute;top:.7rem;left:.7rem;color:white;padding:.23em .75em;background:#1a2828eb;font-size:14px}
figcaption{display:flex;justify-content:space-between;align-items:baseline;gap:1rem;margin-top:.7em}
figcaption a{white-space:nowrap}section{scroll-margin:2rem}footer{border-top:1px solid #bcbfb4;padding:1rem 0}
@media(max-width:680px){div{grid-template-columns:1fr}figcaption{display:block}figcaption a{display:block;margin-top:.45em}}
</style>
<header><small>Fresing Render &nbsp; / &nbsp; Buildings &nbsp; / &nbsp; 1018l</small>
<h1>At the front door</h1>
<p><b>Meant to reach</b> &nbsp; Make walls, steps, balconies and gates convincing as the camera approaches.</p>
<p><b>Reached</b> &nbsp; Stones turn the corner, steps wear in the middle, gates hang from posts and the tiled balconies have a way to drain.</p>
<p><b>Not part of it</b> &nbsp; Window and door frames, roofs, shop fittings and close-up materials have separate passes in 1018j, k, m and n. Both sides use the same earlier materials, so some stone faces still look too clean and repeat the same grain.</p>
<p><b>Next</b> &nbsp; The lead will show you the pairs and check any changes you want before accepting the work. The building controls come later in 1018f.</p>
</header><nav>"""
out = [header, *(f'<a href="#{key}">{label}</a>' for key, label, _ in groups),
       '</nav><p>Open any picture at 1600 pixels. Each pair uses one camera and the same light. Each reference photograph shows a similar detail elsewhere.</p>']
dest = HERE / "img"
dest.mkdir(exist_ok=True)
for key, label, rows in groups:
    out.append(f'<section id="{key}"><h2>{label}</h2>')
    for name, title, source, caption in rows:
        out.append(f'<figure><h3>{title}</h3><div>')
        for tag, folder in (("Before", before), ("After", after)):
            filename = name + "-" + tag.lower() + ".jpg"
            with Image.open(folder / (name + ".png")) as im:
                assert im.size == (1600, 1000)
                im.convert("RGB").save(dest / filename, quality=92, optimize=True, subsampling=0)
            out.append(f'<a href="img/{filename}"><img width="1600" height="1000" loading="lazy" '
                       f'src="img/{filename}" alt="{title}, {tag}"><span>{tag}</span></a>')
        out.append(f'</div><figcaption>{escape(caption)}<a href="{links[source]}">Reference photo ↗</a></figcaption></figure>')
    out.append("</section>")
out.append('<footer>Cycles · 1600 × 1000 · Sun and overcast · <a href="#">Back to top</a></footer></html>')
(HERE / "index.html").write_text("\n".join(out) + "\n", encoding="utf-8")
