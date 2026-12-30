"""The owner's page of 1018b: python make_page.py <folder with the PNGs of tools/house_look_sheet.py>  (needs Pillow)."""
import html, pathlib, sys

from PIL import Image

HERE = pathlib.Path(__file__).parent
SRC = pathlib.Path(sys.argv[1])
USED = set()


def pic(name, words, wide=False):
    out = HERE / "img" / (name + ".jpg")
    im = Image.open(SRC / (name + ".png")).convert("RGB")
    if name.startswith("par"):
        im = im.crop((0, 110, im.width, 330))                    # the windows, not the wall round them
    im.save(out, quality=86, optimize=True, progressive=True)
    USED.add(out.name)
    w, h = im.size
    return (f'<figure{" class=wide" if wide else ""}><a href="img/{out.name}"><img loading="lazy" src="img/{out.name}" width="{w}" height="{h}" '
            f'alt="{html.escape(words)}"></a><figcaption>{html.escape(words)}</figcaption></figure>')


def part(key, title, text, *groups):
    body = "".join((f"<h3>{html.escape(t)}</h3>" if t else "") + f'<div class="{c}">' + "".join(p) + "</div>" for t, c, p in groups)
    return (f'<section class="d" id="{key}"><label class="h"><input type="checkbox" id="ok-{key}" data-id="{key}"><h2>{html.escape(title)}</h2></label>'
            f'<p>{text}</p>{body}<input type="text" id="say-{key}" data-say="{key}" placeholder="What should be different?" aria-label="Remark on {html.escape(title)}"></section>')


def four(where):
    return [pic(f"{k}_{where}", w) for k, w in (("day", "Day"), ("low", "Low sun"), ("rain", "Rain"), ("night", "Night"))]


