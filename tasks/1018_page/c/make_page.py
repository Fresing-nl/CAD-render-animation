"""The owner's page of 1018c: python make_page.py <folder with the PNGs of tools/building_picture.py>  (needs Pillow)."""
import html, pathlib, sys

from PIL import Image

HERE = pathlib.Path(__file__).parent
SRC = pathlib.Path(sys.argv[1])
USED = set()


def pic(name, words, wide=False):
    out = HERE / "img" / (name + ".jpg")
    im = Image.open(SRC / (name + ".png")).convert("RGB")
    im.save(out, quality=86, optimize=True, progressive=True)
    USED.add(out.name)
    w, h = im.size
    return (f'<figure{" class=wide" if wide else ""}><a href="img/{out.name}"><img loading="lazy" src="img/{out.name}" width="{w}" height="{h}" '
            f'alt="{html.escape(words)}"></a><figcaption>{html.escape(words)}</figcaption></figure>')


def part(key, title, text, *groups):
    body = "".join((f"<h3>{html.escape(t)}</h3>" if t else "") + f'<div class="{c}">' + "".join(p) + "</div>" for t, c, p in groups)
    return (f'<section class="d" id="{key}"><label class="h"><input type="checkbox" id="ok-{key}" data-id="{key}"><h2>{html.escape(title)}</h2></label>'
            f'<p>{text}</p>{body}<input type="text" id="say-{key}" data-say="{key}" placeholder="What should be different?" aria-label="Remark on {html.escape(title)}"></section>')


def street(s):
    return [pic(f"{s}_day", "Day, at eye height", True), pic(f"{s}_dusk", "Dusk, at eye height", True), pic(f"{s}_above", "From above"),
            pic(f"{s}_grey", "Grey, the bare shapes")]


def house(s, words):
    return [pic(f"{s}_house", "From across the street"), pic(f"{s}_house_grey", "The same house in grey"), pic(f"{s}_3m", "The same house at 3 m"), pic(f"{s}_back", words),
            pic(f"{s}_more1", "The front of that one"), *([pic(f"{s}_more2", "And another one")] if s != "it_old_town" else [])]


def levels(s, far, near):
    return [("Side by side: far, middle, near", "one", [pic(f"{s}_levels", "Left the drawing for far away, in the middle for across the street, right for close by")]),
            ("Each at the distance it is made for, beside the finest one", "two",
             [pic(f"{s}_25m_light", f"25 m: middle ({near} triangles)"), pic(f"{s}_25m_full", "25 m: the finest"),
              pic(f"{s}_120m_block", f"120 m: far ({far} triangles)"), pic(f"{s}_120m_full", "120 m: the finest")])]


FAR, MID = "158", "1,150"

