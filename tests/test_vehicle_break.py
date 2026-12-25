"""Set up a vehicle (task 0847a): what an independent tester tried to break. Every test says what is RIGHT; the first part
failed when it was written, the second part held. Blender as a module (no window)."""

import json
import math
import os
import subprocess
import sys
from types import SimpleNamespace as NS

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, joints, logic, reimport, remove, states, ui,  # noqa: E402
                                    ui_vehicle_rig as pages, vehicle_rig as VR, workspaces)
from fresing_render.core import vehicle_rig as V  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CAR, TRUCK = (os.path.join(HERE, "data", f) for f in ("test_car.step", "test_truck.step"))

MAKER = r'''
import math, os, sys
sys.path.insert(0, sys.argv[1])
import make_test_vehicles as M
G, Y, out = M.G, M.Y, sys.argv[2]

def simple(name, ws, box, r=300, w=200):
    a = G.Asm(name)
    a.add(G.Part(name + " Deck", G.box(*box), (.2, .3, .6)))
    for i, (x, y) in enumerate(ws):
        c = (x, y, r)
        a.add(G.Part(f"W{i} tyre", M.tyre(c, r, .62 * r, w), M.TYRE))
        a.add(G.Part(f"W{i} disc", M.rim(c, .62 * r, w), M.SILVER))
    return a

def crane4():
    return simple("Crane", [(x, s * 900) for x in (0, -1700, -4300, -6000) for s in (1, -1)],
                  (-6500, -780, 650, 7000, 1560, 100))

def trike():
    return simple("Trike", [(0, 0), (-1500, 600), (-1500, -600)], (-1900, -450, 650, 2300, 900, 100))

def nest():
    four = [(x, s * 900) for x in (0, -3000) for s in (1, -1)]
    box = (-3600, -780, 650, 4200, 1560, 100)
    root, mid = G.Asm("Site"), G.Asm("Group")
    mid.add(simple("Van", four, box), G.T(2000, 500, 0) @ G.Rot((0, 0, 1), 90))
    root.add(mid)
    root.add(G.Part("Ground plate", G.box(-20000, -20000, -100, 40000, 40000, 100), (.6, .6, .6)))
    root.add(simple("Van two", four, box), G.T(9000, -3000, 0) @ G.Rot((0, 0, 1), 30))
    return root

def many():
    a = G.Asm("Buggy")
    a.add(G.Part("Buggy Deck", G.box(-3400, -650, 700, 4000, 1300, 100), (.2, .3, .6)))
    k = 0
    for x in (0, -2600):
        for s in (1, -1):
            k, y, r, w = k + 1, s * 900, 300, 200
            sub, c = G.Asm(f"Wheel assembly {k}"), (x, y, r)
            sub.add(G.Part(f"Tyre {k}", M.tyre(c, r, 186, w), M.TYRE))
            sub.add(G.Part(f"Rim {k}", M.rim(c, 186, w), M.SILVER))
            sub.add(G.Part(f"Brake disc {k}", G.tube(130, 60, 20, (x, y - s * 70 - 10, r), Y), M.STEEL))
            for b in range(18):
                t = 2 * math.pi * b / 18
                at = (x + 45 * math.cos(t), y + (45 if s > 0 else -75), r + 45 * math.sin(t))
                sub.add(G.Part(f"Bolt {k}", G.cyl(6, 30, at, Y), M.STEEL))
            a.add(sub)
            cal = G.cut(G.box(x + 70, y - s * 70 - 40, r + 20, 80, 80, 90), G.cyl(135, 24, (x, y - s * 70 - 12, r), Y))
            a.add(G.Part(f"Brake caliper {k}", cal, (.8, .1, .1)))
    return a

def without(make, *drop):
    C = make()
    C.asm.children = [c for c in C.asm.children if not any(d in c.node.name for d in drop)]
    return C.asm

for name, file, make in (
        ("crane4", "crane4", crane4), ("trike", "trike", trike), ("nest", "nest", nest), ("many", "many", many),
        ("car_noaxle", "test_car", lambda: without(M.build_car, "Rear R Tyre", "Rear R Rim", "Rear L Tyre", "Rear L Rim")),
        ("truck_nowheel", "test_truck", lambda: without(M.build_truck, "Front R Tyre", "Front R Rim"))):
    os.makedirs(os.path.join(out, name))
    G.write_step(make(), os.path.join(out, name, file + ".step"))
'''


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    """Invented vehicles written by a program of its own (OpenCascade beside bpy)."""
    d = tmp_path_factory.mktemp("vehicles")
    subprocess.run([sys.executable, "-c", MAKER, os.path.join(os.path.dirname(HERE), "tools"), str(d)], check=True,
                   timeout=240)
    return lambda name: str(next((d / name).glob("*.step")))


