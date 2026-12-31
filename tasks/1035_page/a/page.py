"""Writes index.html of this folder from the pictures that are here (task 1035a). Pictures: tools/mountain_pictures.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import mountain_kinds as MK  # noqa: E402

LINES = (("Meant to reach", "Mountains you know by their kind, from 5 km away, from 500 m and from an arm's length, in place of the smooth hills Real place makes today."),
         ("Reached", "All EIGHT kinds stand: the Alps, a Norwegian fjord, the hills of Scotland and Wales, southern limestone, desert, volcano, tropics and a low wooded range. "
                     "Each has its own rock, scree, grass and trees; the Alps also have a glacier. Every measured height stays within 2 m of the map."),
         ("Not part of it", "It is not in Real place yet: that is 1035z. Waterfalls, streams and paths are other parts of 1035. These places are all made up; no real mountain is shown. FAULTS"),
         ("Next", "After your OK it goes in, and nothing in the app changes to the eye until 1035z puts it into Real place. NEXT"))
FAULTS = "Still not right: the glacier is too smooth near its bank, the Alps look too green and soft from the air, and the volcano's top is too blunt."
MEND = "What you find wrong here is mended first."
VIEWS = (("valley", "From the valley, eye height"), ("slope", "From the slope, eye height"), ("close", "Close by"), ("up30", "From 30 m up"), ("air", "From the air"), ("low", "Low sun"))
ORDER = ("high_alps", "fjord_wall", "british_hills", "south_limestone", "desert_table", "volcano", "tropical", "wooded_range")

CSS = """*{box-sizing:border-box}body{margin:0;background:#f3f4f1;color:#20272b;font:17px/1.55 system-ui,sans-serif}
.in{max-width:1500px;margin:0 auto;padding:0 3vw}header{background:#20333d;color:#f3f4f1;padding:2.6rem 0 2.2rem}
h1{font-size:clamp(2.2rem,5vw,4rem);line-height:1.05;margin:0 0 1.4rem;letter-spacing:-.02em}h2{font-size:clamp(1.6rem,3vw,2.4rem);margin:0 0 .3rem;letter-spacing:-.01em}
dl{display:grid;grid-template-columns:10rem 1fr;gap:.6rem 1.2rem;max-width:74rem;margin:0}dt{font-weight:700;color:#e3b87c}dd{margin:0}
nav{display:flex;flex-wrap:wrap;gap:.4rem 1.3rem;padding:1rem 0}a{color:#205a78}section{padding:2.4rem 0 1rem;border-top:1px solid #b9c0bf}
section>p{max-width:62rem;margin:.2rem 0 1.2rem}.g{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem 1rem}figure{margin:0}figure.w{grid-column:1/-1}
img{display:block;width:100%;height:auto;background:#cdd3d2}figcaption{font-size:.95rem;padding:.4rem 0;color:#47525a}
@media(max-width:760px){dl{display:block}dt{margin-top:.8rem}.g{grid-template-columns:1fr}}"""


def fig(name, words, wide=False):
    if not (HERE / name).exists():
        return ""
    return f'<figure{" class=w" if wide else ""}><a href="{name}"><img src="{name}" alt="{words}" loading="lazy" width="1280" height="720"></a><figcaption>{words}</figcaption></figure>'


out = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mountains, 1035a</title><meta name="claude:search" content="Picture page of eight kinds of computer-made mountains: Alps, fjord, British hills, limestone, desert, volcano, tropics and wooded hills, each seen from the valley, the slope, close by, from the air and in low sun, with before and after and grey pictures.">',
       f"<style>{CSS}</style><header><div class=in><h1>Mountains</h1><dl>"]
out += [f"<dt>{a}</dt><dd>{b.replace(' FAULTS', ' ' + FAULTS if FAULTS else '').replace(' NEXT', ' ' + MEND if MEND else '')}</dd>" for a, b in LINES]
out.append("</dl></div></header><div class=in><nav>" + "".join(f'<a href="#{k}">{MK.KINDS[k].name}</a>' for k in ORDER) + '<a href="#before">Before and after</a><a href="#grey">Grey</a></nav>')
for k in ORDER:
    out.append(f"<section id={k}><h2>{MK.KINDS[k].name}</h2><p>{MK.KINDS[k].far}</p><div class=g>")
    out += [fig(f"{k}_{v}.jpg", w, v == "valley") for v, w in VIEWS]
    if k == "high_alps":
        out.append(fig("high_alps_ice.jpg", "The same land 650 m higher: the valley is full of ice", True))
    out.append("</div></section>")
out.append("<section id=before><h2>Before and after</h2><p>The same heights and the same camera. Left: only what the height data gives. Right: with this part.</p><div class=g>")
for k, v in (("high_alps", "slope"), ("fjord_wall", "valley")):
    out += [fig(f"{k}_{v}_plain.jpg", f"{MK.KINDS[k].name}, before"), fig(f"{k}_{v}.jpg", f"{MK.KINDS[k].name}, now")]
out.append("</div></section><section id=grey><h2>Grey</h2><p>Only the shape, without colours.</p><div class=g>")
out += [fig(f"{k}_{v}_grey.jpg", MK.KINDS[k].name) for k, v in (("high_alps", "slope"), ("south_limestone", "valley"), ("desert_table", "slope"), ("fjord_wall", "valley"))]
out.append("</div></section></div></html>")
(HERE / "index.html").write_text("\n".join(x for x in out if x) + "\n", encoding="utf-8")
print(len(list(HERE.glob("*.jpg"))), "pictures")