PARTS = [
    part("nl", "1. A Dutch street of the thirties", "Rows of brick houses with steep tiled roofs, bay windows, balconies, dormers and hedges. Houses of one row are alike, as in real life, each with its own door and care.",
         ("", "two", street("nl_thirties"))),
    part("it", "2. An old Italian street", "Tall plastered houses with shutters, balconies, washing and shops, closed side by side.", ("", "two", street("it_old_town"))),
    part("gb", "3. A British street of the thirties", "Pairs of houses with bay windows, arched porches and tall chimneys. A helper drew this style from my notes alone, to see whether the notes are enough for the next styles.",
         ("", "two", street("gb_thirties"))),
    part("near", "4. Houses close by", "No plain boxes: bays, dormers, balconies, porches, chimneys with pots, steps, gutters and pipes, bands, canopies and extensions at the back.",
         ("Dutch", "two", house("nl_thirties", "Another house from behind, with its extension and garage")),
         ("Italian", "two", house("it_old_town", "Another house from behind, with its extension")),
         ("British", "two", house("gb_thirties", "Another house from behind, with its extension and garage"))),
    part("levels", "5. Three drawings of the same house", "A big street stays fast because houses far away are drawn with less. The pairs show what is lost at the distance each one is made for. The pictures at 120 m are taken through a long lens, so you see more than your eye would.",
         *levels("nl_thirties", FAR, MID), ("The Italian and the British house", "two", [pic("it_old_town_levels", "Far, middle, near"), pic("gb_thirties_levels", "Far, middle, near")])),
]
LINES = (HERE / "lines.html").read_text(encoding="utf-8")
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#1b1614);--ink:light-dark(#2b211d,#f1e9e4);--soft:light-dark(#6a5a52,#c0afa6);--line:light-dark(#d8cbc4,#4a3c36);--brick:#8c3f2b;--sun:#f2b84b}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:150px;overflow-x:clip}
.top{background:var(--brick);color:#fff;padding:32px max(4vw,16px)}.in{max-width:1500px;margin:auto}h1{font-size:44px;line-height:1.05;margin:0 0 18px}
.top dl{display:grid;grid-template-columns:max-content minmax(0,70ch);gap:10px 22px;margin:0}.top dt{font-weight:700;color:#ffd98f}.top dd{margin:0}
main{padding:28px max(4vw,16px)}h2{font-size:26px;line-height:1.15;margin:0}h3{font-size:18px;margin:16px 0 8px}p{margin:0 0 12px;max-width:75ch}
.d{border-top:2px solid var(--line);padding:22px 0 30px}.h{display:flex;gap:14px;align-items:center;cursor:pointer;margin-bottom:8px;min-height:44px}.h input{width:28px;height:28px;flex:none;accent-color:var(--brick)}
.one,.two,.three,.four{display:grid;gap:16px;margin-bottom:14px}.two{grid-template-columns:repeat(2,minmax(0,1fr))}.three{grid-template-columns:repeat(3,minmax(0,1fr))}.four{grid-template-columns:repeat(4,minmax(0,1fr))}
.one{max-width:900px}figure{margin:0}.wide{grid-column:1/-1}img{display:block;width:100%;height:auto;border-radius:3px}figcaption{font-size:15px;color:var(--soft);margin-top:4px}
input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:11px 12px;border:1px solid var(--soft);border-radius:4px;background:var(--bg);color:var(--ink);width:100%}
:is(input,button,a):focus-visible{outline:3px solid var(--sun);outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:#2b1a14;color:#fff;padding:10px 16px}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center}#out{font-size:14px;max-height:4.4em;overflow:auto;overflow-wrap:anywhere}
button{font:700 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:0;background:var(--sun);color:#2b1a14;cursor:pointer}
@media(max-width:900px){.three,.four{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){h1{font-size:34px}.two{grid-template-columns:1fr}.top dl{grid-template-columns:1fr;gap:2px}.top dd{margin-bottom:10px}}"""
JS = """{const $=s=>[...document.querySelectorAll(s)],K='fr1018c';let was={};try{was=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
const ok=$('[data-id]'),say=$('[data-say]'),out=document.getElementById('out'),b=document.getElementById('copy');
for(const e of ok)e.checked=!!was['ok-'+e.dataset.id];for(const e of say)e.value=was['say-'+e.dataset.say]||'';
const text=()=>{const good=ok.filter(e=>e.checked).map(e=>e.dataset.id),s=say.filter(e=>e.value.trim()).map(e=>e.dataset.say+': '+e.value.trim());
return '1018c drawn houses. Good: '+(good.length===ok.length?'everything':good.join(', ')||'nothing ticked yet')+(s.length?'. Change: '+s.join('; '):'')+'.'};
const go=()=>{out.textContent=text();const d={};for(const e of ok)d['ok-'+e.dataset.id]=e.checked;for(const e of say)d['say-'+e.dataset.say]=e.value;try{localStorage.setItem(K,JSON.stringify(d))}catch(e){}};
addEventListener('input',go);go();b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(text());b.textContent='Copied'}catch(e){getSelection().selectAllChildren(out);b.textContent='Selected: press Ctrl+C'}setTimeout(()=>b.textContent='Copy my answer',2500)})}"""
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Drawn houses (1018c)</title>
<meta name="claude:search" content="Rendered pictures of made-up houses: a Dutch, an old Italian and a British street at eye height by day and at dusk, from above, close by, in grey, and the three drawings of a house for near and far. Each part has a tick box and a remark field; a button copies the answer.">
<style>{CSS}</style></head><body>
<header class="top"><div class="in"><h1>Houses that are really drawn</h1>{LINES}</div></header>
<main><div class="in"><p>Tick what is good, write what should be different, then press Copy my answer and paste it in the chat. Click a picture to see it large.</p>{"".join(PARTS)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><button id="copy" type="button">Copy my answer</button></div></div>
<script>{JS}</script></body></html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")
for f in (HERE / "img").glob("*.jpg"):
    if f.name not in USED:
        print("not used:", f.name)
print(len(USED), "pictures,", sum(f.stat().st_size for f in (HERE / "img").glob("*.jpg")) // 1024, "KB")
