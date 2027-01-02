"""Pictures of truck bodies, each on the truck that suits it (task 0883i): any state, level, side, in one grey under a low sun, in colour, or at dusk with the lamps on.

    ~/venv/bin/python tools/truck_special_sheet.py --out /tmp/p "mixer pose=work @rear !grey" "tank_fuel length=8.8 @front !colour level=close"

One picture per text: the body, its choices (``length`` = its length, ``cab=``, ``axles=`` … = the truck's own), ``@view`` (front, rear, side, right, top, close=<x,y,z> of the body looked at from
2.5 m; ``@cam=x,y,z,to x,y,z`` = from there to there, ``,lens``), ``!grey`` | ``!colour`` | ``!dusk``, ``level=near|close|light``, ``paint=r,g,b`` the body's colour,
``cabpaint=`` the cab's, ``as=`` the picture's name. ``--jobs 2`` renders in two programs side by side.; ``+vans`` = the app's own vans stand in a car transporter's places. ``--jobs 2`` renders in two programs side by side.
"""
from __future__ import annotations

import argparse
import warnings
import math
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
warnings.simplefilter("ignore", DeprecationWarning)
GREY = (.2, .2, .2)
SUIT = {  # body: the truck it stands on, the paint
    "tank_fuel": ("cab=day axles=6x2", (.55, .56, .56)), "tank_milk": ("cab=day axles=6x2", (.75, .76, .76)), "tank_water": ("cab=day axles=4x2", (.70, .20, .02)),
    "silo": ("cab=day axles=8x4", (.72, .73, .74)), "mixer": ("cab=day axles=8x4", (.62, .33, .02)), "concrete_pump": ("cab=day axles=8x4", (.70, .06, .03)),
    "refuse": ("cab=day axles=6x2", (.62, .64, .63)), "vacuum": ("cab=day axles=6x2", (.03, .13, .30)), "sweeper": ("cab=day axles=4x2", (.70, .28, .01)),
    "road_works": ("cab=day axles=4x2", (.75, .30, .01)), "gritter": ("cab=day axles=4x4", (.75, .27, .01)), "slide_bed": ("cab=day axles=4x2", (.70, .50, .02)),
    "heavy_recovery": ("cab=day axles=8x4", (.70, .45, .01)), "car_transporter": ("design=truck_town cab=day axles=4x2", (.05, .16, .36)), "cherry_picker": ("cab=day axles=4x2", (.68, .69, .68)),
    "glass_bank": ("cab=day axles=6x2 crane=loader", (.02, .16, .36)), "refuse_side": ("cab=day axles=6x2", (.72, .73, .72)), "refuse_front": ("cab=day axles=6x4", (.02, .16, .09)),
    "refuse_crane": ("cab=day axles=6x2 crane=loader", (.72, .73, .72)), "refuse_drum": ("cab=day axles=6x2", (.72, .73, .72)), "food_waste": ("design=truck_town cab=day axles=4x2", (.62, .64, .63)),
    "feed": ("cab=day axles=6x2", (.70, .70, .68)), "tank_gas": ("cab=day axles=4x2", (.70, .71, .71)), "suction_dig": ("cab=day axles=6x4", (.80, .55, .02)),
    "workshop": ("cab=day axles=4x2", (.60, .06, .03)), "cable_drums": ("cab=day axles=6x4", (.02, .16, .09)), "winch": ("cab=day axles=4x4", (.62, .36, .02)),
    "hot_box": ("cab=day axles=4x2", (.75, .30, .01)), "tar_sprayer": ("cab=day axles=4x2", (.70, .70, .68)), "road_marking": ("cab=day axles=6x2", (.75, .75, .74)),
    "tow_truck": ("cab=day axles=4x2", (.62, .06, .03)),
    "fire_engine": ("cab=day axles=4x4", (.55, .012, .012)), "fire_ladder": ("design=truck_town cab=day axles=4x2", (.55, .012, .012)), "fire_rescue": ("cab=day axles=4x4 crane=loader crane_at=behind_cab", (.55, .012, .012)),
    "fire_tank": ("cab=day axles=4x4", (.55, .012, .012)), "fire_command": ("design=truck_town cab=day axles=4x2", (.55, .012, .012))}

THING = {"fuel_cabinet": "doors", "side_locker": "doors"}                  # which of its choices a word after ":" is


