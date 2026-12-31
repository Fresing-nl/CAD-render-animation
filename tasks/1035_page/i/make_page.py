"""The owner's page of 1035i: python make_page.py <folder with the pictures> <folder with the photographs>  (needs Pillow).
Pictures: <kind><tag>.jpg of basin.py, <scene>_<view>.jpg of lands.py. The photographs are free ones, maker and licence underneath."""
import html, pathlib, sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from fresing_render.core import water_kinds as K  # noqa: E402

HERE = pathlib.Path(__file__).parent
SRC, PHOTOS = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
USED = set()
COMMONS = "https://commons.wikimedia.org/wiki/File:"
FREE = {
    "tarn": ("alpine_2", "North_Lake_Tahoe_Aerial_photo_Don_Ramey_Logan.jpg", "Don Ramey Logan", "CC BY 4.0"),
    "glacier": ("glacier_1", "Lake_pukaki_27.jpg", "Wildman NZ", "CC BY-SA 4.0"),
    "peat": ("peat_0", "LeonSinksBlackWtrMay05.jpg", "Tim Ross", "public domain"),
    "ditch": ("ditch_4", "Dam_with_lemna_minor.jpg", "Ekko", "public domain"),
    "bay": ("lagoon_0", "BalosLagoonCreta.jpg", "Mwchalmers", "CC BY-SA 4.0"),
    "mouth": ("meet_0", "Kodor_river_plume.jpg", "Osadchiev2", "CC BY-SA 4.0"),
}


