"""Pictures of trailers for the owner's OK (task 0884i), one process, one light: see ``SHOTS`` at the end, or name some:

    ~/venv/bin/python tasks/0884/make_pictures_i.py <folder> [--width 960] [--samples 16] [--only sheet,sheet] [--shot "design:field=choice+field=choice@view"] …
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
    p.add_argument("--match", default="", help="only the shots with this word in them")
    p.add_argument("--shot", nargs="*", default=[])
    p.add_argument("--part", default="1/1", help="2/3 = the second third of the pictures: several at once finish sooner")
    p.add_argument("--level", default="NEAR")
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
    B.FOLDER[0] = os.path.join(a.out, "shapes")                         # (a van takes 25 s to work out: once is enough; made again after a change: another folder)
    scene = bpy.context.scene
    os.makedirs(a.out, exist_ok=True)
    cam, sun = S._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.resolution_x, r.resolution_y = a.width, round(a.width * a.shape)
    if a.part != "1/1":
        r.threads_mode, r.threads = "FIXED", 2
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    shots = {str(k): t for k, t in enumerate(a.shot)} if a.shot else {k: v for k, v in SHOTS.items() if (not a.only or k.split("--")[0] in a.only.split(",")) and a.match in v and not k.startswith("from-behind") * (not a.only)}
    k, n = (int(q) for q in a.part.split("/"))
    for name, text in list(shots.items())[k - 1::n]:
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
            if V.spec.trait(sp, "hitch")[0] == "ball":               # (no car or van of the app has a ball yet: they are only put behind each other)
                pull = t
            else:
                pull = None
                sp = V.change(t, trailer=V.change(sp, legs="up") if "legs" in sp else sp, paint={"scheme": "one", "c1": S.GREY if grey else V.design_of(sp).colour})
        else:
            pull = None
        size = V.design_of(sp).size(sp)
        long, x = size.front - size.rear, (size.front + size.rear) / 2
        if truck and pull is None:
            row = V.spec.train(sp)
            rear = min(q + V.design_of(z).size(z).rear for z, q in row)
            long, x = size.front - rear, (size.front + rear) / 2
        if pull is not None:
            z = V.design_of(pull).size(pull)
            gap = z.rear - size.front + .03
            long, x = z.front - (gap + size.rear), (z.front + gap + size.rear) / 2
            all_ = [B.add(scene, pull, (-x, 0, 0), lights=False), B.add(scene, sp, (gap - x, 0, 0), lights=False)]
            size = z if z.height > size.height else size
        else:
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
            turn, up = {"front": (-36, 1.65), "side": (-90, 1.65), "beside": (-68, 1.9), "rear": (-146, 1.65), "left": (36, 1.65), "leftrear": (146, 1.65), "below": (-50, .28), "top": (-128, h + .55 * long)}[view or "front"]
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


_CARS = "car_box_small car_box_tarp car_closed car_closed_long car_flat_three car_carrier car_digger car_bikes car_horses car_boat car_boat_long caravan caravan_long caravan_old".split()
_SITE = "site_generator site_compressor site_light site_drum site_winch site_arrow site_hut site_welfare site_toilet".split()
_FARM = "farm_tipper farm_bales farm_slurry".split()
_TRUCK = {"centre_curtain": "truck_long_round:rear=lamps,underrun,drawbar", "centre_reefer": "truck_electric:rear=lamps,underrun,drawbar", "turning_curtain": "truck_town:rear=lamps,underrun,drawbar", "turning_box": "truck_long_square:rear=lamps,underrun,drawbar",
          "turning_boards": "truck_site:body=flat+rear=lamps,underrun,drawbar", "rolloff": "truck_site:rear=lamps,underrun,drawbar"}
_ALL = [*_CARS, *_SITE, *_FARM, *_TRUCK]
SHEETS = {                                                         # sheet: (columns, {name under the picture: shot})
    "behind": (4, {**{i: f"trailer_{i}@beside&van_draft" for i in (*_CARS, *_SITE)}, **{i: f"trailer_{i}@beside&{t}" for i, t in _TRUCK.items()}}),
    "alone": (4, {i: f"trailer_{i}@front" for i in _ALL}),
    "from-behind": (4, {i: f"trailer_{i}@rear" for i in _ALL}),
    "open": (4, {
        "box: front and rear boards down": "trailer_car_box_small:box_open=both@rear", "box with a lid": "trailer_car_box_small:body_top=lid+box_open=lid@rear", "closed box: both doors": "trailer_car_closed:doors=rear@rear", "closed box: ramp and side door": "trailer_car_closed_long:doors=all@rear",
        "car trailer: ramps out": "trailer_car_carrier:loading=down@rear", "excavator: ramp down": "trailer_car_digger:loading=down@rear", "motorcycles: ramp out": "trailer_car_bikes:loading=down@rear", "horses: all open": "trailer_car_horses:doors=all@rear",
        "generator: doors open": "trailer_site_generator:machine=open@rear", "compressor: hood up": "trailer_site_compressor:machine=open@front", "light tower: mast up": "trailer_site_light:mast=up+machine=open@front", "drum on the road": "trailer_site_drum:arms=down@rear",
        "winch: shields down": "trailer_site_winch:shields=down+machine=open@rear", "arrow board folded": "trailer_site_arrow:board=folded@rear", "hut in use": "trailer_site_hut:doors=all+steadies=down@front", "toilets, door open": "trailer_site_toilet:doors=door+steadies=down@front",
        "caravan in use": "trailer_caravan:doors=door+steadies=down@front", "farm tipper up": "trailer_farm_tipper:tip=up@rear", "slurry: arm out": "trailer_farm_slurry:arm=out@left", "slurry: boom out": "trailer_farm_slurry:body_spreads=boom+boom=out@rear", "container: doors open": "trailer_rolloff:doors=rear@rear"}),
    "options": (4, {
        "box, galvanised, mesh sides": "trailer_car_box_small:body_look=steel+body_top=mesh@front", "box, plywood, sand": "trailer_car_box_small:body_look=wood+body_filled=sand@top", "box, flat tarpaulin": "trailer_car_box_tarp:body_top=flat@front", "closed box, round front": "trailer_car_closed_long:body_nose=round+body_look=smooth+body_rear=two@front",
        "car trailer, closed floor": "trailer_car_carrier:body_deck=closed+body_spare=yes@front", "excavator, painted, two ramps": "trailer_car_digger:body_look=painted+body_gate=two+load=none@rear", "motorcycles, three rails, plate": "trailer_car_bikes:body_rails=3+body_deck=closed@front", "horses, plywood, second ramp": "trailer_car_horses:body_look=wood+body_front=ramp+doors=all@front",
        "compressor, square": "trailer_site_compressor:body_look=square@rear", "light tower, six lamps, 9 m": "trailer_site_light:body_heads=6+body_mast_high=9+mast=up@front", "drum 2.4 m, half used, red": "trailer_site_drum:body_across=2.4+body_full=half+body_skin=red@rear", "arrow to both sides, yellow": "trailer_site_arrow:body_points=both+body_look=yellow@rear",
        "hut of boards": "trailer_site_hut:body_look=wood+doors=shutters@front", "caravan, square, ribbed": "trailer_caravan:body_shape=square+body_look=ribbed@front", "caravan, from behind": "trailer_caravan:body_shape=slim@rear", "farm tipper, sand, cover rolled": "trailer_farm_tipper:body_filled=sand+body_cover=rolled@top",
        "round bales, wrapped": "trailer_farm_bales:load_shape=round+load_skin=wrapped@front", "slurry, painted": "trailer_farm_slurry:body_look=painted@front", "container, low, a net": "trailer_rolloff:body_height=1.0+body_cover=net@top", "boat trailer, rollers, one axle": "trailer_car_boat:frame_rest=rollers@top"}),
    "grey": (4, {i + " ": f"#trailer_{i}@front" for i in _ALL}),
    "lengths-and-under": (3, {
        "curtains, 7.3 m": "trailer_centre_curtain:length=7.3@side", "7.7 m": "trailer_centre_curtain:length=7.7@side", "8.2 m": "trailer_centre_curtain:length=8.2@side", "open box, 2.04 m": "trailer_car_box_small@side", "2.5 m": "trailer_car_box_small:length=2.5@side", "3.0 m": "trailer_car_box_small:length=3.0@side",
        "caravan, 4.2 m": "trailer_caravan:length=4.2@side", "5.2 m": "trailer_caravan@side", "6.2 m, two axles": "trailer_caravan:length=6.2+axles=2@side", "under the open box": "trailer_car_box_small@near:1.6,.35,2.2,-1,.25", "under the farm tipper": "trailer_farm_tipper@near:5,.8,4,-1,.5", "under the boat trailer": "trailer_car_boat_long@near:5,.4,3,-1,.35"}),
}
SHOTS = {f"{sheet}--{k}--{name}": shot for sheet, (_c, row) in SHEETS.items() for k, (name, shot) in enumerate(row.items())}
if __name__ == "__main__":
    main()
