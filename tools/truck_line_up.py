"""A line-up of random trucks (task 0883l): one picture each, put together on sheets and on a page the owner ticks.

    ~/venv/bin/python tools/truck_line_up.py --out tasks/0883_page/l                 (three of every use, about 15 min on 4 cores)
    ~/venv/bin/python tools/truck_line_up.py --out /tmp/l --uses sand,heavy --each 2 --width 480

The trucks are what ``truck_uses`` draws from the numbers shown under them: nothing is chosen by hand. Three programs draw side by side.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
SHAPE = .5


def draw_list(uses: list, each: int, first: int) -> list:
    """[(use, number, spec)]: for each use the first numbers whose type, body or trailer differ (when there are no more: whose set-up differs)."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_uses as U
    types = tuple(d.id for d in V.designs_of("truck", offered=False) if d.frame is not None)          # (the cabs wait for his OK)
    out = []
    for q, u in enumerate(uses or [u.id for u in U.uses()]):          # (other numbers for each use: a number's colours and things are alike in all)
        first, seen = first + (100 if q else 0), []
        n = first
        while len([o for o in out if o[0] == u]) < each and n < first + 90:
            sp = V.random_spec(n, {"design": types, "use": u})
            key = (sp["design"], sp["body"], (sp.get("trailer") or {}).get("design"))
            if (key if n < first + 40 else U.set_up(sp)) not in seen:
                seen += [key, U.set_up(sp)] if n < first + 40 else [U.set_up(sp)]
                out.append((u, n, sp))
            n += 1
    return out