def fresh(path=CAR):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    workspaces.switch(bpy.context.scene, "All functions")
    return bpy.context.scene


def part(scene, name):
    return next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == name)


def pick(scene, name):
    return VR.pick_body(scene, [part(scene, name)])


def made(path=CAR, name=""):
    scene = fresh(path)
    rig = pick(scene, name or ("Body" if path == CAR else "Cab"))
    return scene, VR.set_up(scene, rig.top, rig=rig)


def places(rig) -> dict:
    bpy.context.view_layer.update()
    return {VR._uid(o): np.array(o.matrix_world, float) for o in VR.parts_below(rig.top)}


def off(a, b) -> float:
    assert set(a) == set(b)
    return max(np.abs(a[k] - b[k]).max() for k in a)


def val(scene, rig, key) -> float:
    return joints.get_value(VR.joint(scene, rig, key))


def slide(scene, rig, start, steer, ds=5e-4) -> dict:
    """{(axle, side): metres the tyre's lowest point moves per metre driven}, from where the parts really stand. ``start``:
    ``places`` in the CAD pose. (Rolling itself gives ds / 2r: < 0.001.)"""
    if VR.joint(scene, rig, "steer") is not None:
        joints.set_value(VR.joint(scene, rig, "steer"), steer)
    p0 = places(rig)
    body = next(VR._uid(o) for o in VR.parts_below(rig.top) if VR._uid(o) not in V.all_parts(VR.spec(rig)))
    T = start[body] @ np.linalg.inv(p0[body]) @ np.array(rig.top.matrix_world) @ np.array(VR.frame(rig))    # at the start
    low = {}
    for i, s, d in V.stations(VR.spec(rig)):
        uid = d["wheel"]["parts"][0]
        c = p0[uid] @ np.linalg.inv(start[uid]) @ T @ np.append(V.centre(d), 1.0)
        low[i, s] = uid, c - np.array([0.0, 0.0, V.radius(d), 0.0])
    VR.drive(scene, rig, ds)
    p1 = places(rig)
    return {k: float(np.linalg.norm((p1[u] @ np.linalg.inv(p0[u]) @ q - q)[:3]) / abs(ds)) for k, (u, q) in low.items()}


def own_joint(scene, rig, axle, side, names, name, sense=1):
    """A joint of the user's own that turns the named parts of a wheel."""
    d = VR.draft(rig)["axles"][axle]["sides"][side]
    T = rig.top.matrix_world @ VR.frame(rig)
    return joints.create(scene, "ROTATE", [part(scene, n) for n in names], T @ Vector(d["wheel"]["at"]),
                         T.to_3x3() @ (Vector(V.roll_axis(d)) * sense), name=name)


def cache_of(path, tmp_path):
    from fresing_render.importer import step_reader
    d = str(tmp_path / "cache")
    step_reader.read_step(path, d, "draft")
    return d


class Layout:
    """Stands in for Blender's layout: every setting and button a page names has to exist."""

    def __init__(self):
        self.__dict__["texts"] = []

    def __setattr__(self, name, value):
        self.__dict__[name] = value

    def _same(self, *_a, **_k):
        return self

    row = column = box = split = _same

    def separator(self, **_k):
        pass

    def menu(self, idname, **_k):
        assert hasattr(bpy.types, idname), idname

    def label(self, text="", **_k):
        self.texts.append(str(text))

    def prop(self, data, prop, **_k):
        if prop.startswith('["'):
            assert prop[2:-2] in data
        else:
            getattr(data, prop)

    def operator(self, idname, **_k):
        names = {p.identifier for p in getattr(bpy.ops.fresing, idname.split(".")[1]).get_rna_type().properties}

        class Settings:
            def __setattr__(self, name, value):
                assert name in names, (idname, name)
        return Settings()

    def template_list(self, _cls, _i, data, prop, *_a, **_k):
        for item in getattr(data, prop):
            pages.FRESING_UL_vehicles.draw_item(NS(), NS(scene=bpy.context.scene), self, data, item, 0, None, "", 0)


