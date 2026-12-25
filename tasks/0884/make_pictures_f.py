"""Pictures of trailers for the owner's OK (task 0884f), one process, one light: see ``SHOTS`` at the end, or name some:

    ~/venv/bin/python tasks/0884/make_pictures_f.py <folder> [--width 960] [--samples 16] [--only sheet,sheet] [--shot "design:field=choice+field=choice@view"] …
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


_ROAD = {"truck_long_round": "semi_flat_boards semi_container_side semi_tank_food semi_timber_short semi_walls", "truck_long_square": "semi_flat_coil semi_container_pull semi_tank_chemical semi_tipper_silo semi_glass",
         "truck_electric": "semi_container_tank semi_tank_gas semi_timber_pull semi_tipper_105", "truck_site": "semi_tipper_72 semi_tipper_82 semi_tipper_96", "truck_site:rear=lamps,underrun,drawbar": "trailer_tipper_three",
         "truck_site:body=flat+rear=lamps,underrun,drawbar": "trailer_timber", "truck_town:rear=lamps,underrun,drawbar": "trailer_swap"}
_ALL = [i for v in _ROAD.values() for i in v.split()]
SHEETS = {                                                         # sheet: (columns, {name under the picture: shot})
    "on-a-truck": (4, {i: f"{i}@front&{t}" for t, v in _ROAD.items() for i in v.split()}),
    "alone": (4, {i: f"{i}@front" for i in _ALL}),
    "open": (4, {
        "drop boards down": "semi_flat_boards:boards=all@rear", "side loader at work": "semi_container_side:cranes=out@left", "container open, cartons": "semi_container_pull:load=c40+doors=open+load_inside=cartons@rear",
        "swap body on its legs, open": "trailer_swap:swap_legs=down+doors=open+load_inside=pallets@rear", "tipping silo up": "semi_tipper_silo:tip=up@rear", "three-way: to the left": "trailer_tipper_three:tip3=left+body_filled=sand@front",
        "three-way: to the rear": "trailer_tipper_three:tip3=rear@rear", "three-way: boards down, sand": "trailer_tipper_three:tip3=boards+body_filled=sand@front", "chemicals: cabinet open": "semi_tank_chemical:cabinet=open@rear",
        "glass: hood back, gate open": "semi_glass:hood=back+well_gate=open@rear", "walls: arms away, gate open": "semi_walls:presses=back+well_gate=open@rear", "box tipper up, sand": "semi_tipper_105:tip=up+body_filled=sand+body_cover=off@rear"}),
    "options": (4, {
        "boards of pressed steel": "semi_flat_boards:body_look=steel@front", "boards of wood, older": "semi_flat_boards:body_look=wood@front", "coil well covered": "semi_flat_coil:load=none+frame_covers=on@top", "three small coils": "semi_flat_coil:load_number=3+load_across=small@top",
        "cooled container": "semi_container_pull:load=c40+load_kind=cooled@front", "open top container": "semi_container_pull:load=c40+load_kind=open@front", "two swap looks: curtain": "trailer_swap:load_kind=curtain@front", "tank container, bare": "semi_container_tank:load_look=bare@rear",
        "tipper with gravel, cover rolled": "semi_tipper_82:body_filled=gravel+body_cover=off@top", "tipper for hot asphalt": "semi_tipper_82:body_skin=warm+body_filled=asphalt+body_cover=off@top", "three-way, aluminium": "trailer_tipper_three:body_look=alu@front", "silo tipper, painted": "semi_tipper_silo:body_skin=painted@front",
        "food tank, painted": "semi_tank_food:body_skin=painted@front", "chemicals, rings outside": "semi_tank_chemical:body_ribs=outside@front", "gas, no shade": "semi_tank_gas:body_shade=off@front", "fuel tank, oval, older": "semi_tank_fuel:body_section=oval@front",
        "lying silo, bare, 4 funnels": "semi_tank_silo:body_skin=bare+body_funnels=4+length=11@front", "thin logs, aluminium stakes": "semi_timber_short:load_thick=thin+body_look=alu@front", "long stems on turning bunks": "semi_long_pole:load=stems@front", "one thick wall": "semi_walls:load_number=1@front"}),
    "grey": (4, {i + " ": f"#{i}@front" for i in _ALL}),
    "lengths-and-under": (3, {
        "flat with boards, 10 m": "semi_flat_boards:length=10@side", "12 m": "semi_flat_boards:length=12@side", "13.6 m": "semi_flat_boards:length=13.6@side",
        "timber, 8 m": "semi_timber_short:length=8@side", "11 m": "semi_timber_short:length=11@side", "11.5 m, pulled out 2.5 m": "semi_timber_short:length=11.5+pull=2.5+permit=yes@side",
        "under the container frame": "semi_container_pull@near:5,.9,4,-1,.6", "under the coil bed": "semi_flat_coil@near:6,.8,4,-1,.45", "under the three-way tipper": "trailer_tipper_three:tip3=left@near:4,1.2,5,-1,1",
        "the wheels without an axle": "semi_glass@near:9,.6,4.2,-1,.6", "the side loader's crane": "semi_container_side:cranes=out@near:.6,1.8,5.5,1,2.4", "the open well": "semi_walls:load=none+well_gate=open@near:13.4,.9,4.5,-1,2.9"}),
}
SHOTS = {f"{sheet}--{k}--{name}": shot for sheet, (_c, row) in SHEETS.items() for k, (name, shot) in enumerate(row.items())}
if __name__ == "__main__":
    main()
