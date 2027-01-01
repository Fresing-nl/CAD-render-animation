"""1017j owner views. Run with the project's bpy Python. Optional arguments are view names."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "c1"))
from pictures import material, original, cab_sheet, _new_mesh
from fresing_render.core.vehicles import cab_room as R, kit, modular, spec, truck_frame as F, parts, looks


@lru_cache(None)
def layout(style):
    sp = spec.change(spec.new("truck", design="truck_long_round", seed=3, quality="full"),
                     cab="high", cab_set=style, cab_load="few")
    return F.FRAME.layout(sp)


@lru_cache(None)
def fitted(style, instruments=False):
    lay = layout(style)
    r = lay.room
    c = original(r.kind, r.size)
    pieces = modular.pieces_at(lay, "full")
    base = next(p for p in pieces if p.kind == "cab")
    if instruments:
        # The wheel has its own detail. Take it off for the dial close-up.
        wheel = next(st.part.id for st in lay.inner[0] if st.place.slot == "in_wheel")
        pieces = [p for p in pieces if p.module.id != wheel]
    added = modular.joined([p for p in pieces if p.kind in ("inside", "behind")], [], "full", True, F.BUDGET)
    gone = {st.place.slot for st in lay.inner[0]}
    from fresing_render.core.vehicles.cab_behind import bulkhead, _mounts

    def keep(ps):
        return list(_mounts.attach(bulkhead.recessed([p for p in ps if R.owner(r, p) not in gone],
                                                     R.places(r)["behind_engine_wall"]), gone))

    body, frame = keep(c.cab), keep(c.fixed)
    for p in added.parts:
        (frame if p.name.startswith("BUMPER") else body).append(p.moved(t=-np.array(base.at)))
    doors = {**c.doors, **{k: replace(v, pivot=tuple(np.subtract(v.pivot, base.at))) for k, v in added.doors.items()}}
    print(style, r.hip, r.dash, r.wheel, r.eye, r.floor, r.tunnel_top, r.back, r.bunk_z, flush=True)
    return replace(c, cab=body, fixed=frame, doors=doors)


@lru_cache(None)
def chassis():
    lay = layout("comfort")
    pieces = [p for p in lay.full_pieces() if p.kind not in ("inside", "behind", "cab", "cab_part")]
    m = modular.joined(pieces, lay.axle_list(), "full", True, F.BUDGET)
    return [p.moved(t=(0, 0, -lay.drop)) for p in m.parts]


def shoot(name, style, eye, target, lens=22, *, doors=0., hatch=0., tilt=0., night=False, close=False):
    if sys.argv[1:] and name not in sys.argv[1:]:
        return
    c = fitted(style, name == "instruments")
    pose = dict(door_fl=doors, door_fr=doors)
    if hatch:
        pose["behind_hatch.flap"] = hatch
    body = parts.opened(c.cab, c.doors, pose)
    ps = replace(c, cab=body).posed(hatch=hatch, tilt=tilt)
    if hatch or tilt:
        ps += chassis()
    if name == "door":
        pull = next(p for p in ps if p.name == "DOOR PULL" and p.V[:, 1].mean() > 0)
        target = tuple(pull.V.mean(0) - (0., 0., .046))
    if name == "bed":
        pillow = min((p for p in ps if p.name == "BUNK PILLOW"), key=lambda p: p.V[:, 2].mean())
        target = tuple(pillow.V.mean(0) + (.065, -.135, -.014))
    if close:
        eye = Vector(target) + (Vector(eye)-Vector(target)).normalized() * .50
    print(name, tuple(eye), target, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material.cache_clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1120, 700, 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 89
    scene.render.filepath = str(HERE / (name+".jpg"))
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.008,.013,.028) if night else (.52,.61,.72)
    ps = [q for q in ps if q.mat not in looks.GLASS or hatch]
    starts = np.cumsum([0]+[len(q.V) for q in ps])
    mesh = _new_mesh(name, np.concatenate([q.V for q in ps]), np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q,k in zip(ps,starts)]))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    tags = [(q.mat, bool(night and q.lamp and any(s in q.lamp for s in ("instruments", "media")))) for q in ps]
    keys = list(dict.fromkeys(tags))
    for k, lit in keys:
        m = material(k, style, night)
        if lit:
            m = m.copy()
            node = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            node.inputs["Emission Color"].default_value = node.inputs["Base Color"].default_value
            node.inputs["Emission Strength"].default_value = 2.
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(tag) for tag in tags], [len(q.T) for q in ps]).astype("i4"))
    scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    data = bpy.data.cameras.new("Lens")
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cab_sheet.aim(cam, eye, target, 40 if name == "instruments" else lens)
    data.clip_start = .016
    r = layout(style).room
    if tilt or hatch:
        for location, power in [((3,4,5), 930), ((-1,2,3.8), 480), ((3,-4,3), 365)]:
            data = bpy.data.lights.new("Exterior", "AREA")
            data.energy, data.size = power, 3.2
            ob = bpy.data.objects.new("Exterior", data)
            scene.collection.objects.link(ob)
            ob.location = location
            ob.rotation_euler = (Vector(target)-Vector(location)).to_track_quat("-Z","Y").to_euler()
    for pos, power, colour in [((.45,.65,r.floor+1.55), 70, (1.,.88,.75)),
                               ((.55,-.58,r.floor+1.31), 46, (.72,.84,1.)),
                               ((-.52,0,r.floor+1.53), 46, (1.,.88,.76)),
                               (eye, 13 if close else 39, (.92,.94,1.))]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy = power * (.028 if night else 1.)
        lamp.size, lamp.color = .72, colour
        ob = bpy.data.objects.new("Softbox", lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    r = layout("comfort").room
    x,y,z = r.hip
    fl = r.floor
    d = r.dash
    lead = (x+.26, 2.45, fl+1.15)
    across = (x+.24, -.25, fl+.68)
    shoot("eye", "comfort", r.eye, (d+.32,.23,r.dash_top+.05), 16)
    shoot("left", "comfort", lead, across, 25, doors=1)
    shoot("right", "comfort", (x+.31,-2.36,fl+1.14), (x+.20,.13,fl+.71), 24, doors=1)
    shoot("bunk", "comfort", (r.back+.20,0,r.bunk_z+.49), (d,0,r.dash_top), 16)
    shoot("night", "comfort", r.eye, (d+.32,.23,r.dash_top+.05), 16, night=True)
    shoot("hatch", "comfort", (5.1,1.13,1.73), (1.10,0,1.61), 42, hatch=1)
    shoot("tilt", "comfort", (6.6,7.3,2.4), (1.00,0,1.92), 32, hatch=1, tilt=1)
    for style in ("comfort","work","show"):
        shoot(style, style, (x-.054,-.24,fl+1.17), (d,.20,fl+.78), 15)
    for name, pos, point in [
        ("wheel", (x-.1,.22,z+.68), r.wheel),
        ("instruments", (x+.05,y,z+.43), (d+.02,y,r.dash_top+.095)),
        ("screen", (x,0,z+.62), (d-.05,0,r.dash_top-.035)),
        ("pedals", (x+.29,y,z+.12), (r.heel[0]+.12,y,fl+.14)),
        ("levers", (x-.09,-.18,z+.46), (x+.20,R.places(r)["in_levers"].at[1],r.tunnel_top+.245)),
        ("seat", (x+.39,y+.62,z+.54), (x+.005,y,z+.17)),
        ("bed", (x-.27,-.32,z+.64), (r.back+.34,-.19,r.bunk_z+.10)),
        ("door", (x-.09,.25,z+.61), (x+.25,1.08,z+.04))]:
        shoot(name, "show", pos, point, 30, close=True)