def draw_all(monkeypatch) -> list:
    """Every page of the Set-up window and the panel, with every fold open."""
    monkeypatch.setattr(ui, "fold", lambda layout, *_a, **_k: layout)
    monkeypatch.setattr(ui, "_chars_per_line", lambda *_a, **_k: 60)
    c = bpy.context
    ctx = NS(scene=c.scene, region=NS(width=400, type="UI"), preferences=c.preferences, window=None, area=None,
             view_layer=c.view_layer, window_manager=c.window_manager, selected_objects=[], active_object=None)
    layout = Layout()
    for _title, page in pages.SETUPS[pages.KIND][1]:
        page(layout, ctx)
    for done in pages.CHECKS[pages.KIND]:
        done(ctx)
    for fn in ("draw_header", "draw_header_preset", "draw"):
        pages.FRESING_PT_vehicles.__dict__[fn](NS(layout=layout), ctx)
    return layout.texts


# ---------------------------------------------------------------------------------------------- failed when written

@pytest.mark.parametrize("before", [False, True])
def test_a_set_up_that_stops_leaves_no_joints_behind(before):
    """Up 0 and Down 0 on a rigid axle: refused while the joints were being made – 18 joints stayed, twice as many with
    names like "· Test truck Steer · 1a2b" when the vehicle had been set up before; Remove took only half of them."""
    scene = fresh(TRUCK)
    rig = pick(scene, "Cab")
    if before:
        rig = VR.set_up(scene, rig.top, rig=rig)
    names = sorted(j.name for j in scene.fresing.joints)
    rig.axles[1].up = rig.axles[1].down = 0.0
    try:
        rig = VR.set_up(scene, rig.top, rig=rig)
    except RuntimeError as exc:
        assert sorted(j.name for j in scene.fresing.joints) == names
        assert any(n.bad for n in VR.notes(scene, VR.active(scene))), "the Check said nothing"
        assert "table" not in str(exc)                              # words for the user, not the inside
    VR.take_off(scene, VR.active(scene))
    assert len(scene.fresing.joints) == 0


def test_a_refused_set_up_does_not_move_the_vehicle():
    """set_up: "RuntimeError … then nothing was changed" – but a driven vehicle was taken back to its start first."""
    scene = fresh()
    rig = pick(scene, "Body")
    own_joint(scene, rig, 1, "L", ["Rear L Rim", "Rear L Tyre"], "W")
    rig = VR.set_up(scene, rig.top, rig=rig)
    rig.forward = 2.0
    joints.create(scene, "ROTATE", [], Vector((0, 0, 2)), Vector((0, 0, 1)), name="Motor", base=rig.top, allow_empty=True,
                  stack=False)
    joints.set_follows(scene, joints.find(scene, "W"), "Motor")
    p = places(rig)
    with pytest.raises(RuntimeError, match="follows"):
        VR.set_up(scene, rig.top, rig=rig)
    assert off(p, places(rig)) < 1e-5 and rig.forward == pytest.approx(2.0)


def test_back_to_start_after_a_pose_put_the_vehicle_back(models):
    """A vehicle inside a model: a pose (or CAD pose) puts its sub-assembly back, "Forward" still said 5 m and Back to start
    then drove it 5 m the other way."""
    scene, rig = made(models("nest"), "Van Deck")
    states.save_pose(scene, "Start")
    p = places(rig)
    rig.forward = 5.0
    states.apply_pose(scene, "Start")
    assert off(p, places(rig)) < 1e-5
    VR.back_to_start(scene, rig)
    assert off(p, places(rig)) < 1e-4


