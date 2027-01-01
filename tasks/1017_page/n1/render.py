"""Run with the project's bpy Python. Optional arguments are sheet names."""
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"c1"))
from pictures import material, cab_sheet, _new_mesh
from fresing_render.core.vehicles import cab_room as R, kit, looks, modular, truck_frame as F

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BLUE = (31, 56, 70)


def photo(ps, target=None, direction=(-1, .45, .36), eye=None, lens=None, size=(480, 350), grey=False, lights=None):
    ps = [q for q in ps if q.mat not in looks.GLASS]
    if not material.cache_info().currsize:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    else:
        bpy.data.batch_remove(list(bpy.data.objects))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 2 if lens else 3
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.31, .35, .40, 1)
    starts = np.cumsum([0]+[len(q.V) for q in ps])
    V = np.concatenate([q.V for q in ps])
    mesh = _new_mesh("Fittings", V, np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q, k in zip(ps, starts)]))
    mesh.materials.clear()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    tags = ["grey clay" if grey else q.mat for q in ps]
    keys = list(dict.fromkeys(tags))
    for k in keys:
        mesh.materials.append(material(k, "comfort", False))
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(k) for k in tags], [len(q.T) for q in ps]).astype("i4"))
    scene.collection.objects.link(bpy.data.objects.new("Fittings", mesh))
    data = bpy.data.cameras.new("Lens")
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    if target is None:
        target = (V.min(0)+V.max(0))/2
    if eye is None:
        eye = Vector(target)+Vector(direction).normalized()*.50
    cab_sheet.aim(cam, eye, target, lens or 30)
    data.clip_start = .008
    if not lens and np.ptp(V, axis=0).max() > .51:
        # Parallel projection for pieces wider than the working distance.
        data.type = "ORTHO"
        xyz = (V-eye) @ np.asarray(cam.matrix_world)[:3, :3]
        data.ortho_scale = 2.15*np.max(abs(xyz[:, :2])*[1, size[0]/size[1]])
        data.clip_start = -2
    elif not lens:
        xyz = (V-eye) @ np.asarray(cam.matrix_world)[:3, :3]
        p = xyz[:, :2]/np.maximum(.03, -xyz[:, 2:])
        data.lens = 15.6/np.max(abs(p)*[1, size[0]/size[1]])
    for offset, power in lights or (((-.58, -.6, .85), 45), ((.4, .48, .8), 68), ((-.48, .26, .25), 15)):
        light = bpy.data.lights.new("Softbox", "AREA")
        light.energy, light.size = power, .68
        obj = bpy.data.objects.new("Light", light)
        scene.collection.objects.link(obj)
        obj.location = Vector(target)+Vector(offset)
        obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()
    with tempfile.TemporaryDirectory() as tmp:
        scene.render.filepath = tmp+"/photo.png"
        bpy.ops.render.render(write_still=True)
        return Image.open(scene.render.filepath).convert("RGB")