def spec(text):
    from fresing_render.core import vehicles as V
    words = text.split()
    body, rest = words[0], [w for w in words[1:] if "=" in w and w[0] not in "@!"]
    truck = dict(w.split("=", 1) for w in SUIT.get(body, ("axles=6x2",))[0].split())
    level, own, hang = "near", {}, {}
    for w in rest:
        k, x = w.split("=", 1)
        if k == "level":
            level = x
        elif k in ("cabpaint", "as", "ready") or k == "paint" and "," in x:            # (a body may have a choice called paint: paint=yellow)
            continue
        elif k in ("cab", "axles", "height", "design", "permit", "crane", "guards", "hubs", "rim", "tyre", "twins"):
            truck[k] = x
        elif k == "wheelbase":
            truck[k] = float(x)
        elif k in ("left", "right", "rear", "front"):                               # a thing in its state: rear=crash_cushion:down, or rear=crash_cushion:kind~whole:boxes~alu
            truck[k] = [[q.split(":")[0], dict(w.split("~") if "~" in w else (THING.get(q.split(":")[0], "pose"), w) for w in q.split(":")[1:])] if ":" in q else q for q in x.split(",")]
        elif k.startswith("crane_"):
            hang[k] = float(x) if re.fullmatch(r"-?[\d.]+", x) else x
        else:
            own["body_" + k] = float(x) if re.fullmatch(r"-?[\d.]+", x) else x
    if truck.get("crane") == "none":
        truck = {k: x for k, x in truck.items() if not k.startswith("crane_")}          # no crane has no place either
    ids = [d.id for d in V.designs_of("truck", offered=False)]
    design = truck.pop("design", "truck_site" if "truck_site" in ids else ids[0])
    sp = V.new("truck", design=design)
    sizes = V.field_of(sp, "cab").ids()
    if truck.get("cab") not in sizes:
        truck["cab"] = next((s for s in ("day", "short_day", *sizes) if s in sizes))
    sp, said = V.change_said(sp, body=body, **truck, **hang)
    if own:
        ids = {f.id: f.ids() for f in V.fields(sp) if f.sort == "one"}                 # ("rooms=3" is a choice, not a number)
        own = {k: next((i for i in ids.get(k, ()) if isinstance(x, float) and i == f"{x:g}"), x) for k, x in own.items()}
        sp, more = V.change_said(sp, **own)
        said = [*said, *more]
    for k, x in {"body": body, **own}.items():
        if sp.get(k) != x:
            print(f"  note: {k} wished {x}, is {sp.get(k)}: {said}")
    return sp, level


KEPT = {}


def keep(but=()):
    """Many pictures in one go: a cab, wheel or box that was made once is taken again (a third of a picture's time). ``but`` = modules that are drawn anew each time."""
    import copy
    from fresing_render.core.vehicles import modular
    if getattr(modular.model_of, "keeps", False):
        return
    first = modular.model_of

    def model_of(p, level, split, budget):
        if p.module.id in but:
            return first(p, level, split, budget)
        k = (p.key, level, split)
        if k not in KEPT:
            if len(KEPT) > 80:
                KEPT.pop(next(iter(KEPT)))
            KEPT[k] = first(p, level, split, budget)
        m = copy.copy(KEPT[k])
        for what, x in vars(m).items():                                    # its lists and parts are new ones: a vehicle moves and renames them
            if isinstance(x, (list, dict)):
                setattr(m, what, [q.moved() if hasattr(q, "moved") else q for q in x] if isinstance(x, list) else dict(x))
        return m
    model_of.keeps = True
    modular.model_of = model_of
def with_vans(sp, level, most=1):
    """A car transporter whose places are made for the app's own vans, and the vans standing in them -> (spec, parts in the truck's frame)."""
    import numpy as np
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import car_decks as C, truck_frame as F
    from fresing_render.core.vehicles.bodies import car_transporter as T
    vans = []
    for d in V.designs_of("van", offered=False):
        q = V.new("van", design=d.id)
        ps = F.make(q, level)[0].parts if d.frame is F.FRAME else d.make(q, level).parts
        c = C.measured(np.concatenate([p.V for p in ps]))
        if c.length <= 6.05 and c.height <= 2.7:
            vans.append((c, ps))
    vans = (vans * most)[:most]
    own = [["own", {"length": round(min(c.length, 6.0), 2), "width": round(min(c.width, 2.2), 2), "height": round(min(c.height, 2.6), 2)}] for c, _p in vans]
    sp = V.change(sp, body_look="yours", body_cars=own)
    lay = F.FRAME.layout(sp)
    v = lay.body_values()
    w, out = T.works(T.Shop(v), v), []
    for k, s in enumerate(w.load.stands):
        i = min(range(len(vans)), key=lambda i: abs(vans[i][0].length - s.car.length))
        M = w.car_matrix(k)
        out += [p.moved(M[:3, :3], M[:3, 3] + [lay.body_front, 0, lay.frame_z]) for p in vans[i][1]]
    return sp, out