def labelled(im):
    """The depth written over each basin; the strip under the basins cut off."""
    w, h = im.size
    im = im.crop((0, 0, w, int(h * 0.865)))
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default(size=int(h * 0.075))
    for x, t in ((0.085, "0.5 m"), (0.5, "2 m"), (0.93, "6 m")):
        d.text((x * w, h * 0.79), t, font=f, anchor="mm", fill="white", stroke_width=max(h // 200, 2), stroke_fill="#0b2a33")
    return im


def figure(im, name, words, wide=False, raw=""):
    out = HERE / "img" / (name + ".jpg")
    im.save(out, quality=85, optimize=True, progressive=True)
    USED.add(out.name)
    w, h = im.size
    return (f'<figure{" class=wide" if wide else ""}><a href="img/{out.name}"><img loading="lazy" src="img/{out.name}" width="{w}" height="{h}" '
            f'alt="{html.escape(words)}"></a><figcaption>{html.escape(words)}{raw}</figcaption></figure>')


def pic(name, words, wide=False):
    return figure(Image.open(SRC / (name + ".jpg")).convert("RGB"), name, words, wide)


def basin(kind, words=None, name=None):
    k = K.KINDS[kind]
    s = K.pick(kind).optics().secchi
    far = f"{s:.0f} m" if s >= 3 else f"{s:.1f} m" if s >= 0.1 else f"{100 * s:.0f} cm"
    return figure(labelled(Image.open(SRC / f"{(name or kind).lower()}.jpg").convert("RGB")), f"basin_{(name or kind).lower()}",
                  words or f"{k.title}. {k.what}. A white disc is lost at {far}.")


def photo(scene, words):
    key, file, maker, lic = FREE[scene]
    im = Image.open(PHOTOS / (key + ".jpg")).convert("RGB")
    w, h = im.size                                                 # cut to the shape of our pictures
    a, b = min(w, int(h * 1.6)), min(h, int(w / 1.6))
    im = im.crop(((w - a) // 2, (h - b) // 2, (w - a) // 2 + a, (h - b) // 2 + b))
    return figure(im, "photo_" + key, "Photo: " + words, False,
                  f' <a href="{COMMONS}{file}">{html.escape(maker)}, {lic}, Wikimedia Commons</a>, cut to size')


def part(key, title, text, *groups):
    body = "".join((f"<h3>{html.escape(t)}</h3>" if t else "") + f'<div class="{c}">' + "".join(p) + "</div>" for t, c, p in groups)
    return (f'<section class="d" id="{key}"><label class="h"><input type="checkbox" id="ok-{key}" data-id="{key}"><h2>{html.escape(title)}</h2></label>'
            f'<p>{text}</p>{body}<input type="text" id="say-{key}" data-say="{key}" placeholder="What should be different?" aria-label="Remark on {html.escape(title)}"></section>')


FRESH = ("SPRING", "GLACIER", "ALPINE", "PEAT", "RIVER", "FLOOD", "CANAL", "DITCH", "ALGAE", "POOL", "SALT", "PINK")
SEAS = ("HARBOUR", "ESTUARY", "NORTH_SEA", "FJORD", "MEDITERRANEAN", "LAGOON", "OCEAN")

PARTS = [
    part("same", "1. All nineteen over the same bed", "Three basins side by side: 0.5, 2 and 6 m deep. The same pale sand, stones, black-and-white disc and red-and-white post in every picture; only what is in the water differs (the pool has its tiles). The clear ones look alike in shallow water, as in nature: they part where it is deep.",
         ("Lakes, rivers, ditches and pools", "three", [basin(k) for k in FRESH]), ("Seas and coasts", "three", [basin(k) for k in SEAS])),
    part("tarn", "2. A lake in the mountains", "Every land here is invented and drawn by the app itself, with its own ground, plants, sky and sun.",
         ("", "two", [pic("tarn_eye", "At eye height"), photo("tarn", "Lake Tahoe, United States"), pic("tarn_air", "From 40 m up"), pic("tarn_eye_grey", "Grey, the bare shapes")])),
    part("glacier", "3. The same lake under a glacier", "One word changed: the water. The stones are lost a hand under the surface.",
         ("", "two", [pic("tarn_eye_glacier", "At eye height"), photo("glacier", "Lake Pukaki, New Zealand")])),
    part("peat", "4. A brook in the moor", "Golden over the shallow bed, red-brown and then black where it is deeper.",
         ("", "three", [pic("peat_eye", "At eye height"), photo("peat", "a stream in Florida, United States"), pic("peat_air", "From 30 m up")])),
    part("ditch", "5. A polder ditch in July", "Duckweed, with dark water in the holes.",
         ("", "three", [pic("ditch_eye", "At eye height"), photo("ditch", "duckweed on still water"), pic("ditch_air", "From 16 m up")])),
    part("bay", "6. A coral bay", "The turquoise is worked out, not picked: clear water over white sand gives it, and it turns blue where the bed falls away.",
         ("", "three", [pic("bay_eye", "At eye height"), photo("bay", "Balos, Crete"), pic("bay_air", "From 30 m up")])),
    part("mouth", "7. A river in flood runs into a clear lake", "The two mix over some hundred metres, without a line.",
         ("", "two", [pic("mouth_eye", "At eye height"), photo("mouth", "the mouth of the Kodori, Black Sea"), pic("mouth_air", "From 30 m up"), pic("mouth_top", "Straight from above")])),
    part("meet", "8. One river from clear to dark", "It starts as clear mountain water and ends as peat water.",
         ("", "two", [pic("meet_eye", "At eye height, where it starts"), pic("meet_down", "At eye height, where it ends"), pic("meet_air", "From 40 m up, half way"), pic("meet_top", "Straight from above")])),
    part("cover", "9. What lies on the water", "Each of these can be given to any water, from a little to a lot.",
         ("", "three", [basin("CANAL", "Leaves in autumn", "canal_leaves"), basin("RIVER", "Pollen in spring", "river_pollen"), basin("HARBOUR", "A film of oil", "harbour_oil"),
                        basin("CANAL", "Thin ice", "canal_thin"), basin("CANAL", "Thick ice with snow", "canal_thick"), basin("RIVER", "Foam along the wind", "river_foam")])),
]
LINES = (HERE / "lines.html").read_text(encoding="utf-8")
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#10191c);--ink:light-dark(#1b2529,#e8f0f2);--soft:light-dark(#4f6168,#a9bcc3);--line:light-dark(#c8d5d9,#33474e);--brick:#0f4a5c;--sun:#ffd27a}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:150px;overflow-x:clip}
.top{background:var(--brick);color:#fff;padding:32px max(4vw,16px)}.in{max-width:1500px;margin:auto}h1{font-size:44px;line-height:1.05;margin:0 0 18px}
.top dl{display:grid;grid-template-columns:max-content minmax(0,70ch);gap:10px 22px;margin:0}.top dt{font-weight:700;color:#ffd27a}.top dd{margin:0}
main{padding:28px max(4vw,16px)}h2{font-size:26px;line-height:1.15;margin:0}h3{font-size:18px;margin:16px 0 8px}p{margin:0 0 12px;max-width:75ch}
.d{border-top:2px solid var(--line);padding:22px 0 30px}.h{display:flex;gap:14px;align-items:center;cursor:pointer;margin-bottom:8px;min-height:44px}.h input{width:28px;height:28px;flex:none;accent-color:var(--brick)}
.one,.two,.three,.four{display:grid;gap:16px;margin-bottom:14px}.two{grid-template-columns:repeat(2,minmax(0,1fr))}.three{grid-template-columns:repeat(3,minmax(0,1fr))}.four{grid-template-columns:repeat(4,minmax(0,1fr))}
.one{max-width:900px}figure{margin:0}.wide{grid-column:1/-1}img{display:block;width:100%;height:auto;border-radius:3px}figcaption{font-size:15px;color:var(--soft);margin-top:4px}figcaption a{color:inherit}
input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:11px 12px;border:1px solid var(--soft);border-radius:4px;background:var(--bg);color:var(--ink);width:100%}
:is(input,button,a):focus-visible{outline:3px solid var(--sun);outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:#0b2a33;color:#fff;padding:10px 16px}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center}#out{font-size:14px;max-height:4.4em;overflow:auto;overflow-wrap:anywhere}
button{font:700 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:0;background:var(--sun);color:#0b2a33;cursor:pointer}
@media(max-width:900px){.three,.four{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){h1{font-size:34px}.two{grid-template-columns:1fr}.top dl{grid-template-columns:1fr;gap:2px}.top dd{margin-bottom:10px}}"""
JS = """{const $=s=>[...document.querySelectorAll(s)],K='fr1035i';let was={};try{was=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
const ok=$('[data-id]'),say=$('[data-say]'),out=document.getElementById('out'),b=document.getElementById('copy');
for(const e of ok)e.checked=!!was['ok-'+e.dataset.id];for(const e of say)e.value=was['say-'+e.dataset.say]||'';
const text=()=>{const good=ok.filter(e=>e.checked).map(e=>e.dataset.id),s=say.filter(e=>e.value.trim()).map(e=>e.dataset.say+': '+e.value.trim());
return '1035i waters. Good: '+(good.length===ok.length?'everything':good.join(', ')||'nothing ticked yet')+(s.length?'. Change: '+s.join('; '):'')+'.'};
const go=()=>{out.textContent=text();const d={};for(const e of ok)d['ok-'+e.dataset.id]=e.checked;for(const e of say)d['say-'+e.dataset.say]=e.value;try{localStorage.setItem(K,JSON.stringify(d))}catch(e){}};
addEventListener('input',go);go();b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(text());b.textContent='Copied'}catch(e){getSelection().selectAllChildren(out);b.textContent='Selected: press Ctrl+C'}setTimeout(()=>b.textContent='Copy my answer',2500)})}"""
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Waters that look different (1035i)</title>
<meta name="claude:search" content="Rendered pictures of nineteen waters over the same bed at 0.5, 2 and 6 m, and of made-up lands with a mountain lake, glacier lake, peat brook, duckweed ditch, coral bay and river mouth beside photographs. Each part has a tick box and a remark field; a button copies the answer.">
<style>{CSS}</style></head><body>
<header class="top"><div class="in"><h1>Waters that look different</h1>{LINES}</div></header>
<main><div class="in"><p>Tick what is good, write what should be different, then press Copy my answer and paste it in the chat. Click a picture to see it large.</p>{"".join(PARTS)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><button id="copy" type="button">Copy my answer</button></div></div>
<script>{JS}</script></body></html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")
for f in (HERE / "img").glob("*.jpg"):
    if f.name not in USED:
        print("not used:", f.name)
print(len(USED), "pictures,", sum(f.stat().st_size for f in (HERE / "img").glob("*.jpg")) // 1024, "KB")
