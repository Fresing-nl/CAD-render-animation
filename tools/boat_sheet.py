"""The choice sheet of the boats (task 0837c1): every design of a type from the same three cameras in the same light – from the quay, from the
side, from above –, once in grey out of the water, so the whole hull shows, and once afloat in one paint; and the page the owner ticks.

    ~/venv/bin/python tools/boat_sheet.py --out tasks/0837_page/c1 --kind ctv          (its pictures; the kinds may run side by side)
    ~/venv/bin/python tools/boat_sheet.py --out tasks/0837_page/c1 --page --task 0837c1 --title "…"       (the page, from all pictures there)

The page's look and its Copy bar are ``tools/vehicle_sheet.py``'s. The cameras stand as far off as the largest design of the type needs.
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
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import vehicle_sheet as VS                                                # noqa: E402

GREY = "#8A8D8F"
VIEWS = {"quay": "bow quarter, from the quay", "side": "side", "above": "from above"}
QUAY = 4.6                                                                 # m over the water: a quay of 3 m and a person on it
TYPES = {"ctv": ("Crew transfer vessels", "BLUE", {"ctv_long_foredeck": "crane", "ctv_wheelhouse_forward": "crane", "ctv_axe_bows": "container", "ctv_large": "both"}),
         "small": ("Small boats", "ORANGE", {"rib_console": "clear", "landing_craft": "clear", "work_boat": "gear"})}


def cameras(sizes):
    """{view: (place, aim, lens share)}: the same for all designs of a type."""
    long, wide, high = max(s.length for s in sizes), max(s.width for s in sizes), max(s.height for s in sizes)
    half = VS.SENSOR / VS.LENS / 2
    out = {}
    for view, turn, up in (("quay", 40, None), ("side", 90, None), ("above", 145, 44)):
        a = math.radians(turn)
        across = long * abs(math.sin(a)) + wide * abs(math.cos(a))
        deep = (long * abs(math.cos(a)) + wide * abs(math.sin(a))) / 2
        away = max(across / 2, high / 2 / VS.SHAPE) * 1.02 / half + deep * .8
        z = high * .36
        away *= 1.14 if view == "above" else 1.0
        if up is None:
            out[view] = ((away * math.cos(a), -away * math.sin(a), QUAY), (0, 0, z))
        else:
            b = math.radians(up)
            out[view] = ((away * math.cos(a) * math.cos(b), -away * math.sin(a) * math.cos(b), away * math.sin(b)), (0, 0, high * .12))
    return out


def _water():
    """A calm harbour: dark, small ripples; a picture's water, not the app's sea."""
    import bpy
    m = bpy.data.materials.new("water")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.018, .05, .058, 1), .06
    at, noise, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .75, 6
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .55, .16
    nt.links.new(at.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def pictures(kind, ids, folder, width, samples):
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import boats as B
    from fresing_render.core import boats as C
    from fresing_render.core.boats import looks
    from fresing_render.core.ship_setup import mark_colour
    scene = bpy.context.scene
    os.makedirs(folder, exist_ok=True)
    cam, sun = VS._stage(scene)
    floor = scene.objects["floor"]
    dry, wet = floor.active_material, _water()
    floor.scale = (6, 6, 1)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising, c.transparent_max_bounces = "CYCLES", samples, True, 24
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * VS.SHAPE), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    _title, scheme, loads = TYPES[kind]
    sizes = {i: C.design(i).size({}) for i in loads}
    views = cameras(list(sizes.values()))
    for i in ids:
        t = time.time()
        s = sizes[i]
        sp = C.change(C.new(kind, design=i, load=loads[i]), paint={"scheme": scheme})
        ob = B.add(scene, sp, (-(s.bow + s.stern) / 2, 0, 0), lights=False)
        for look in ("colour", "grey"):
            if look == "grey":
                for o in (ob, *ob.children_recursive):
                    for key in {*looks.PAINT.values(), "boot", "under"}:
                        if "fr_ship_" + key in o:
                            g = int(GREY[1:3], 16) / 255
                            lin = [((v + .055) / 1.055) ** 2.4 for v in (g, g * 1.02, g * 1.035)]
                            o["fr_ship_" + key] = [v * (.30 if key == "mark" else .82 if key == "under" else 1) for v in lin]
                    if "fr_ship_wear" in o:
                        o["fr_ship_wear"] = 0.0
                    o.update_tag()
            floor.data.materials[0] = dry if look == "grey" else wet
            floor.location.z = -s.deep - .02 if look == "grey" else 0.0
            for view, (at, aim) in views.items():
                at, aim = Vector(at), Vector(aim)
                cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
                side = Vector((at.x, at.y, 0)).normalized()
                sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
                r.filepath = os.path.join(folder, f"{i}_{look}_{view}.jpg")
                bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        print(f"{i}: {time.time() - t:.0f} s", flush=True)


def about(i, kind):
    """Its size and weight, what it is, what it can be made with."""
    from fresing_render.core import boats as C
    d = C.design(i)
    f = d.floats(C.new(kind, design=i))
    return f"{d.about} {f.length:.1f} m long, {f.beam:.1f} m wide, {f.draught + f.below:.2f} m deep in the water, about {f.weight:.0f} t. {f.propulsion.capitalize()}."


def page(task, title, size):
    from fresing_render.core import boats as C
    e, n, over, each = html.escape, 0, "", ""

    def img(i, look, view, name):
        return (f'<img src="img/{i}_{look}_{view}.jpg" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(name)}, {VIEWS[view]}, '
                f'{"grey, out of the water" if look == "grey" else "in colour, afloat"}">')
    for kind, (head, _scheme, loads) in TYPES.items():
        cards = ""
        for i in loads:
            n += 1
            name = C.design(i).title
            cards += f'<a href="#d{n}"><figure>{img(i, "colour", "quay", name)}</figure><b>{n} · {e(name)}</b></a>'
            each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(name)}</h2></label><p>{e(about(i, kind))}</p>'
                     f'<div class="six">{"".join(f"<figure>{img(i, p, v, name)}</figure>" for p in ("colour", "grey") for v in VIEWS)}</div>'
                     f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
        over += f'<h2>{e(head)}</h2><div class="all" style="margin-bottom:34px">{cards}</div>'
    script = VS.SCRIPT.replace("__TASK__", json.dumps(task).replace("<", chr(92) + "u003c"))
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{VS.STYLE}</style></head><body><header class="band top"><div class="in"><h1>{e(title)}</h1>'
            "<p>Tick every boat you want in the app: as many as you like. All boats of a type have the same paint, cameras and light, so you compare the shapes only; every "
            "boat gets the app's other paints too. The grey pictures show the boat out of the water. You can also ask for a mix, for example “the wheelhouse of 3 on 1”. "
            "Then press Copy my picks and paste the line in the chat.</p></div></header>"
            f'<section class="band"><div class="in">{over}</div></section><main class="band"><div class="in">{each}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="A mix, or what is missing? (optional)" aria-label="A mix, or what is missing">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{script}</script></body></html>\n')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--kind", choices=list(TYPES))
    p.add_argument("--designs", default="", help="ids, by commas; else all of the kind")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--page", action="store_true", help="write the page")
    p.add_argument("--task", default="0837c1")
    p.add_argument("--title", default="Which boats?")
    a = p.parse_args(argv)
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    if a.kind:
        fresing_render.register()
        try:
            pictures(a.kind, [i for i in a.designs.split(",") if i] or list(TYPES[a.kind][2]), os.path.join(a.out, "img"), a.width, a.samples)
        finally:
            fresing_render.unregister()
    if a.page:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(a.task, a.title, (a.width, round(a.width * VS.SHAPE))))
        print(os.path.join(a.out, "index.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