def picture(text, out, width=960, samples=24, elevation=None):
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core import lamps as LA
    from fresing_render.core.vehicles import truck_frame as F
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    row = text.startswith("lineup")                                       # every body on its truck, side by side
    sp, level = spec("tank_fuel" if row else text)
    view = next((w[1:] for w in text.split() if w[0] == "@"), "front")
    look = next((w[1:] for w in text.split() if w[0] == "!"), "grey")
    body = text.split()[0]
    guests = []
    if "+vans" in text.split():
        sp, guests = with_vans(sp, level)
    m, size = F.make(sp, level), V.design_of(sp).size(sp)
    m.parts = [*m.parts, *guests]
    lay = F.FRAME.layout(sp)
    said = dict(w.split("=", 1) for w in text.split() if "=" in w and w[0] not in "@!")
    rgb = lambda s: tuple(float(c) for c in s.split(","))                        # noqa: E731
    paint = rgb(said["paint"]) if "," in said.get("paint", "") else SUIT.get(body, ("", (.5, .1, .02)))[1]
    cab_paint = rgb(said["cabpaint"]) if "cabpaint" in said else paint
    zones = {}
    if "ready" in said:                                                   # a ready paint of the body: each part in its own colour (task 0894f)
        from fresing_render.core.vehicles import paint as PA
        r = next(r for r in F.module("body", body).ready if r.id == said["ready"])
        got = {k: tuple(PA.linear(c)) for k, c in r.paint.items() if str(c).startswith("RAL")}
        cab_paint, paint = got["c1"], got["c2"]
        zones = {4: got.get("vessel", paint), 5: got.get("second", paint), 6: got.get("works", paint)}
    by = {}
    for p in m.parts if not row else ():
        by.setdefault((p.mat, p.lamp if look == "dusk" and p.lamp else "", zones.get(p.zone, paint) if p.zone else cab_paint), []).append(p)
    if row:
        everyone = []
        for k, i in enumerate(SUIT):
            q, half = F.make(spec(i)[0], "near"), 6
            shift = (13.5 * (k // half), -5.2 * (k % half), 0)
            for p in q.parts:
                p = p.moved(t=shift)
                everyone.append(p)
                by.setdefault((p.mat, "", SUIT[i][1]), []).append(p)
        m.parts = everyone
    on = {q.name: q for q in m.lamps}
    lit = LA.STATES.get("WORKING", next(iter(LA.STATES.values())))[2]
    for (mat, lamp, colour), ps in by.items():
        n, V0, T0, N0 = 0, [], [], []
        for p in ps:
            V0.append(p.V), T0.append(np.asarray(p.T) + n), N0.append(p.N)
            n += len(p.V)
        P, T, N = np.concatenate(V0), np.concatenate(T0), np.concatenate(N0)
        me = bpy.data.meshes.new(mat)
        me.vertices.add(len(P)), me.loops.add(3 * len(T)), me.polygons.add(len(T))
        me.vertices.foreach_set("co", P.astype(np.float32).ravel())
        me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
        me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
        me.update(calc_edges=True)
        me.normals_split_custom_set_from_vertices(N.astype(np.float32))
        ob = bpy.data.objects.new(mat, me)
        scene.collection.objects.link(ob)
        q = on.get(lamp.split(":")[0])
        lv = abs(lit.get(LA.KINDS[q.kind].function, 0)) if q and not lamp.endswith(":reflector") else 0
        if lv:
            k = LA.KINDS[q.kind]
            g = bpy.data.materials.new("lit")
            g.use_nodes = True
            bs = g.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = (*k.colour, 1)
            bs.inputs["Emission Color"].default_value, bs.inputs["Emission Strength"].default_value = (*k.colour, 1), .6 if q.kind.startswith(("tape", "reflector")) else 9.0
            me.materials.append(g)
        elif look == "grey" and mat not in ("glass", "clear", "smoke", "pane", "rubber") or mat in ("body", "tarp"):
            g = bpy.data.materials.new("paint")
            g.use_nodes = True
            bs = g.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = (*(GREY if look == "grey" else colour), 1)
            bs.inputs["Roughness"].default_value = .5 if look == "grey" else .32
            me.materials.append(g)
        else:
            me.materials.append(B.material(mat))
    w = scene.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    nt = w.node_tree
    sky, bg = nt.nodes.new("ShaderNodeTexSky"), nt.nodes["Background"]
    sky.sun_elevation, sky.sun_disc = math.radians(3 if look == "dusk" else 30), False
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = {"grey": .07, "dusk": .05}.get(look, .11)
    fl = bpy.data.meshes.new("floor")
    fl.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.33, .33, .32, 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
    fl.materials.append(fm)
    scene.collection.objects.link(bpy.data.objects.new("floor", fl))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_end = 50, 2000
    scene.collection.objects.link(cam)
    scene.camera = cam
    V1 = np.concatenate([p.V for p in m.parts])
    lo, hi = V1.min(0), V1.max(0)
    mid = (lo + hi) / 2
    shape = .56
    if view.startswith("close="):
        x, y, z = (float(c) for c in view[6:].split(",")[:3])
        far = float(view.split(",")[3]) if view.count(",") > 2 else 2.6
        aim = Vector((lay.body_front - x, y, z + lay.frame_z))
        d = Vector((-.55 if x > lay.bed / 2 else .55, 1.0 if y >= 0 else -1.0, .28)).normalized()
        at = aim + d * far
    elif view.startswith("cam="):
        q = [float(c) for c in view[4:].split(",")]
        at, aim = (Vector((lay.body_front - x, y, z + lay.frame_z)) for x, y, z in (q[:3], q[3:6]))
    else:
        turn_ = {"front": 38, "side": 90, "rear": 142, "right": -40, "rightside": -90, "rearright": -142, "top": 128}[view]
        a = math.radians(turn_)
        long, wide, high = hi - lo
        across, deep = long * abs(math.sin(a)) + wide * abs(math.cos(a)), (long * abs(math.cos(a)) + wide * abs(math.sin(a))) / 2
        away = max(across / 2, high / 2 / shape * (1.16 if high > 4.2 else 1)) * 1.06 / .36 + deep * .7
        aim = Vector((mid[0], mid[1], (lo[2] + hi[2]) * .48))
        at = Vector((mid[0] + away * math.cos(a), mid[1] + away * math.sin(a), 6.5 if view == "top" else 1.75))
    if view.startswith("cam=") and view.count(",") > 5:
        cam.data.lens = float(view.split(",")[6])
    if row:
        aim = Vector((mid[0] - 3.0, mid[1], 0))
        at = aim + Vector((-.70, .52, .40)).normalized() * 62
    cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    side = (at - aim)
    side.z = 0
    side = Matrix.Rotation(math.radians(62 if look == "grey" else 42), 3, "Z") @ side.normalized()
    e = math.radians(20 if look == "grey" else 38)
    sun.matrix_world = Vector((side.x * math.cos(e), side.y * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    sun.data.energy, sun.data.angle = {"grey": 3.4, "dusk": .0}.get(look, 2.7), math.radians(1.2)
    scene.collection.objects.link(sun)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y = width, round(width * shape)
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    r.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"{os.path.basename(out)}: {sum(len(p.T) for p in m.parts):,} triangles, {size.length:.2f} x {size.width:.2f} x {size.height:.2f} m, really {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2]:.2f}", flush=True)


def name_of(text):
    own = re.search(r"\bas=(\S+)", text)
    if own:
        return own.group(1) + ".jpg"
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:90] + ".jpg"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--width", type=int, default=960)
    a.add_argument("--samples", type=int, default=24)
    a.add_argument("--jobs", type=int, default=1)
    a.add_argument("texts", nargs="+")
    o = a.parse_args()
    os.makedirs(o.out, exist_ok=True)
    if o.jobs > 1 and len(o.texts) > 1:
        got = [subprocess.Popen([sys.executable, __file__, "--out", o.out, "--width", str(o.width), "--samples", str(o.samples), *o.texts[k::o.jobs]]) for k in range(min(o.jobs, len(o.texts)))]
        return max(p.wait() for p in got)
    if len(o.texts) > 1:
        import bpy  # noqa: F401  (brings mathutils)
        sys.path[:0] = [p for p in (ROOT,) if p not in sys.path]
        keep()
    bad = 0
    for t in o.texts:
        t0 = time.time()
        try:
            picture(t, os.path.join(o.out, name_of(t)), o.width, o.samples)
        except ValueError as e:                                                        # the truck refuses it: the others go on
            bad += 1
            print(f"  refused: {t}: {e}", flush=True)
        print(f"  {time.time() - t0:.0f} s", flush=True)
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main())
