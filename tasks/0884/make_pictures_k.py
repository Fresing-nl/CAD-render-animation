"""Pictures of loads and lashing for the owner's OK (task 0884k), one process, one light: see ``SHOTS`` at the end, or name some:

    ~/venv/bin/python tasks/0884/make_pictures_k.py <folder> [--width 960] [--samples 16] [--only sheet,sheet] [--shot "design:field=choice+field=choice@view"] …
A view: front | side | rear | left | below | top | near:<metres behind the front>,<height>,<away>[,<side -1 | 1>[,<camera's height>]]; a "#" before the design = grey; "&truck" pulls it."""
import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--shape", type=float, default=.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--only", default="")
    p.add_argument("--shot", nargs="*", default=[])
    p.add_argument("--level", default="NEAR")
    p.add_argument("--close", action="store_true")
    a = p.parse_args()
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    import vehicle_sheet as S
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    fresing_render.register()
    B.FOLDER[0] = ""
    if a.close:                                                       # (nothing in the scene shows the closest shape yet: 0885a)
        from fresing_render.core.vehicles import modular
        plain = modular.model_of
        modular.model_of = lambda p, level, *q: plain(p, "close" if level == "near" else level, *q)
    scene = bpy.context.scene
    os.makedirs(a.out, exist_ok=True)
    cam, sun = S._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.resolution_x, r.resolution_y = a.width, round(a.width * a.shape)
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    shots = {str(k): t for k, t in enumerate(a.shot)} if a.shot else {k: v for k, v in SHOTS.items() if not a.only or k.split("--")[0] in a.only.split(",")}
    for name, text in shots.items():
        text, _, truck = text.partition("&")
        grey, text = text.startswith("#"), text.lstrip("#")
        text, _, view = text.partition("@")
        d, _, rest = text.partition(":")
        wish = {}
        for w in filter(None, rest.split("+")):
            k, v = w.split("=")
            wish[k] = v if not v.replace(".", "").isdigit() or V.field_of(V.new(V.design(d).kind, design=d), k).sort == "one" else float(v)
        try:
            sp, said = V.spec.change_said(V.new(V.design(d).kind, design=d, seed=3), **wish)
        except ValueError as e:
            print(name, d, wish, "REFUSED", e)
            continue
        if said:
            print(name, "gave way:", said)
        sp = V.change(sp, paint={"scheme": "one", "c1": S.GREY if grey else V.design_of(sp).colour})
        if truck:
            k, _, more = truck.partition(":")
            t = V.new(V.design(k).kind, design=k, **{q: z.split(",") if "," in z else z for q, z in (w.split("=") for w in filter(None, more.split("+")))})
            sp = V.change(t, trailer=V.change(sp, legs="up") if "legs" in sp else sp, paint={"scheme": "one", "c1": S.GREY if grey else V.design_of(sp).colour})
        size = V.design_of(sp).size(sp)
        long, x = size.front - size.rear, (size.front + size.rear) / 2
        if truck:
            row = V.spec.train(sp)
            rear = min(q + V.design_of(z).size(z).rear for z, q in row)
            long, x = size.front - rear, (size.front + rear) / 2
        all_ = [B.add(scene, {k: v for k, v in z.items() if k != "trailer"}, (q - x, 0, 0), lights=False) for z, q in V.spec.train(sp)]
        for o in all_:
            B.set_level(o, a.level)
        mid, h = Vector((0, 0, size.height * .47)), size.height
        half = S.SENSOR / S.LENS / 2
        if view.startswith("near:"):
            q = [float(z) for z in view[5:].split(",")]
            back, z, away = q[:3]
            side = q[3] if len(q) > 3 else -1
            aim = Vector((size.front - x - back, .6 * side, z))
            at = aim + Vector((away * .35, side * away, 0))
            at.z = q[4] if len(q) > 4 else z + away * .25
        else:
            turn, up = {"front": (-36, 1.65), "side": (-90, 1.65), "rear": (-146, 1.65), "left": (36, 1.65), "leftrear": (146, 1.65), "below": (-50, .28), "top": (-128, h + .55 * long)}[view or "front"]
            t = math.radians(turn)
            across = long * abs(math.sin(t)) + size.width * abs(math.cos(t))
            deep = (long * abs(math.cos(t)) + size.width * abs(math.sin(t))) / 2
            away = max(across / 2, h / 2 / a.shape * 1.1) * 1.06 / half + deep * .72
            at, aim = Vector((away * math.cos(t), away * math.sin(t), up)), mid
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        flat = Vector((at.x, at.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ flat + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(a.out, f"{name}.jpg")
        bpy.ops.render.render(write_still=True)
        for o in all_:
            B.remove(scene, o)
        print(name, d, round(long, 2), size.width, round(size.height, 2), flush=True)


_FLAT, _LOW, _CAR = "semi_flat_long:", "semi_low_ramps:", "trailer_car_flat:"
_WHAT = {"pallets with cartons": "load=pallets", "pallets with sacks": "load=pallets+load_goods=sacks", "paving blocks": "load=pallets+load_goods=paving", "drums": "load=pallets+load_goods=drums", "tanks of 1000 l": "load=pallets+load_goods=tanks",
         "big bags": "load=big_bags", "crates": "load=crates", "pipes": "load=pipes", "steel beams": "load=beams", "timber in packs": "load=lumber", "steel plates": "load=plates", "bars for concrete": "load=rebar",
         "steel coils": "load=steel_coils", "cable drums": "load=cable_drums", "vessel on saddles": "load=vessel", "pump set": "load=pump_set"}
SHEETS = {                                                         # sheet: (columns, {name under the picture: shot})
    "loads": (4, {k: f"{_FLAT}{v}@front" for k, v in _WHAT.items()}),
    "close": (3, {"straps, ratchets, corner guards": f"{_FLAT}load=crates@near:3.2,2.0,3.6", "over pallets": f"{_FLAT}load=pallets+load_goods=drums@near:4,1.9,4", "chains to the rings": f"{_LOW}load=pump_set@near:5,1.7,4.2",
                  "a net": f"{_FLAT}load=big_bags+lashing=net@near:4,2,4.5", "a cover": f"{_FLAT}load=crates+lashing=cover@near:4,2.2,5.5", "round the coil": f"{_FLAT}load=steel_coils@near:7,2.1,4"}),
    "more": (3, {"full": f"{_FLAT}load=drum_pallets@front".replace("load=drum_pallets", "load=pallets+load_goods=drums"), "half full": f"{_FLAT}load=pallets+load_goods=drums+load_fill=half@front", "a few": f"{_FLAT}load=pallets+load_goods=drums+load_fill=few@front",
                 "on a low bed with ramps": f"{_LOW}load=crates+lashing=net@front", "on a deep bed": "semi_low_deep:load=pump_set@front", "on a small trailer": f"{_CAR}load=crates@front",
                 "grey": f"#{_FLAT}load=crates@front", "grey, a cover": f"#{_FLAT}load=crates+lashing=cover@front", "grey, chains": f"#{_LOW}load=pump_set@front"}),
}
SHOTS = {f"{sheet}--{k}--{name}": shot for sheet, (_c, row) in SHEETS.items() for k, (name, shot) in enumerate(row.items())}
if __name__ == "__main__":
    main()