def test_removing_a_copy_puts_its_own_joint_under_the_copy():
    """The user's wheel joint A sits on his joint Under. Taking the set-up off the COPY put the copy's A under the
    ORIGINAL's Under: turning that one moved the copy's wheel."""
    scene = fresh()
    rig = pick(scene, "Body")
    for name in ("Under", "A"):
        own_joint(scene, rig, 0, "L", ["Front L Rim"], name)
    rig = VR.set_up(scene, rig.top, rig=rig)
    copy.paste(scene, [rig.top])
    other = VR.rigs(scene)[1]
    top = other.top
    VR.take_off(scene, other)
    j = next(x for x in scene.fresing.joints if x.name == "A (2)")
    assert build.model_root_of(j.frame) == top
    wheel = next(o for o in VR.parts_below(top) if VR._name(o) == "Front L Rim")
    bpy.context.view_layer.update()
    was = np.array(wheel.matrix_world)
    joints.set_value(joints.find(scene, "Under"), 0.5)
    bpy.context.view_layer.update()
    assert np.abs(np.array(wheel.matrix_world) - was).max() < 1e-6


@pytest.mark.parametrize("limits, metres", [(None, 30.0), ((-math.pi, math.pi), 3.0)])
def test_a_wheel_on_the_users_own_joint_rolls_as_far_as_the_others(limits, metres):
    """A joint of the user's own keeps its limits (none = 10 turns): from there on its wheel slides, without a word."""
    scene = fresh()
    rig = pick(scene, "Body")
    j = own_joint(scene, rig, 0, "L", ["Front L Rim", "Front L Tyre"], "Mine")
    if limits:
        j.use_limits, (j.rot_min, j.rot_max) = True, limits
        joints.apply_limits(j)
    rig = VR.set_up(scene, rig.top, rig=rig)
    said = any("limit" in n.text for n in VR.notes(scene, rig))
    rig.forward = metres
    assert said or val(scene, rig, "1L.roll") == pytest.approx(val(scene, rig, "1R.roll"), rel=1e-4)


def test_a_model_update_that_takes_a_whole_axle(models, tmp_path, monkeypatch):
    """Both rear wheels are gone in the new file: "could not be set up again … axle 2: no wheels", and the Suspension page
    stopped with an IndexError. The wheels that are left are a vehicle with one axle."""
    scene, rig = made()
    reimport.update_model(bpy.context, build.model_root_of(rig.top), cache_of(models("car_noaxle"), tmp_path))
    rig = VR.rigs(scene)[0]
    draw_all(monkeypatch)
    assert VR.look_like(rig) == "2 wheels on 1 axle"
    assert VR.why_not(scene, rig) == ""


def test_remove_of_both_wheels_of_an_axle(monkeypatch):
    scene, rig = made()
    remove.remove(scene, [part(scene, f"Rear {s} {n}") for s in "LR" for n in ("Rim", "Tyre")])
    rig = VR.rigs(scene)[0]
    draw_all(monkeypatch)
    assert VR.why_not(scene, rig) == ""


def test_the_suspension_page_with_an_axle_without_wheels(monkeypatch):
    """The page must never raise, whatever the text of the vehicle says."""
    scene, rig = made()
    sp = VR.draft(rig)
    sp["axles"][1]["sides"] = {}
    VR.write(rig, sp)
    draw_all(monkeypatch)


def test_a_rigid_axle_that_loses_a_wheel_still_drives(models, tmp_path):
    scene, rig = made(TRUCK)
    reimport.update_model(bpy.context, build.model_root_of(rig.top), cache_of(models("truck_nowheel"), tmp_path))
    rig = VR.rigs(scene)[0]
    assert VR.why_not(scene, rig) == ""


@pytest.mark.parametrize("path", [CAR, TRUCK])
def test_no_wheel_slides_at_full_lock(path):
    """The steered wheels' centres swing round their king pins; the sums take them where they stand straight ahead: 1 % slide
    at 35 degrees on the truck, 8 % at 75."""
    scene, rig = made(path)
    start = places(rig)
    worst = slide(scene, rig, start, V.largest_steer(VR.spec(rig)))
    assert max(worst.values()) < 0.004, worst


def test_a_vehicle_with_two_front_axles_steers_both(models):
    """4 axles, the second 1.7 m behind the first: only the first steers, the second is dragged 35 % sideways at full lock
    and nothing is said."""
    scene = fresh(models("crane4"))
    rig = pick(scene, "Crane Deck")
    said = [n.text for n in VR.notes(scene, rig)]
    rig = VR.set_up(scene, rig.top, rig=rig)
    start = places(rig)
    worst = slide(scene, rig, start, V.largest_steer(VR.spec(rig)))
    assert max(v for k, v in worst.items() if k[0] == 1) < 0.05 or any("slide" in t or "steer" in t for t in said), worst