S = lambda *ids: [pic("s_" + i, w) for i, w in ids]
PARTS = [
    part("street", "1. The two houses from across the street, 15 m",
         "Eye height. The brick house and the yellow house each have their own colours, dirt and rooms. Two grey pictures beside them: the bare shapes, and the same with the relief of the looks but without their colours.",
         ("", "two", four("15") + [pic("dusk_15", "Dusk"), pic("grey", "Grey, the bare shapes (low sun)"), pic("relief", "Grey, with the relief of the looks (low sun)"), pic("above", "From above")])),
    part("near", "2. Close by, 3 m", "What you see from the pavement.",
         ("", "two", [pic("day_3a", "Brick house, day"), pic("day_3b", "Yellow house, day"), pic("low_3a", "Brick house, low sun"),
                      pic("low_3b", "Yellow house, low sun"), pic("rain_3a", "Brick house, rain"), pic("night_3a", "Brick house, night"), pic("relief_3a", "Brick house, grey with the relief of the looks (low sun)")])),
    part("far", "3. Far away, 100 m", "Brick and tiles calm down with the distance and do not turn into stripes. These are still pictures; a moving camera is not tried yet.", ("", "two", four("100"))),
    part("age", "4. The same houses, four ages", "Nothing changes but the age: dirt under sills and gutters, moss on the shaded side, a damp foot, worn paint, repairs.",
         ("", "two", [pic("age_new", "New"), pic("age_lived", "Lived in"), pic("age_old", "Old"), pic("age_rundown", "Run down")])),
    part("others", "5. The same two houses in other looks", "Only the looks are swapped, the shapes stay.",
         ("", "two", [pic("other_1", "Brown brick and slate"), pic("other_2", "Red boards and dark metal"), pic("other_3", "Yellow brick and thatch")])),
    part("glass", "6. Glass with a room behind it",
         "There is no real room: it is worked out in the glass, and it moves rightly when the camera moves. Every window has its own curtains, plants, furniture and lamp.",
         ("The same windows from three places", "one", [pic("par0", "From the left"), pic("par1", "Straight on"), pic("par2", "From the right")]),
         ("The kinds", "three", S(("glass_home", "A home"), ("glass_office", "An office"), ("glass_shop", "A shop"), ("glass_frosted", "Frosted"), ("glass_dark", "Nothing behind it")))),
    part("roofs", "7. Roofs", "Each has three to five colours.",
         ("", "three", S(("tiles_pan", "Pan tiles"), ("tiles_mission", "Barrel tiles"), ("tiles_plain", "Plain tiles"), ("tiles_beaver", "Beaver-tail tiles"),
                         ("tiles_concrete", "Concrete tiles"), ("slate", "Slate"), ("reed", "Thatch"), ("sheet_seam", "Metal with standing seams"), ("bitumen", "Bitumen")))),
    part("brick", "8. Brick", "Six colours, three bonds; every colour goes with every bond.",
         ("", "three", [pic("s_brick", "Red, stretcher bond"), pic("c_brick_orange", "Orange, stretcher bond"), pic("c_brick_brown", "Brown, stretcher bond"),
                        pic("c_brick_yellow", "Yellow, stretcher bond"), pic("c_brick_grey", "Grey, stretcher bond"), pic("c_brick_dark", "Dark, stretcher bond"),
                        pic("s_brick_flemish", "Red, Flemish bond"), pic("s_brick_english", "Red, English bond"), pic("c_brick_flemish_yellow", "Yellow, Flemish bond"), pic("c_brick_english_brown", "Brown, English bond")])),
    part("walls", "9. Other walls", "Render and limewash have eight and six colours; boards seven.",
         ("", "three", S(("render_smooth", "Smooth render"), ("render_rough", "Rough render"), ("limewash", "Limewash, patched"), ("stone_rubble", "Rubble stone"),
                         ("stone_ashlar", "Cut stone"), ("half_timber", "Half-timbering"), ("boards_up", "Boards, upright"), ("boards_lying", "Boards, lying"), ("curtain", "Curtain wall")))),
    part("small", "10. Frames, shutters, doors and edges", "Shown on a plain board; on a house they sit on thin frames and leaves.",
         ("", "four", S(("frame_timber", "Timber frame"), ("frame_plastic", "Plastic frame"), ("frame_steel", "Steel frame"), ("frame_alu", "Aluminium frame"),
                        ("shutter_louvre", "Louvred shutter"), ("shutter_boards", "Boarded shutter"), ("door_panel", "Panelled door"), ("door_boards", "Boarded door"),
                        ("door_garage", "Garage door"), ("beam", "Oak beam"), ("sill_stone", "Stone sill"), ("concrete", "Concrete"),
                        ("ridge_tiles", "Ridge tiles"), ("ridge_metal", "Metal ridge and edge"), ("ridge_reed", "Thatch ridge"), ("gutter", "Gutter and down pipe")))),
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
.one{max-width:900px}figure{margin:0}img{display:block;width:100%;height:auto;border-radius:3px}figcaption{font-size:15px;color:var(--soft);margin-top:4px}
input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:11px 12px;border:1px solid var(--soft);border-radius:4px;background:var(--bg);color:var(--ink);width:100%}
:is(input,button,a):focus-visible{outline:3px solid var(--sun);outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:#2b1a14;color:#fff;padding:10px 16px}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center}#out{font-size:14px;max-height:4.4em;overflow:auto;overflow-wrap:anywhere}
button{font:700 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:0;background:var(--sun);color:#2b1a14;cursor:pointer}
@media(max-width:900px){.three,.four{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){h1{font-size:34px}.two{grid-template-columns:1fr}.top dl{grid-template-columns:1fr;gap:2px}.top dd{margin-bottom:10px}}"""
JS = """{const $=s=>[...document.querySelectorAll(s)],K='fr1018b';let was={};try{was=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
const ok=$('[data-id]'),say=$('[data-say]'),out=document.getElementById('out'),b=document.getElementById('copy');
for(const e of ok)e.checked=!!was['ok-'+e.dataset.id];for(const e of say)e.value=was['say-'+e.dataset.say]||'';
const text=()=>{const good=ok.filter(e=>e.checked).map(e=>e.dataset.id),s=say.filter(e=>e.value.trim()).map(e=>e.dataset.say+': '+e.value.trim());
return '1018b looks for houses. Good: '+(good.length===ok.length?'everything':good.join(', ')||'nothing ticked yet')+(s.length?'. Change: '+s.join('; '):'')+'.'};
const go=()=>{out.textContent=text();const d={};for(const e of ok)d['ok-'+e.dataset.id]=e.checked;for(const e of say)d['say-'+e.dataset.say]=e.value;try{localStorage.setItem(K,JSON.stringify(d))}catch(e){}};
addEventListener('input',go);go();b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(text());b.textContent='Copied'}catch(e){getSelection().selectAllChildren(out);b.textContent='Selected: press Ctrl+C'}setTimeout(()=>b.textContent='Copy my answer',2500)})}"""
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Looks for houses (1018b)</title>
<meta name="claude:search" content="Rendered pictures of looks for houses: roofs, brick, render, stone, boards, frames, doors and windows with a room behind the glass, on two test houses by day, low sun, rain and night. Each part has a tick box and a remark field; a button copies the answer.">
<style>{CSS}</style></head><body>
<header class="top"><div class="in"><h1>Looks for houses</h1>{LINES}</div></header>
<main><div class="in"><p>Tick what is good, write what should be different, then press Copy my answer and paste it in the chat. Click a picture to see it large.</p>{"".join(PARTS)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><button id="copy" type="button">Copy my answer</button></div></div>
<script>{JS}</script></body></html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")
for f in (HERE / "img").glob("*.jpg"):
    if f.name not in USED:
        print("not used:", f.name)
print(len(USED), "pictures,", sum(f.stat().st_size for f in (HERE / "img").glob("*.jpg")) // 1024, "KB")
