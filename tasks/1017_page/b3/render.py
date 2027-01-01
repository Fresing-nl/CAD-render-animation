"""Reproduce the 1017b3 stills with the project's bpy interpreter, from the repository root."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[2] / "tools")]
import cab_sheet as sheet
from fresing_render.core.vehicles import bake, cab_kit, cab_room, kit, parts, spec

# The cameras are measured from the floor at the rear wall, except for the driver's eye.
VIEWS = {
    "door": ((1.38, 1.31, 1.18), (.32, -.38, .82), 18),
    "eye": (None, (1.59, -.035, 1.45), 15),
    "bed": ((.29, .20, .79), (1.42, -.24, 1.22), 14),
    "close": ((.54, .58, .92), (.043, .67, .84), 27),
    "night": ((.96, -.055, 1.09), (.08, .20, .84), 14),
    "grey": ((1.28, .04, 1.01), (.24, 0, .94), 11),
    "storage": ((.91, -.16, .89), (.41, -.32, .24), 17),
}


def put(scene, ps, lamps=()):
    from fresing_render.blender import vehicles as adapter
    arrays, names = bake._arrays(ps, kit.Model(ps), {})
    ob = bpy.data.objects.new("Full cab", adapter._mesh("Full cab", arrays, names, lamps))
    scene.collection.objects.link(ob)
    for k, v in adapter.numbers(spec.new("truck", design="truck_long_round", seed=3, dirt=.04)).items():
        ob[k] = v
    ob["fr_far"] = 0
    return ob


def shoot(args, trim, size):
    scene = sheet.ready(args.samples)
    cam, sun = sheet.stage(scene)
    cam.data.clip_start = .016
    sun.data.energy = 0
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.width*5//8
    scene.render.image_settings.quality = 94
    r = cab_room.room("long_round", size)
    origin = Vector((r.back, 0, r.floor))
    lights = []
    for pos, target, span, colour in (
            ((1.22, .45, 1.26), (.22, -.2, .75), .84, (1., .90, .77)),
            ((.65, -.81, 1.15), (.48, .6, .86), .61, (.64, .79, 1.)),
            ((.14, .61, .97), (.34, .57, .41), .15, (1., .53, .21)),
            ((.95, 0, 1.35), (1.6, 0, 1.42), .66, (1., .89, .78))):
        light = bpy.data.objects.new("Fill", bpy.data.lights.new("Softbox", "AREA"))
        scene.collection.objects.link(light)
        light.location = origin + Vector(pos)
        light.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        light.data.size, light.data.color = span, colour
        lights.append(light)
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    raw = cab_kit.cab("long_round", size, "full", split=True)
    want = {m.slot: m.choice for m in cab_room.SHELF.list("inner")
            if m.slot in cab_room.places(r) and (m.id == "plain_bunk" and trim == "work" or m.id.endswith("_"+trim))}
    stands, refused = cab_room.filled(r, want)
    assert not refused
    shell = [p for p in raw.parts if cab_room.owner(r, p) not in {st.place.slot for st in stands}]
    shell = parts.opened(shell, raw.doors, {"door_fl": 1})
    # Only the fittings inside the cab need their named lights in these views.
    put(scene, [replace(p, lamp="") if p.lamp else p for p in shell])
    for view in args.views:
        if view == "storage" and trim != "comfort":
            continue
        at, to, lens = VIEWS[view]
        ps, lamps = [], []
        for st in stands:
            if view in ("grey", "storage") and st.place.slot.endswith("_seat"):
                continue  # inspection views, front seats taken out
            model = st.part.make(st.v.at("full", True))
            lamps.extend(replace(lamp, at=tuple(Vector(lamp.at)+Vector(st.place.at))) for lamp in model.lamps)
            opened = {}
            if view == "storage":
                opened = {"lift": 1, "cooler": .82, "drawer": .55}
            if view == "eye":
                opened = {"lid_2": .78}
            ps.extend(p.moved(t=st.place.at) for p in parts.opened(model.parts, model.doors, opened))
        ob = put(scene, ps, lamps)
        night = view == "night"
        bg.inputs[1].default_value = .018 if night else .85
        for light, energy in zip(lights, (1.4, 2.4, 3.8, .2) if night else (26, 13, 0, 16)):
            light.data.energy = energy
        sheet.grey(scene, view == "grey")
        sheet.aim(cam, origin+Vector(at) if at else r.eye, origin+Vector(to), lens)
        print(trim, view, flush=True)
        scene.render.filepath = str(args.out / f"{trim}-{view}.jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(ob, do_unlink=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--samples", type=int, default=2)
    parser.add_argument("--views", nargs="+", default=list(VIEWS), choices=list(VIEWS))
    parser.add_argument("--sets", nargs="+", default=["work", "comfort", "show"])
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=True)
    for name in options.sets:
        shoot(options, name, {"work": "sleeper", "comfort": "high", "show": "extra_high"}[name])
        import fresing_render
        fresing_render.unregister()