@pytest.mark.parametrize("turned", [(0.05, 0.0, 0.0), (0.0, 0.05, 0.0)])
def test_a_model_that_stands_on_a_slope(turned):
    """The model's root tilted 3 degrees before the first look: 2 of the 4 wheels are found, no word about the others."""
    scene = fresh()
    root = build.model_root_of(part(scene, "Body"))
    root.rotation_mode, root.rotation_euler = "XYZ", turned
    bpy.context.view_layer.update()
    assert VR.look_like(pick(scene, "Body")) == "4 wheels on 2 axles"


@pytest.mark.parametrize("key", ["1L.roll", "steer", "1L.travel"])
def test_a_joint_of_the_vehicle_that_was_deleted_is_noticed(key):
    """The user deletes one in the joint list: "" = everything is fine, and the vehicle drives with a wheel that slides or
    cannot steer."""
    scene, rig = made()
    joints.remove(scene, VR.joint(scene, rig, key))
    assert VR.why_not(scene, VR.rigs(scene)[0]) != ""


def test_two_vehicles_do_not_take_each_others_wheels(models):
    """The van's outer group is set up; then its inner sub-assembly as another vehicle: the first keeps joints that move
    nothing and still says it is fine."""
    scene, a = made(models("nest"), "Van Deck")
    uid = a.uid
    b = VR.pick_body(scene, [part(scene, "Van Deck").parent], exact=True)
    if b.uid == uid:
        return
    said = bool(VR.notes(scene, b))
    try:
        VR.set_up(scene, b.top, rig=b)
    except RuntimeError:
        return
    a = VR.by_uid(scene, uid)
    whole = a is not None and all(joints.members(VR.joint(scene, a, k)) for k in ("1L.roll", "1R.roll", "2L.roll"))
    assert said or a is None or whole or VR.why_not(scene, a)


@pytest.mark.parametrize("button, settings", [("vehicle_make", {}), ("vehicle_level", {"up": True})])
def test_the_buttons_when_the_sub_assembly_is_gone(button, settings):
    scene, rig = made()
    bpy.data.objects.remove(rig.top)
    try:
        getattr(bpy.ops.fresing, button)(**settings)
    except RuntimeError as exc:
        assert "Traceback" not in str(exc)


def test_a_wheel_part_used_as_something_else_is_said_in_words():
    """A wheel's own parts put in as the upright: the Check says "everything fits", Set it up refuses with "axle 1 L: a
    wheel needs parts, at (3 numbers) and r"."""
    scene = fresh()
    rig = pick(scene, "Body")
    try:
        VR.use_part(scene, rig, 0, "L", "knuckle", [part(scene, "Front L Rim"), part(scene, "Front L Tyre")])
    except RuntimeError:
        return
    try:
        VR.set_up(scene, rig.top, rig=rig)
    except RuntimeError as exc:
        assert any(n.bad for n in VR.notes(scene, rig)) and "3 numbers" not in str(exc)