def sheet(key, title, photos, cols=2):
    if sys.argv[1:] and key not in sys.argv[1:]:
        return
    shots = list(photos)
    w, h = shots[0][1].size
    out = Image.new("RGB", (cols*(w+12)+12, 72+((len(shots)+cols-1)//cols)*(h+53)), "#f3f5f6")
    draw = ImageDraw.Draw(out)
    draw.rectangle((0, 0, out.width, 60), fill=BLUE)
    draw.text((16, 12), title, fill="white", font=ImageFont.truetype(FONT, 26))
    for i, (name, photo) in enumerate(shots):
        x, y = 12+(w+12)*(i%cols), 72+(h+53)*(i//cols)
        out.paste(photo, (x, y))
        draw.text((x+4, y+h+7), name, fill=BLUE, font=ImageFont.truetype(FONT, 20))
    for quality in range(91, 45, -4):
        path = HERE/(key+".jpg")
        out.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 299000:
            break
    print("SHEET", key, flush=True)


def get(slot, key, *, cab=("long_round", "high"), **own):
    r = R.room(*cab)
    want = {"in_"+slot:key}
    if slot in ("tunnel", "passenger_seat") or own.get("arm") == "pod":
        want["in_levers"]="stalk_shift"
    stands, no = R.filled(r, want, lambda i, m: own if i == "in_"+slot else {})
    assert not no, (key, no)
    return next(s for s in stands if s.place.slot == "in_"+slot)


def detail(slot, key, *, direction=(-1, .38, .32), **kw):
    if key == "wrap_dash":
        kw["cab"]=("electric", "day")
    st = get(slot, key, **kw)
    ps = st.part.make(st.v.at("full", True)).parts
    if slot == "wheel":
        ps = [p for p in ps if p.node != "body"]
    if slot == "linings":
        from fresing_render.core.vehicles.cab_inside._door_card import trim
        ps = trim(st)
    if slot == "dashboard":
        ps = [p for p in ps if not p.name.startswith(("DASH FOOT", "DASH SUPPORT"))]
        want = {"in_dashboard":key}
        if key == "split_dash":
            want["in_instruments"] = "glass_gauges"
        stands, no = R.filled(R.room(*kw.get("cab", ("long_round", "high"))), want)
        assert not no
        for other in stands:
            if other.place.slot in ("in_screen", "in_instruments"):
                shift = np.subtract(other.place.at, st.place.at)
                ps.extend(p.moved(t=shift) for p in other.part.make(other.v.at("full", True)).parts)
    label = "Four-place crew bench" if slot == "rear_seats" else st.part.label
    return label, photo(ps, direction=direction)


def choices(slot, suffix, keys, **kw):
    for k in keys.split():
        yield detail(slot, k+"_"+suffix, **kw)


def columns():
    for key, label in (("tube", "Exposed tube"), ("boot", "Square boot"), ("lift", "Telescoping shroud")):
        st = get("wheel", "thin_wheel", column=key)
        yield label, photo([p for p in st.part.make(st.v).parts if p.node == "body"], direction=(-.7, 1, .12))


def chairs():
    for k in ("low", "high", "head", "sport"):
        yield detail("driver_seat", k+"_seat", material="cab_grained", sewing="diamonds", direction=(1, .34, .16))
    yield detail("passenger_seat", "double_seat", direction=(1, .22, .12))
    yield detail("rear_seats", "comfort_seat", cab=("town", "crew"), direction=(1, .10, .10))


def seat_parts(arms):
    for k in (("short", "long", "pod") if arms else ("open", "air", "swivel", "box")):
        st = get("driver_seat", "head_seat", arm=k if arms else "none", base="air" if arms else k)
        ps = st.part.make(st.v).parts
        if arms:
            ps = [q for q in ps if q.name.startswith("ARM")]
        else:
            ps = [q for q in ps if q.V[:, 2].max() <= .241]
        yield k.capitalize(), photo(ps, direction=(1, -1, .42))


def consoles():
    for k in ("cups", "tray", "bin", "stack", "table"):
        st = get("levers", "stalk_shift", cab=("electric", "day"), console=k, trim="cab_ash")
        model = st.part.make(st.v)
        ps = model.parts[6:]
        yield k.capitalize(), photo(ps, direction=(-.93, .7, .76))


def decks():
    for k in ("level", "crown", "spine", "hump", "doghouse", "entry"):
        cab = ("old_bonnet", "day") if k in ("hump", "doghouse") else ("long_round", "high")
        if k == "hump":
            cab = ("site", "day")
        st = get("tunnel", k+"_deck", cab=cab)
        ps = st.part.make(st.v).parts
        if k == "entry":
            # Keep the outer pan in this view to show the tread mounting.
            pan = next(s for s in R.filled(R.room(*cab))[0] if s.place.slot == "in_floor")
            ps.extend(pan.part.make(pan.v).parts)
        yield st.part.label, photo(ps, direction=(0, 1, 3.8 if k == "entry" else 1.8))


def gears():
    for k in ("stick", "short", "seat", "stalk", "rotary"):
        st = get("levers", k+"_shift")
        ps = st.part.make(st.v).parts
        if k == "seat":
            from fresing_render.core.vehicles.cab_inside.seat_shift import pod
            pod(ps, {}, st.v.material, st.v.hand, (0, 0, 0))
            ps = ps[3:]
        else:
            ps = ps[:-3]
        yield st.part.label, photo(ps, direction=(-1, .44, .49))


def details():
    sheet("wheels", "Steering wheels   /   50 cm", choices("wheel", "wheel", "thin dish padded wing flat slotted", direction=(-.63, .18, .79)))
    sheet("columns", "Steering columns   /   50 cm", columns(), 3)
    sheet("dashes", "Dashboards   /   50 cm", choices("dashboard", "dash", "straight modular radio wrap split bridge", direction=(-1, .34, .55)))
    sheet("gauges", "Instruments   /   50 cm", choices("instruments", "gauges", "rings pods hybrid glass", direction=(-1, .15, .45)))
    sheet("seats", "Seats   /   50 cm", chairs())
    sheet("bases", "Seat bases   /   50 cm", seat_parts(False))
    sheet("arms", "Armrests   /   50 cm", seat_parts(True), 3)
    sheet("controls", "Gear controls   /   50 cm", gears(), 3)
    sheet("consoles", "Centre consoles   /   50 cm", consoles(), 3)
    sheet("floors", "Centre decks   /   50 cm", decks())
    sheet("doors", "Door trim   /   50 cm", choices("linings", "card", "pressed pull shelf padded", direction=(-.26, -1, .36)))


if __name__ == "__main__":
    details()


def examples():
    from examples import truck, EXAMPLES
    for i, row in enumerate(EXAMPLES):
        name = f"mix{i+1}"
        if sys.argv[1:] and "mix" not in sys.argv and name not in sys.argv[1:]:
            continue
        lay = F.FRAME.layout(truck(i))
        r = lay.room
        pieces = modular.pieces_at(lay, "full")
        base = next(p for p in pieces if p.kind == "cab")
        scene = []
        for kind in ("cab", "inside", "behind"):
            model = modular.joined([p for p in pieces if p.kind == kind], [], "full", True, F.BUDGET)
            print(i, kind, kit.triangles(model.parts), sum(q.name == "DOOR CARD" for q in model.parts), flush=True)
            scene.extend(q.moved(t=-np.array(base.at)) for q in model.parts)
        # From above the gap between the seats, looking forward to the driver.
        # A low divider rail cuts across the view from the bunk.
        forward = r.bunk and r.dash_top-r.floor < .50
        eye = (r.hip[0]-(.08 if forward else .28), -.16*r.hand, r.floor+1.25)
        target = (r.hip[0]+.39, .31*r.hand, r.floor+.52)
        photo(scene, target, eye=eye, lens=13, size=(880, 570)).save(HERE/(name+".jpg"), quality=89)
        if i in (0, 1, 4) and "overview" not in sys.argv:
            photo(scene, (r.dash, r.hand*.41, r.dash_top+.12), eye=r.eye, lens=14,
                  size=(1080, 675)).save(HERE/f"eye{i+1}.jpg", quality=90)
        if i == 0:
            photo(scene, target, eye=eye, lens=13, size=(880, 570), grey=True).save(HERE/"grey.jpg", quality=88)


if __name__ == "__main__":
    examples()
