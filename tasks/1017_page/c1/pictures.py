"""1017c1 inspection plates. Run with the project's bpy Python, optionally naming views."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import cab_sheet
from fresing_render.blender.build import _new_mesh
from fresing_render.core.vehicles import cab_kit, cab_room, looks, parts, modular, spec, truck_frame

FRONT = ("behind_engine_wall", "behind_hatch", "behind_grille", "behind_lamps", "behind_bumper")


@lru_cache(None)
def original(kind, size):
    return cab_kit.cab(kind, size, "full", split=True)


@lru_cache(None)
def chassis():
    """The standard tractor without the cab, in the coordinates of the cab."""
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    layout = truck_frame.FRAME.layout(sp)
    pieces = [p for p in layout.pieces() if p.kind != "cab"]
    frame = modular.joined(pieces, layout.axle_list(), "full", True, truck_frame.BUDGET)
    return [p.moved(t=(0, 0, -layout.drop)) for p in frame.parts]


def fitted(kind, size, grade, hatch=1., tilt=0., door=0., fuses=0., remove=(), only=()):
    r = cab_room.room(kind, size)
    c = original(kind, size)
    stands, refused = cab_room.filled(r, {s: s+"_"+grade for s in FRONT})
    assert not refused, refused
    gone = {st.place.slot for st in stands}
    def keep(p):
        return cab_room.owner(r, p) not in gone and not p.name.startswith(remove)
    cab = parts.opened([p for p in c.cab if keep(p)], c.doors, {"door_fl": door, "door_fr": door})
    from fresing_render.core.vehicles.cab_behind.bulkhead import recessed
    wall = cab_room.places(r)["behind_engine_wall"]
    cab = recessed(cab, wall)
    fixed = recessed([p for p in c.fixed if keep(p)], wall)
    added = {}
    isolated = []
    for st in stands:
        p = st.place
        if only and p.slot not in only:
            continue
        if p.on not in ("cab", "frame"):
            continue
        model = st.part.make(st.v.at("full", True))
        ps = parts.opened(model.parts, model.doors, {"flap": hatch, "fuses": fuses})
        for side in (1, -1) if p.pair else (1,):
            for q in ps:
                placed = (q if side == 1 else q.mirrored()).moved(t=np.multiply(p.at, (1, side, 1)))
                isolated.append(placed)
                added[placed.name] = p.slot
                (cab if p.on == "cab" else fixed).append(placed)
    if only:
        return isolated, added
    return replace(c, cab=cab, fixed=fixed).posed(hatch=hatch, tilt=tilt), added


@lru_cache(None)
def material(key, grade, night):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour = {"work": (.53,.59,.63), "comfort": (.022,.17,.22), "show": (.47,.035,.01)}[grade]
    col, rough, metal, coat, _ = looks.PLAIN.get(key, ((.025,.032,.04),.45,.1,0,0))
    if key == "body":
        col, metal, rough, coat = colour, .38, .26, .5
    if key == "grey clay":
        col, metal, rough = (.32,.32,.32), 0, .56
    if key in looks.GLASS:
        col, rough = looks.GLASS[key], .12
        b.inputs["Transmission Weight"].default_value = .85
    if key == "mirror":
        metal, rough, col = 1, .08, (.68,.70,.73)
    if night and key in ("led", "white_lamp", "lens_white"):
        b.inputs["Emission Color"].default_value = (.78,.89,1.,1.)
        b.inputs["Emission Strength"].default_value = 5
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    return m


def shoot(scene, name, size="high", grade="comfort", at=(4.65,.65,1.36), target=(1.44,0,1.51),
          lens=45, only=(), grey=False, night=False, **pose):
    if name == "close":
        ps = cab_kit.cab("long_round", size, "close", split=True).posed(hatch=1.)
    else:
        ps, _ = fitted("long_round", size, grade, only=only, **pose)
    if name in ("open", "close", "work", "show", "half", "tilt", "night"):
        ps += chassis()
    n = np.cumsum([0]+[len(q.V) for q in ps])
    mesh = _new_mesh(name, np.concatenate([q.V for q in ps]), np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q,k in zip(ps,n)]))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.materials.clear()
    keys = list(dict.fromkeys(q.mat for q in ps))
    for k in keys:
        mesh.materials.append(material("grey clay" if grey else k, grade, night))
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(q.mat) for q in ps], [len(q.T) for q in ps]).astype("i4"))
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    cam, sun = cab_sheet.stage(scene, dusk=night)
    sun.rotation_euler = (0.25, 1.07, .45)
    cab_sheet.aim(cam, at, target, lens)
    cam.data.clip_start = .016
    for pos, power, colour in [((3.5,-1.7,2.4), 370, (1.,.90,.78)), ((2.,2.,3.), 200, (.67,.83,1.)),
                                ((.3,.3,2.8), 105, (.74,.85,1.))]:
        if grey and pos[0] < 1:
            pos, power = (.84, -1.65, 2.45), 230
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy, lamp.color, lamp.size = power*(.38 if night else 1), colour, 1.4
        light = bpy.data.objects.new("Light", lamp)
        scene.collection.objects.link(light)
        light.location = pos
        light.rotation_euler = (light.location - Vector(target)).to_track_quat("Z", "Y").to_euler()
    scene.render.filepath = str(HERE / (name+".jpg"))
    bpy.ops.render.render(write_still=True)
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


VIEWS = {
    "open": dict(),
    "close": dict(),
    "work": dict(size="sleeper", grade="work", at=(4.5,-.35,1.27)),
    "show": dict(size="extra_high", grade="show", at=(4.55,.47,1.3)),
    "service": dict(at=(1.87,.55,1.375), target=(1.39,.605,1.365), lens=31, fuses=1.),
    "filter": dict(at=(1.92,-.52,1.5), target=(1.44,-.61,1.446), lens=41),
    "wall": dict(only=FRONT[:1], at=(-1.5,.57,1.2), target=(1.4,0,1.6), grey=True),
    "hatch": dict(hatch=0, remove=("HATCH","CORNER VANE","VANE STAY"), at=(4.45,0,1.66)),
    "grille": dict(hatch=0, remove=("GRILLE",), at=(3.,-.18,1.45), target=(1.43,0,1.44)),
    "lamp": dict(only=("behind_lamps",), at=(.80,.72,.95), target=(1.3,.89,.87), lens=45),
    "bumper": dict(remove=("BUMPER","JOINT BACK","LOWER LIP","PLATE","NUMBER PLATE","FOG LAMP"),
                   at=(4.3,-.48,.61), target=(1.47,0,.68), hatch=0),
    "lamps": dict(remove=("HEAD LAMP", "DAY LIGHT", "INDICATOR", "JOINT BACK"), at=(2.65,1.28,.92), target=(1.34,.99,.86), hatch=0),
    "tilt": dict(tilt=1., at=(5.1,5.6,2.), target=(1.7,0,1.72), lens=47),
    "night": dict(night=True, at=(4.5,-1.15,1.14), target=(1.44,0,1.3), grade="show"),
    "half": dict(hatch=.5, door=.5, at=(4.9,3.8,1.01), target=(1.41,0,1.7), lens=43),
    "cassette": dict(only=("behind_grille",), at=(2.58,.37,1.61), target=(1.4,0,1.44), grade="show"),
    "bay": dict(only=FRONT[:3], at=(4.,-.32,1.74), target=(1.4,0,1.63), lens=40),
}


def main(names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 2
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.cycles.max_bounces = 2
    for name in names or VIEWS:
        shoot(scene, name, **VIEWS[name])


if __name__ == "__main__":
    main(sys.argv[1:])
