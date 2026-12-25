"""The choice sheet of one kind of vehicle (task 0836b): every design from the same three cameras in the same light, in one grey
and in a colour that suits it, as pictures and a page the owner ticks and copies one line from (0836c1 – f4, round 1).

    ~/venv/bin/python tools/vehicle_sheet.py truck --task 0836c1 --out tasks/0836_page/c1 --with body=tractor
    ~/venv/bin/python tools/vehicle_sheet.py semi_box,semi_tipper --out /tmp/sheet --also semi_tipper_box:tip=up@rear     (several kinds, one more state)
    ~/venv/bin/python tools/vehicle_sheet.py van --designs van_a,van_b --out /tmp/sheet --width 480 --samples 8     (a quick look)

Without ``--designs`` it takes all designs the kind offers. A design that is not made with a choice of ``--with`` keeps its own first one.
The cameras stand as far off as the largest design of its kind needs, so a small vehicle looks small beside the others of its kind. About 11 s a
picture at the usual size on 4 cores (measured with the van of 0836b), six pictures a design: run one sheet at a time.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
GREY = "#808080"
VIEWS = ("front", "side", "rear")
SAID = {"front": "front corner, at eye height", "side": "side", "rear": "rear corner"}
LENS, SENSOR, SHAPE = 50.0, 36.0, 0.625                                   # mm, mm, a picture's height by its width


def cameras(sizes: list, shape: float = SHAPE) -> dict:
    """{view: (place, aim)} for a vehicle whose middle stands at x = 0: the same for all, by the largest of ``sizes`` (core ``Size``)."""
    long, wide, high = max(s.length for s in sizes), max(s.width for s in sizes), max(s.height for s in sizes)
    half = SENSOR / LENS / 2
    aim = (0.0, 0.0, high * .46)
    out = {}
    for view, turn in (("front", 38), ("side", 90), ("rear", 180 - 38)):
        a = math.radians(turn)
        across = long * abs(math.sin(a)) + wide * abs(math.cos(a))             # as wide as it looks from there
        deep = (long * abs(math.cos(a)) + wide * abs(math.sin(a))) / 2          # its near corner stands closer by this
        away = max(across / 2, high / 2 / shape) * 1.10 / half + deep * .75
        out[view] = ((away * math.cos(a), -away * math.sin(a), 1.65), aim)
    return out


def specs(kind: str, ids: list, wish: dict) -> list:
    """One vehicle per design with the wished choices, as far as the design is made with them."""
    from fresing_render.core import vehicles as V
    out = []
    for i in ids:
        sp = V.new(kind, design=i, dirt=0.0, seed=len(out) + 1)
        for n, v in wish.items():
            if V.get(kind).field(n) is None or v not in V.get(kind).field(n).ids():
                raise SystemExit(f"{kind} has no choice {n}={v}")
            if not V.why_not(sp, n, v):
                sp = V.change(sp, **{n: v})
        out.append(sp)
    return out


def _stage(scene):
    """The one light all pictures share: an open sky with the sun over the camera's shoulder, a plain light floor."""
    import bpy
    w = bpy.data.worlds.new("sheet")
    w.use_nodes = True
    scene.world = w
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation, sky.sun_rotation, sky.sun_disc = math.radians(38), math.radians(155), False
    bg = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBackground")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .12
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, math.radians(2)
    scene.collection.objects.link(sun)
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.42, .42, .41, 1), .9
    me.materials.append(m)
    scene.collection.objects.link(bpy.data.objects.new("floor", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.sensor_width, cam.data.clip_end = LENS, SENSOR, 2000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, sun


def also(texts: list) -> dict:
    """``semi_tipper_box:tip=up@rear`` -> {design: [({field: choice}, view)]}: one more picture of a design in another state."""
    out = {}
    for t in texts:
        i, _, rest = t.partition(":")
        rest, _, view = rest.partition("@")
        out.setdefault(i, []).append((dict(w.split("=", 1) for w in rest.split("+")), view or "front"))
    return out


def also_name(design: str, n: int) -> str:
    return f"{design}_also_{n + 1}.jpg"


def pictures(sps: list, folder: str, width: int = 960, samples: int = 16, say=print, more: dict | None = None, shape: float = SHAPE) -> None:
    """``<design>_<grey | colour>_<view>.jpg`` for every vehicle, and one per state asked for with ``also``."""
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    B.FOLDER[0] = ""                                                  # a draft changes between two sheets: never an older shape from the cache
    scene = bpy.context.scene
    os.makedirs(folder, exist_ok=True)
    cam, sun = _stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * shape), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    kinds = {}
    for sp in sps:
        kinds.setdefault(sp["kind"], []).append(V.design_of(sp).size(sp))
    views = {k: cameras(sizes, shape) for k, sizes in kinds.items()}

    def shoot(name, at, aim):
        at, aim = Vector(at), Vector(aim)
        look = (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        cam.matrix_world = Matrix.Translation(at) @ look
        # the light turns with the camera: every side is seen in the same one
        side = Vector((at.x, at.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, name)
        bpy.ops.render.render(write_still=True)

    def stand(sp):
        size = V.design_of(sp).size(sp)
        ob = B.add(scene, sp, (-(size.front + size.rear) / 2, 0, 0), lights=False)
        B.set_level(ob, "NEAR")
        return ob, size
    for sp in sps:
        t = time.time()
        ob, _size = stand(sp)
        for paint, colour in (("grey", GREY), ("colour", V.design_of(sp).colour)):
            B.change(scene, ob, paint={"scheme": "one", "c1": colour})
            for view, (at, aim) in views[sp["kind"]].items():
                shoot(f"{sp['design']}_{paint}_{view}.jpg", at, aim)
        B.remove(scene, ob)
        extra = (more or {}).get(sp["design"], [])
        for n, (wish, view) in enumerate(extra):
            q = V.change(sp, **wish, paint={"scheme": "one", "c1": V.design_of(sp).colour})
            ob, size = stand(q)
            shoot(also_name(sp["design"], n), *cameras([size], shape)[view])
            B.remove(scene, ob)
        say(f"{sp['design']}: {6 + len(extra)} pictures, {time.time() - t:.0f} s")


STYLE = """:root{color-scheme:light dark;--bg:light-dark(#fff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd);--line:light-dark(#ccd3d9,#36424c);--green:light-dark(#2f6a1b,#7ed65b);--fill:light-dark(#e8f4e2,#1d3117);--deep:#1a2027}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:170px}
.band{padding:28px max(4vw,16px)}.in{max-width:1500px;margin:auto}.top{background:var(--deep);color:#e9edf0}h1{font-size:36px;line-height:1.1;margin:0 0 10px}h2{font-size:25px;margin:0 0 12px}p{margin:0 0 10px;max-width:75ch}
img{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}figure{margin:0}figcaption{font-size:14px;color:var(--soft);margin-top:4px}
.all h3{grid-column:1/-1;margin:14px 0 -8px;font-size:20px}main h1{margin:34px 0 14px;font-size:30px}.all{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,380px),1fr));gap:18px}.all a{color:inherit;text-decoration:none}.all b{display:block;margin-top:6px}
.d{border:2px solid var(--line);border-radius:8px;padding:18px;margin:0 0 24px}.d:has(input[type=checkbox]:checked){border-color:var(--green);background:var(--fill)}
.d label.h{display:flex;gap:14px;align-items:center;cursor:pointer;margin-bottom:12px}.d label.h h2{margin:0}.d input[type=checkbox]{width:28px;height:28px;flex:none;accent-color:#479b29}
.six{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:14px}input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:10px 12px;border:1px solid #55606a;border-radius:4px;background:#fff;color:#252e36;width:100%}
input:focus-visible,button:focus-visible{outline:3px solid #2a7fd0;outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:var(--deep);color:#e9edf0;padding:10px 16px;border-top:3px solid #479b29}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 10px;align-items:center}
#out{font:14px/1.4 "IBM Plex Mono",ui-monospace,Consolas,monospace;max-height:2.8em;overflow:auto;overflow-wrap:anywhere;grid-column:1/-1}
button{font:600 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:1px solid #479b29;background:#479b29;color:#0c1408;cursor:pointer}
@media(max-width:800px){.six{grid-template-columns:1fr}#bar .in{grid-template-columns:1fr}}"""

SCRIPT = """const $=s=>[...document.querySelectorAll(s)],N=__TASK__,K='pick-'+N,out=document.getElementById('out'),note=document.getElementById('note'),btn=document.getElementById('copy');
const ins=$('input');
function line(){const on=$('.d input[type=checkbox]').filter(i=>i.checked).map(i=>i.value+' ('+i.dataset.id+')');
const say=$('.d input[type=text]').filter(i=>i.value.trim()).map(i=>i.dataset.n+': '+i.value.trim());const n=note.value.trim();
return N+' pick: '+(on.join(', ')||'none')+(say.length?' · '+say.join(' · '):'')+(n?' · note: '+n:'')}
function show(){out.textContent=line()}
function save(){show();try{localStorage.setItem(K,JSON.stringify(ins.map(i=>i.type=='checkbox'?i.checked:i.value)))}catch(_){}}
try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.length==ins.length)ins.forEach((i,k)=>{if(i.type=='checkbox')i.checked=s[k];else i.value=s[k]})}catch(_){}
document.addEventListener('input',save);show();
btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my picks',1800)};
const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}};"""


def page(task: str, title: str, items: list, size: tuple = (960, 600), groups: dict | None = None, extra: dict | None = None) -> str:
    """The page. ``items`` = [(design id, title, one line on its size and choices)], numbered from 1 in this order. ``groups`` = {the first
    design of a kind: that kind's title}, ``extra`` = {design: [(picture, what it shows)]}."""
    groups, extra = groups or {}, extra or {}
    e = html.escape

    def img(i, paint, view, name):
        return (f'<img src="img/{e(i)}_{paint}_{view}.jpg" width="{size[0]}" height="{size[1]}" loading="lazy" '
                f'alt="{e(name)}, {SAID[view]}, {"grey" if paint == "grey" else "in colour"}">')
    head = lambda i, tag: f"<{tag}>{e(groups[i])}</{tag}>" if i in groups else ""                      # noqa: E731
    everyone = "".join(head(i, "h3") + f'<a href="#d{n}"><figure>{img(i, "grey", "front", name)}</figure><b>{n} · {e(name)}</b></a>' for n, (i, name, _m) in enumerate(items, 1))
    states = lambda i, name: ('<div class="six">' + "".join(                                          # noqa: E731
        f'<figure><img src="img/{e(f)}" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(name)}, {e(t)}"><figcaption>{e(t)}</figcaption></figure>' for f, t in extra[i])
        + "</div>") if i in extra else ""
    each = "".join(
        head(i, "h1") + f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(i)}"><h2>{n} · {e(name)}</h2></label><p>{e(more)}</p>'
        f'<div class="six">{"".join(img(i, p, v, name) for p in ("grey", "colour") for v in VIEWS)}</div>{states(i, name)}'
        f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>' for n, (i, name, more) in enumerate(items, 1))
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="claude:search" content="A choice sheet with pictures of vehicle designs side by side, in grey and in colour. Tick the designs you want, write a remark, and copy one line with the picks."><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STYLE}</style></head><body><header class="band top"><div class="in"><h1>{e(title)}</h1>'
            "<p>Tick every design you want in the app: as many as you like. All pictures have the same cameras and the same light; the grey ones show the shape alone. "
            "You can also ask for a mix, for example “the face of 2 on 5”. Then press Copy my picks and paste the line in the chat.</p></div></header>"
            f'<section class="band"><div class="in"><h2>Side by side</h2><div class="all">{everyone}</div></div></section>'
            f'<main class="band"><div class="in">{each}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="A mix, or what is missing? (optional)" aria-label="A mix, or what is missing">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps(task).replace("<", chr(92) + "u003c"))}</script></body></html>\n')


def about(sp: dict) -> str:
    """"6.10 m long, 2.52 m wide, 3.44 m high. Cab: Sleeper cab, Day cab." – its size, and what it can be made with."""
    from fresing_render.core import vehicles as V
    d, k = V.design_of(sp), V.get(sp["kind"])
    s = d.size(sp)
    out = ([d.about] if d.about else []) + [f"{s.length:.2f} m long, {s.width:.2f} m wide, {s.height:.2f} m high."]
    for f in k.fields if d.frame is None else ():                         # (a truck put together: what it can have says its own page)
        got = [o.label for o in f.options if o.id in d.only.get(f.id, f.ids())]
        if len(got) > 1 and f.id not in ("doors", "extra", "load", "legs"):
            out.append(f"{f.label}: {', '.join(got)}.")
    return " ".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", help="a kind's id, or several by commas: one page, each kind with cameras of its own")
    p.add_argument("--out", required=True, help="the page's folder: index.html and img/")
    p.add_argument("--task", default="0836", help="stands in the line the owner copies")
    p.add_argument("--title", default="")
    p.add_argument("--designs", default="", help="ids, by commas; else all the kind offers")
    p.add_argument("--with", dest="wish", nargs="*", default=[], metavar="FIELD=CHOICE")
    p.add_argument("--also", nargs="*", default=[], metavar="DESIGN:FIELD=CHOICE[@VIEW]", help="one more picture of a design in another state")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--shape", type=float, default=SHAPE, help="a picture's height by its width: lower for long, low vehicles")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--page-only", action="store_true", help="write the page again, keep the pictures")
    a = p.parse_args(argv)
    import bpy                                                            # first: it brings the other one
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    from fresing_render.core import vehicles as V
    kinds, sps, groups, wish = [k.strip() for k in a.kind.split(",")], [], {}, dict(w.split("=", 1) for w in a.wish)
    asked, more = [i.strip() for i in a.designs.split(",") if i.strip()], also(a.also)
    for kind in kinds:
        if V.get(kind) is None:
            print(f"no kind '{kind}': one of {', '.join(k.id for k in V.kinds())}")
            return 2
        ids = [i for i in asked if len(kinds) == 1 or V.design(i) is not None and V.design(i).kind == kind] or ([] if asked else [d.id for d in V.designs_of(kind)])
        if not ids and not asked:
            print(f"'{kind}' offers no design yet; drafts by --designs: {', '.join(d.id for d in V.designs_of(kind, offered=False))}")
            return 2
        if ids and len(kinds) > 1:
            groups[ids[0]] = V.get(kind).title
        sps += specs(kind, ids, {k: v for k, v in wish.items() if len(kinds) == 1 or V.field_of(V.new(kind, design=(ids or [V.designs_of(kind)[0].id])[0]), k) is not None})
    fresing_render.register()
    try:
        if not a.page_only:
            pictures(sps, os.path.join(a.out, "img"), a.width, a.samples, lambda t: print(t, flush=True), more, a.shape)
    finally:
        fresing_render.unregister()
    os.makedirs(a.out, exist_ok=True)
    label = lambda sp, w: ", ".join(next(o.label for o in V.get(sp["kind"]).field(f).options if o.id == v) for f, v in w.items())      # noqa: E731
    extra = {sp["design"]: [(also_name(sp["design"], n), label(sp, w)) for n, (w, _v) in enumerate(more[sp["design"]])] for sp in sps if sp["design"] in more}
    text = page(a.task, a.title or f"{V.get(kinds[0]).title}: which designs?", [(sp["design"], V.design_of(sp).title, about(sp)) for sp in sps], (a.width, round(a.width * a.shape)), groups, extra)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(os.path.join(a.out, "index.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