def test_back_to_start_after_dragging_the_slider_for_long():
    """3,000 small steps of the Forward slider (150 m) with a curve in it: 1.6 mm beside the start, and it stays there."""
    scene, rig = made()
    p = places(rig)
    for k in range(3000):
        if k % 500 == 0:
            joints.set_value(VR.joint(scene, rig, "steer"), 0.05 * (-1) ** (k // 500))
        rig.forward = (k + 1) * 0.05
    joints.set_value(VR.joint(scene, rig, "steer"), 0.0)
    VR.back_to_start(scene, rig)
    assert off(p, places(rig)) < 1e-4


@pytest.mark.parametrize("harm", ["points", "axis", "rack", "frame"])
def test_a_broken_text_is_refused_not_a_crash(harm):
    """The text may come from the vehicle library (0847d): RuntimeError with words, as RIG-API says."""
    scene, rig = made()
    sp = VR.spec(rig)
    side = sp["axles"][0]["sides"]["L"]
    if harm == "points":
        side["points"] = None
    elif harm == "axis":
        side["wheel"]["axis"] = [0.0, 1.0]
    elif harm == "rack":
        sp["rack"] = None
    else:
        sp["frame"] = [0.0] * 16
    try:
        VR.set_up(scene, rig.top, sp, rig=rig)
    except RuntimeError:
        pass


def test_set_up_leaves_the_callers_text_alone():
    scene, rig = made()
    sp = {k: v for k, v in VR.spec(rig).items() if k not in ("round", "sig", "left_out")}
    was, top = json.dumps(sp), rig.top
    VR.take_off(scene, rig)
    VR.set_up(scene, top, sp)
    assert json.dumps(sp) == was


# ---------------------------------------------------------------------------------------------- held

def test_a_wheel_of_twenty_parts_turns_and_its_caliper_does_not(models):
    scene, rig = made(models("many"), "Buggy Deck")
    for i, s, d in V.stations(VR.spec(rig)):
        assert len(d["wheel"]["parts"]) == 21
        assert ["caliper" in k for k in d["knuckle"]] == [True]
    start = places(rig)
    assert max(slide(scene, rig, start, 0.0).values()) < 0.004
    joints.set_value(VR.joint(scene, rig, "1L.roll"), 1.0)
    now = places(rig)
    turned = {VR._name(o) for o in VR.parts_below(rig.top) if np.abs(now[VR._uid(o)][:3, :3] - start[VR._uid(o)][:3, :3])
              .max() > 0.1}
    assert turned and not any("caliper" in n for n in turned)


def test_three_wheels_roll_and_come_back(models):
    scene, rig = made(models("trike"), "Trike Deck")
    start = places(rig)
    for steer, ds in ((0.0, 5e-4), (0.3, 5e-4), (-0.3, -5e-4)):
        assert max(slide(scene, rig, start, steer, ds).values()) < 0.004
    VR.at_rest(scene, rig)
    assert off(start, places(rig)) < 1e-5


@pytest.mark.parametrize("sense, value", [(1, 0.5), (-1, 0.5), (-1, 0.0)])
def test_the_users_own_joint_on_the_rim_alone(sense, value):
    scene = fresh()
    rig = pick(scene, "Body")
    cad = places(rig)
    joints.set_value(own_joint(scene, rig, 0, "L", ["Front L Rim"], "Mine", sense), value)
    rig = VR.set_up(scene, rig.top, rig=rig)
    assert VR.joint(scene, rig, "1L.roll").name == "Mine"
    assert joints.get_value(joints.find(scene, "Mine")) == pytest.approx(value)
    joints.set_value(joints.find(scene, "Mine"), 0.0)
    assert off(cad, places(rig)) < 1e-5
    assert max(slide(scene, rig, cad, 0.0).values()) < 0.004
    VR.at_rest(scene, rig)
    joints.set_value(joints.find(scene, "Mine"), 0.7)
    VR.take_off(scene, rig)
    assert [j.name for j in scene.fresing.joints] == ["Mine"]
    joints.set_value(joints.find(scene, "Mine"), 0.0)
    bpy.context.view_layer.update()
    now = {VR._uid(o): np.array(o.matrix_world, float) for o in build.iter_parts(scene)}
    assert off({k: v for k, v in cad.items() if k in now}, now) < 1e-5


@pytest.mark.parametrize("scale", [(1, -1, 1), (-1, 1, 1)])
def test_a_mirrored_model(scale):
    scene = fresh()
    build.model_root_of(part(scene, "Body")).scale = scale
    bpy.context.view_layer.update()
    rig = pick(scene, "Body")
    p = places(rig)
    rig = VR.set_up(scene, rig.top, rig=rig)
    assert off(p, places(rig)) < 1e-5
    assert max(slide(scene, rig, p, 0.2).values()) < 0.006
    VR.at_rest(scene, rig)
    assert off(p, places(rig)) < 1e-5


def test_a_copy_of_a_copy_of_a_driven_vehicle():
    scene, rig = made()
    joints.set_value(VR.joint(scene, rig, "steer"), 0.3)
    joints.set_value(VR.joint(scene, rig, "1L.travel"), 0.04)
    rig.forward = 6.0
    p = places(rig)
    copy.paste(scene, [rig.top])
    copy.paste(scene, [VR.rigs(scene)[1].top])
    a, _b, c = VR.rigs(scene)
    assert off(p, places(a)) < 1e-6
    D = np.array(c.top.matrix_world) @ np.linalg.inv(np.array(a.top.matrix_world))
    at = {VR._name(o): np.array(o.matrix_world, float) for o in VR.parts_below(c.top)}
    assert max(np.abs(D @ p[VR._uid(o)] - at[VR._name(o)]).max() for o in VR.parts_below(a.top)) < 2e-5
    c.forward = 2.0
    assert off(p, places(a)) < 1e-6 and a.forward == pytest.approx(6.0)
    VR.take_off(scene, VR.rigs(scene)[1])
    assert [len(VR.joints_of(scene, r)) for r in VR.rigs(scene)] == [33, 33] and len(scene.fresing.joints) == 66


def test_parts_that_are_hidden_stand_right_when_shown():
    scene = fresh()
    rig = pick(scene, "Body")
    p, obs = places(rig), VR.parts_below(rig.top)
    logic.set_hidden_many(obs, True)
    rig = VR.set_up(scene, rig.top, rig=rig)
    joints.set_value(VR.joint(scene, rig, "steer"), 0.3)
    rig.forward = 4.0
    VR.set_axle(rig, 0, suspension="SIMPLE")
    rig = VR.set_up(scene, rig.top, rig=rig)
    VR.at_rest(scene, rig)
    logic.set_hidden_many(obs, False)
    assert off(p, places(rig)) < 1e-5


def test_build_and_stop_leave_a_driven_vehicle_where_it_is():
    scene, rig = made()
    rig.forward = 2.0
    p = places(rig)
    bpy.ops.fresing.anim_add()
    b = scene.fresing.animations[0].blocks.add()
    b.kind, b.joint, b.duration, b.to_angle = "JOINT", VR.joint(scene, rig, "steer").name, 1.0, 0.4
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    assert "animation" in VR.why_not(scene, rig)
    rig.forward = 9.0
    assert rig.forward == pytest.approx(2.0)
    animation.clear_keys(scene)
    assert off(p, places(rig)) < 1e-5
    VR.at_rest(scene, rig)
    assert abs(rig.top.matrix_basis.translation.x) < 1e-6


def test_moved_by_hand_between_two_drives():
    scene, rig = made()
    joints.set_value(VR.joint(scene, rig, "steer"), 0.3)
    was = rig.top.matrix_world.copy()
    rig.forward = 3.0
    bpy.context.view_layer.update()
    H = Matrix.Translation((10, 5, 1)) @ Matrix.Rotation(0.7, 4, "Z")
    rig.top.matrix_world = H @ rig.top.matrix_world
    bpy.context.view_layer.update()
    rig.forward = 7.0
    VR.back_to_start(scene, rig)
    bpy.context.view_layer.update()
    assert np.abs(np.array(rig.top.matrix_world) - np.array(H @ was)).max() < 1e-5


def test_the_pages_in_odd_states(monkeypatch):
    scene = fresh()
    draw_all(monkeypatch)
    rig = pick(scene, "Body")
    draw_all(monkeypatch)
    rig = VR.set_up(scene, rig.top, rig=rig)
    draw_all(monkeypatch)
    for _ in range(4):
        k = next(n for n, w in enumerate(VR.draft(rig)["round"]) if w["on"])
        VR.tick(scene, rig, k)
        draw_all(monkeypatch)
    for text in ("", "{", "[]", "null", '{"axles": null}'):
        rig.data = text
        draw_all(monkeypatch)
    joints.remove_many(scene, [j.name for j in scene.fresing.joints])
    draw_all(monkeypatch)
    bpy.data.objects.remove(rig.top)
    draw_all(monkeypatch)


# ---------------------------------------------------------------------------------------------- written after the fixes

@pytest.mark.parametrize("before", [False, True])
@pytest.mark.parametrize("nth", [1, 9])
def test_an_error_half_way_puts_everything_back(monkeypatch, before, nth):
    """Whatever stops the making of the joints: names, values, the user's rider and wheel joint, and where the vehicle was
    driven to are as before."""
    scene = fresh()
    rig = pick(scene, "Body")
    own_joint(scene, rig, 1, "L", ["Rear L Rim"], "Mine")
    if before:
        rig = VR.set_up(scene, rig.top, rig=rig)
        VR.joint(scene, rig, "steer").name = "My steer"
        joints.create(scene, "ROTATE", [], Vector((0, 0, 1)), Vector((1, 0, 0)), name="Rider",
                      base=VR.joint(scene, rig, "1L.upper_arm").motion, allow_empty=True, stack=False)
        joints.set_value(VR.joint(scene, rig, "steer"), 0.2)
        joints.set_value(VR.joint(scene, rig, "1R.travel"), 0.03)
        rig.forward = 3.0
    VR.set_axle(rig, 0, travel=[-0.05, 0.05])
    p, names = places(rig), sorted(j.name for j in scene.fresing.joints)
    values = {j.name: joints.get_value(j) for j in scene.fresing.joints}
    real, n = joints.set_table, [0]

    def stops(*a, **k):
        n[0] += 1
        if n[0] == nth:
            raise RuntimeError("no more ink")
        return real(*a, **k)
    monkeypatch.setattr(joints, "set_table", stops)
    with pytest.raises(RuntimeError, match="no more ink.*Nothing was changed"):
        VR.set_up(scene, rig.top, rig=rig)
    monkeypatch.undo()
    rig = VR.rigs(scene)[0]
    assert sorted(j.name for j in scene.fresing.joints) == names
    assert off(p, places(rig)) < 1e-5
    assert {j.name: joints.get_value(j) for j in scene.fresing.joints} == pytest.approx(values, abs=1e-6)
    assert VR.is_made(rig) == before and VR.draft(rig)["axles"][0]["travel"] == [-0.05, 0.05]
    if before:
        assert rig.forward == pytest.approx(3.0) and VR.is_stale(rig)
        assert joints.rides_on(scene, joints.find(scene, "Rider")).name == VR.joint(scene, rig, "1L.upper_arm").name
    rig = VR.set_up(scene, rig.top, rig=rig)                # and then it works
    assert off(p, places(rig)) < 1e-5 and VR.why_not(scene, rig) == ""


def test_set_it_up_again_leaves_a_driven_vehicle_where_it_is():
    scene, rig = made()
    cad = places(rig)
    joints.set_value(VR.joint(scene, rig, "steer"), 0.25)
    rig.forward = 4.0
    p = places(rig)
    VR.set_axle(rig, 1, suspension="SIMPLE")
    rig = VR.set_up(scene, rig.top, rig=rig)
    assert off(p, places(rig)) < 1e-5 and rig.forward == pytest.approx(4.0)
    VR.at_rest(scene, rig)
    assert off(cad, places(rig)) < 1e-5


def test_the_users_joint_turns_without_end_and_gets_its_limits_back():
    scene = fresh()
    rig = pick(scene, "Body")
    own_joint(scene, rig, 0, "L", ["Front L Rim", "Front L Tyre"], "Mine", -1)
    rig = VR.set_up(scene, rig.top, rig=rig)
    rig = VR.set_up(scene, rig.top, rig=rig)
    rig.forward = 40.0
    assert val(scene, rig, "1L.roll") == pytest.approx(-val(scene, rig, "1R.roll"), rel=1e-4)
    VR.back_to_start(scene, rig)
    VR.take_off(scene, rig)
    j = joints.find(scene, "Mine")
    assert not j.is_motor and not j.use_limits and not [k for k in j.motion.keys() if k.startswith("fr_rig")]


def test_an_unticked_wheel_gives_its_joint_back():
    scene = fresh()
    rig = pick(scene, "Body")
    own_joint(scene, rig, 0, "L", ["Front L Rim", "Front L Tyre"], "Mine")
    rig = VR.set_up(scene, rig.top, rig=rig)
    VR.tick(scene, rig, next(n for n, w in enumerate(VR.draft(rig)["round"])
                             if "Front L" in "".join(VR.names_of(rig, w["parts"]))))
    rig = VR.set_up(scene, rig.top, rig=rig)
    j = joints.find(scene, "Mine")
    assert not [k for k in j.motion.keys() if k.startswith("fr_rig")] and any("Mine" in w for w in VR.SAID)
