"""A line-up of random buses (task 0888g): one picture each, all on one sheet and on a page the owner ticks.

    ~/venv/bin/python tools/bus_line_up.py --out tasks/0888_page/g                (four of every work, about 10 min on 4 cores)
    ~/venv/bin/python tools/bus_line_up.py --out /tmp/g --uses city,holiday --each 2 --width 480

The buses are what ``bus_uses`` draws from the numbers shown under them: nothing is chosen by hand. The camera is ``truck_line_up``'s. Three programs draw side by side.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def draw_list(uses: list, each: int, first: int) -> list:
    """[(use, number, spec)]: for each work the first numbers whose type differs, then whose build and paint differ."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bus_uses as U
    out = []
    for q, u in enumerate(uses or [u.id for u in U.uses()]):
        seen, got, n = set(), [], first + 100 * q
        for wide in (True, False):                                     # (every type of the work once, before one comes twice)
            for k in range(60):
                sp = V.random_spec(n + k, {"use": u})
                key = sp["design"] if wide else (U.set_up(sp), sp["paint"].get("scheme"))
                if len(got) < each and key not in seen and n + k not in [g[1] for g in got]:
                    seen |= {sp["design"], (U.set_up(sp), sp["paint"].get("scheme"))}
                    got.append((u, n + k, sp))
        out += got
    return out


def words(sp: dict) -> str:
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import paint
    return f"{V.title(sp)}; {paint.SCHEMES[sp['paint']['scheme']][0][0].lower()}{paint.SCHEMES[sp['paint']['scheme']][0][1:]}" + (f"; sign '{sp['sign']}'" if sp.get("sign") else "")


def sheet(rows: list, folder: str, across: int = 6, wide: int = 400) -> None:
    from PIL import Image, ImageDraw
    from fresing_render.core.vehicles import bus_uses as U
    high = wide // 2 + 18
    im = Image.new("RGB", (across * wide, -(-len(rows) // across) * high), "white")
    d = ImageDraw.Draw(im)
    for i, (n, sp) in enumerate(rows):
        x, y = i % across * wide, i // across * high
        with Image.open(os.path.join(folder, "img", n)) as p:
            im.paste(p.resize((wide, wide // 2), Image.LANCZOS), (x, y))
        d.text((x + 6, y + wide // 2 + 3), f"{U.use(sp['use']).label}  {n[:-4].rpartition('_')[2]}", fill="black")
    im.save(os.path.join(folder, "sheet.jpg"), quality=86)


def page(rows: list, folder: str) -> None:
    from fresing_render.core.vehicles import bus_uses as U
    body, last = [], ""
    for name, sp in rows:
        u = U.use(sp["use"])
        if u.id != last:
            body.append(f"{'</div>' if last else ''}<h2>{html.escape(u.label)}</h2><div class=row>")
            last = u.id
        n = name[:-4]
        body.append(f"<figure><a href='img/{name}'><img loading=lazy src='img/{name}' alt=''></a><figcaption>{html.escape(words(sp))}<br><label><input type=checkbox data-n='{n}'> odd</label> "
                    f"<input class=say data-n='{n}' placeholder='what is odd'></figcaption></figure>")
    text = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Random buses</title>
<style>body{{font:16px/1.45 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:16px 16px 90px;background:#fff;color:#1c1f22}}h2{{margin:26px 0 8px;font-size:20px}}
.row{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:14px}}figure{{margin:0}}img{{width:100%;border-radius:6px;display:block}}figcaption{{font-size:14px;margin-top:4px}}
.say{{width:60%;font:inherit}}#bar{{position:fixed;left:0;right:0;bottom:0;background:#1c1f22;color:#fff;padding:12px 16px}}button{{font:inherit;padding:6px 16px;margin-right:12px}}</style>
<h1>Random buses, by what they are for</h1>
<p>Nothing here is chosen by hand: the app drew these {len(rows)} buses from numbers. Look at <b>what goes together</b> – type, length, doors, paint, sign – and whether you would see such a bus.</p>
<p>Not here yet: the regional bus and the articulated bus (0888c), and people inside (0888e).</p>
{''.join(body)}</div>
<div id=bar><button onclick="go()">Copy</button><span id=out>Tick what is odd, then Copy, and paste it in the chat. Nothing ticked = all right.</span></div>
<script>function go(){{const o=[];document.querySelectorAll('input[type=checkbox]').forEach(c=>{{const s=document.querySelector('.say[data-n="'+c.dataset.n+'"]').value.trim();if(c.checked||s)o.push(c.dataset.n+(s?' ('+s+')':''))}});
const t='0888g line-up: '+(o.length?'odd: '+o.join('; '):'all right');document.getElementById('out').textContent=t;navigator.clipboard&&navigator.clipboard.writeText(t)}}</script></html>"""
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main() -> None:
    import bpy                                                         # noqa: F401  (the shapes need its mathutils)
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", required=True)
    a.add_argument("--uses", default="")
    a.add_argument("--each", type=int, default=4)
    a.add_argument("--first", type=int, default=1, help="the first number")
    a.add_argument("--width", type=int, default=800)
    a.add_argument("--samples", type=int, default=12)
    a.add_argument("--part", default="", help="(for itself) 0/3")
    a.add_argument("--only", default="", help="names of single pictures to draw again")
    a.add_argument("--page", action="store_true", help="the page and the sheet from the pictures that are there")
    o = a.parse_args()
    rows = [(f"{u}_{n}.jpg", sp) for u, n, sp in draw_list([u for u in o.uses.split(",") if u], o.each, o.first)]
    os.makedirs(os.path.join(o.out, "img"), exist_ok=True)
    wanted = [r for r in rows if not o.only or r[0][:-4] in o.only.split(",")]
    if o.part:
        import truck_line_up
        k, n = (int(x) for x in o.part.split("/"))
        return truck_line_up.pictures([(name, {**sp, "state": "DRIVING"}) for name, sp in wanted[k::n]], os.path.join(o.out, "img"), o.width, o.samples)
    if not o.page:
        n = min(3, len(wanted))
        jobs = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--part", f"{k}/{n}"]) for k in range(n)]
        if any([j.wait() for j in jobs]):
            raise SystemExit("a picture failed")
    if any(not os.path.exists(os.path.join(o.out, "img", n)) for n, _sp in rows):
        return None                                                    # (single pictures: the page and the sheet need all)
    page(rows, o.out)
    sheet(rows, o.out)
    with open(os.path.join(o.out, "buses.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({n: sp for n, sp in rows}, f, indent=0)
    return None


if __name__ == "__main__":
    main()