def words(sp: dict) -> str:
    """What it is, in one line."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_uses as U
    t = sp.get("trailer") and {k: v for k, v in sp["trailer"].items() if k != "legs"} | {"legs": "down"}
    return V.title(sp) + (f" + {V.title(t)[:1].lower() + V.title(t)[1:]}" if t else "") + f", {U.length(sp):.1f} m"


def pictures(rows: list, folder: str, width: int, samples: int) -> None:
    import bpy
    import vehicle_sheet as S
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    import trailer_line_up as T
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam, sun = S._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * SHAPE), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    r.threads_mode, r.threads = "FIXED", 2
    for name, sp in rows:
        row = T.train(sp) if isinstance(sp, dict) else sp                # (a list: things that stand beside each other, [(spec, x, y)])
        roots = [B.add(scene, {k: v for k, v in one.items() if k != "trailer"}, at=(x, y, 0), lights=False) for one, x, y in row]
        sizes = [(V.design_of(one).size(one), x, y) for one, x, y in row]
        high, front = max(z.height for z, _x, _y in sizes), max(z.front + x for z, x, _y in sizes)
        for root in roots:
            B.set_level(root, "NEAR")
        long, wide = front - min(z.rear + x for z, x, _y in sizes), max(y for _z, _x, y in sizes) - min(y for _z, _x, y in sizes) + 2.5
        side_by_side = len({y for _z, _x, y in sizes}) > 1
        half, a = S.SENSOR / S.LENS / 2, math.radians(24 if side_by_side else 48)
        across, deep = long * math.sin(a) + wide * math.cos(a), (long * math.cos(a) + wide * math.sin(a)) / 2
        away = max(across / 2, high / 2 / SHAPE) * 1.06 / half + deep * .72
        middle, mid_y = front - long / 2, sum(y for _z, _x, y in sizes) / len(sizes)
        aim = Vector((middle + long * .035, mid_y, high * .46))
        eye = Vector((middle + away * math.cos(a), mid_y - away * math.sin(a), 15.0 if side_by_side else 2.6))
        cam.matrix_world = Matrix.Translation(eye) @ (eye - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((eye.x - middle, eye.y - mid_y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, name)
        bpy.ops.render.render(write_still=True)
        print(name, words(sp) if isinstance(sp, dict) else f"{len(sp)} side by side", flush=True)
        for root in roots:
            B.remove(scene, root)


def page(rows: list, folder: str) -> None:
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import truck_uses as U
    body, last = [], ""
    for name, sp in rows:
        u = U.use(sp["use"])
        if u.id != last:
            body.append(f"{'</div>' if last else ''}<h2>{html.escape(u.label)}</h2><div class=row>")
            last = u.id
        body.append(f"<figure><a href='img/{name}'><img loading=lazy src='img/{name}' alt=''></a><figcaption>{html.escape(words(sp))}<br><label><input type=checkbox data-n='{name[:-4]}'> odd</label> "
                    f"<input class=say data-n='{name[:-4]}' placeholder='what is odd'></figcaption></figure>")
    missing = ", ".join(u.label.lower() for u in U.USES if not u.ways)
    text = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Random trucks</title>
<style>body{{font:16px/1.45 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:16px 16px 90px;background:#fff;color:#1c1f22}}h2{{margin:26px 0 8px;font-size:20px}}
.row{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:14px}}figure{{margin:0}}img{{width:100%;border-radius:6px;display:block}}figcaption{{font-size:14px;margin-top:4px}}
.say{{width:60%;font:inherit}}#bar{{position:fixed;left:0;right:0;bottom:0;background:#1c1f22;color:#fff;padding:12px 16px}}button{{font:inherit;padding:6px 16px;margin-right:12px}}</style>
<h1>Random trucks, by what they are for</h1>
<p>Nothing here is chosen by hand: the app drew these {len(rows)} trucks from numbers, for each use the first ones that differ in type, body or trailer. Look at <b>what goes together</b> – truck, axles, body, trailer, colours, things on it. The shapes are still
the first ones; the better cabs, chassis and bodies come from the other tasks.</p>
<p>Not here yet, because their bodies are not made: {html.escape(missing)}. Known: heavy haulage should have a truck with four axles; there is no such tractor yet.</p>
{''.join(body)}</div>
<div id=bar><button onclick="go()">Copy</button><span id=out>Tick what is odd, then Copy, and paste it in the chat. Nothing ticked = all right.</span></div>
<script>function go(){{const o=[];document.querySelectorAll('input[type=checkbox]').forEach(c=>{{const s=document.querySelector('.say[data-n="'+c.dataset.n+'"]').value.trim();if(c.checked||s)o.push(c.dataset.n+(s?': '+s:''))}});
const t='0883l line-up: '+(o.length?'odd: '+o.join('; '):'all right');document.getElementById('out').textContent=t;navigator.clipboard&&navigator.clipboard.writeText(t)}}</script></html>"""
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    if all(os.path.exists(os.path.join(folder, "img", n)) for n, _sp in rows):       # the same page as one file, to send
        import base64
        for n, _sp in rows:
            with open(os.path.join(folder, "img", n), "rb") as f:
                data = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
            text = text.replace(f"<a href='img/{n}'><img loading=lazy src='img/{n}' alt=''></a>", f"<img src='{data}' alt=''>")
        with open(os.path.join(folder, "random-trucks.html"), "w", encoding="utf-8") as f:
            f.write(text)
    json.dump({n: V.write(sp) for n, sp in rows}, open(os.path.join(folder, "trucks.json"), "w"), indent=0)


def main() -> None:
    import bpy                                                         # noqa: F401  (the shapes need its mathutils)
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", required=True)
    a.add_argument("--uses", default="")
    a.add_argument("--each", type=int, default=3)
    a.add_argument("--first", type=int, default=1, help="the first number")
    a.add_argument("--width", type=int, default=800)
    a.add_argument("--samples", type=int, default=12)
    a.add_argument("--part", default="", help="(for itself) 0/3")
    a.add_argument("--only", default="", help="names of single pictures to draw again")
    a.add_argument("--page", action="store_true", help="the page alone, no pictures")
    o = a.parse_args()
    rows = [(f"{u}_{n}.jpg", sp) for u, n, sp in draw_list([u for u in o.uses.split(",") if u], o.each, o.first)]
    img = os.path.join(o.out, "img")
    os.makedirs(img, exist_ok=True)
    if o.only:
        rows = [r for r in rows if r[0][:-4] in o.only.split(",")]
    if o.part:
        k, n = (int(x) for x in o.part.split("/"))
        return pictures(rows[k::n], img, o.width, o.samples)
    if not o.only:
        page(rows, o.out)
    if o.page:
        return None
    n = min(3, len(rows))
    jobs = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--part", f"{k}/{n}"]) for k in range(n)]
    if any([j.wait() for j in jobs]):
        raise SystemExit("a picture failed")
    return None


if __name__ == "__main__":
    main()
