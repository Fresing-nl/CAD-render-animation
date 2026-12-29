"""Trailers in the app (task 0884c), broken on purpose by someone who did not write them: vehicles that stand on something or carry something, trailers
that change trucks, two trucks at once, vehicles deleted, hidden and copied, a drive driven again from the middle, broken data in the file, undo,
Build twice – and that a scene with many of them stays quick."""

import json
import math
import os
import random
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from test_vehicle_combos import (C, CH, CR, DR, L, V, VC, VR, addon, animation, drives, eye, joints, logic, pair, place, put,  # noqa: E402,F401
                                 scene, tractor)
from dataclasses import replace  # noqa: E402

from fresing_render.core import drive as D  # noqa: E402

SPLIT_FROM = "test_vehicle_combos"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def update():
    bpy.context.view_layer.update()


def one_mesh(sc, kind, at=(0.0, 0.0), z=0.0, **choices):
    """A vehicle as the picker puts it down: one mesh, no moving parts yet."""
    ob = V.add(sc, V.SP.new(kind, **choices), (*at, z), 0.0)
    update()
    return ob


def on_wheels(sc, ob):
    return VC.ready(sc, ob).top


def coupled(sc, kind="semi_curtain", at=(0.0, 0.0), **choices):
    """(truck, trailer, the pair's name), each set up by itself first."""
    a, b = (on_wheels(sc, o) for o in pair(sc, kind, at, **choices))
    return a, b, VC.couple(sc, a, b).name


def gap(sc, a, b):
    """m between the king pin (or eye) and the coupling."""
    return float(np.linalg.norm(eye(sc, b, "hitch") - eye(sc, a, "coupling")))


def hoses(sc):
    return [o for o in sc.objects if o.get(CH.TAG) and o.type == "MESH"]


def places(sc):
    update()
    return {o.name: np.array(o.matrix_world, float) for o in sc.objects if not o.get(CH.TAG)}


def apart(was, now):
    assert was.keys() == now.keys()
    return max(float(np.abs(was[n] - now[n]).max()) for n in was)


def under(sc, truck, trailer_pin, start, ahead=15.0):
    """The way of a truck in front of a king pin and back under it (the trailer looks along +x), and where it ends."""
    rig = VC.rig_of(sc, truck)
    x = float(trailer_pin[0]) - (VC.coupling(rig)["at"][0] - VC.V.turn_line(VR.spec(rig)))
    y = float(trailer_pin[1])
    d = D.drawn("truck", [start, (x + ahead, y)], end_dir=(1, 0))
    back = D.drawn("truck", [(x + ahead, y), (x, y)], start_dir=(-1, 0), end_dir=(-1, 0)).pieces[0]
    return replace(d, pieces=[*d.pieces, replace(back, reverse=True)]), (x, y)


def in_front(sc, kind, metres=6.0):
    """A tractor ``metres`` in front of a standing trailer, ready to back under it."""
    a, b = tractor(sc), put(sc, kind, (18.0, 0.0))
    a, b = on_wheels(sc, a).name, on_wheels(sc, b).name
    a, b = sc.objects[a], sc.objects[b]
    a.location.x += eye(sc, b, "hitch")[0] - eye(sc, a, "coupling")[0] + metres
    update()
    return a, b


# ------------------------------------------------------------------------------------------- it freezes or stops Blender

FREEZE = """
import faulthandler, sys
sys.path[:0] = [{root!r}, {root!r} + "/tests"]
import bpy, addon_utils, fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
addon_utils.enable("cycles", default_set=True)
from test_vehicle_combos import VC, pair, put, tractor
sc = bpy.context.scene
for ob in (tractor(sc, (0, 0)), put(sc, "semi_curtain", (-25, 0)), put(sc, "van", (0, -20), design="van_city")):
    VC.ready(sc, ob)
t, s = tractor(sc, (0, 30)), put(sc, "semi_flat", (-25, 30))
faulthandler.enable()
faulthandler.dump_traceback_later(6, exit=True)
{what}(sc, t, s)
print("IT WORKED", flush=True)
"""


def test_a_truck_and_trailer_beside_three_other_vehicles():
    """Three vehicles stand on their wheels already; then a new truck and a new trailer are coupled (or the trailer is fetched). Reading ``a.top``
    after the second set-up grew the list reads freed memory: Blender hangs for ever or stops. In programs of their own, side by side.
    (A hang ends 6 s after the set-up, by faulthandler; the 300 s are for Blender's start and the set-up on a busy test machine: 77 s to over 120 s.)"""
    runs = [(what, subprocess.Popen([sys.executable, "-c", FREEZE.format(root=ROOT, what=what)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
            for what in ("VC.couple", "VC.fetch")]
    said = {what: p.communicate(timeout=300)[0] for what, p in runs}
    assert all("IT WORKED" in text for text in said.values()), {k: v[-900:] for k, v in said.items() if "IT WORKED" not in v}


# ------------------------------------------------------------------------------------------- what coupling takes away

def test_on_a_deck_it_stays_on_the_deck(scene):
    """Truck and trailer (one mesh each) ride on something: coupled they still do."""
    deck = bpy.data.objects.new("Deck", None)
    scene.collection.objects.link(deck)
    deck.location.z = 4.0
    update()
    a, b = one_mesh(scene, "truck", (0, 0), 4.0, body="tractor"), one_mesh(scene, "semi_curtain", (-25, 0), 4.0)
    for ob in (a, b):
        ob.parent, ob.matrix_parent_inverse = deck, deck.matrix_world.inverted()
    update()
    c = VC.couple(scene, a, b)
    z = place(c.puller)[2, 3], place(c.trailer)[2, 3]
    deck.location.z = 5.0
    now = place(c.puller)[2, 3], place(c.trailer)[2, 3]
    assert np.subtract(now, z) == pytest.approx([1.0, 1.0], abs=1e-3)


def test_what_the_user_put_on_a_trailer_is_still_there(scene):
    """Cargo parented to a trailer, the collection it lies in and that it is hidden in renders outlive coupling it."""
    a, b = one_mesh(scene, "truck", (0, 0), body="tractor"), one_mesh(scene, "semi_flat", (-25, 0))
    yard = bpy.data.collections.new("Yard")
    scene.collection.children.link(yard)
    for col in list(b.users_collection):
        col.objects.unlink(b)
    yard.objects.link(b)
    cargo = bpy.data.objects.new("My cargo", bpy.data.meshes.new("My cargo"))
    scene.collection.objects.link(cargo)
    cargo.parent = b
    update()
    c = VC.couple(scene, a, b)
    lost = [] if "My cargo" in bpy.data.objects else ["the cargo is deleted"]
    lost += [] if yard in c.trailer.users_collection[:] else ["the trailer left its collection"]
    assert not lost


def test_a_refused_coupling_changes_nothing(scene):
    """A van without a tow bar: "nothing was changed" is what ``couple`` promises, and Ctrl+Z has no step for it."""
    a, b = one_mesh(scene, "van", design="van_city"), one_mesh(scene, "semi_curtain", (-20, 0))
    was = len(scene.objects), len(scene.fresing.joints), len(scene.fresing.vehicle_rigs)
    with pytest.raises(RuntimeError):
        VC.couple(scene, a, b)
    assert (len(scene.objects), len(scene.fresing.joints), len(scene.fresing.vehicle_rigs)) == was


# ------------------------------------------------------------------------------------------- deleted, hidden, copied

@pytest.mark.parametrize("which", ("truck", "trailer"))
def test_deleted_its_hoses_go_too(scene, which):
    a, b, _n = coupled(scene)
    top = a if which == "truck" else b
    bpy.data.batch_remove([*top.children_recursive, top])
    update()
    update()
    assert not [o.name for o in hoses(scene) if o.visible_get() or not o.hide_render]


def test_hidden_its_hoses_are_hidden(scene):
    a, b, _n = coupled(scene)
    logic.set_hidden_many([a, b], True)
    update()
    assert not a.visible_get() and not b.visible_get()
    assert not [o.name for o in hoses(scene) if o.visible_get() or not o.hide_render]


def test_a_copied_trailer_is_answered_in_words(scene):
    """What is shown of a coupled trailer is copied (Shift+D) and the copy clicked for another truck: coupled, or a sentence – no traceback."""
    _a, b, _n = coupled(scene)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [b, *b.children_recursive]:
        if ob.visible_get():
            ob.select_set(True)
    bpy.context.view_layer.objects.active = b
    bpy.ops.object.duplicate()
    new = next(o for o in bpy.context.selected_objects if o.parent not in bpy.context.selected_objects)
    new.location.y += 10.0
    update()
    t = on_wheels(scene, tractor(scene, (0, 30)))
    try:
        VC.couple(scene, t, new)
    except RuntimeError:
        pass


def test_a_trailer_that_hangs_keeps_its_legs_up_when_another_truck_is_to_fetch_it(scene):
    """Either it is refused, or the trailer goes on as it hangs: its legs are not put down behind the first truck."""
    a, b, _n = coupled(scene)
    legs = VR.joint(scene, VC.rig_of(scene, b), "legs")
    up = joints.get_value(legs)
    t = on_wheels(scene, tractor(scene, (0, 30)))
    try:
        VC.fetch(scene, t, b)
    except RuntimeError:
        return
    assert joints.get_value(VR.joint(scene, VC.rig_of(scene, b), "legs")) == pytest.approx(up, abs=1e-3)


# ------------------------------------------------------------------------------------------- trailers that change trucks

def test_the_pair_of_another_truck_is_left_alone(scene):
    """A trailer that two paths name is coupled behind a third truck: its two old rows go, never the row of a pair that has nothing to do with it."""
    a, b, _n = coupled(scene)
    item, _an, _bl = drives(scene, a, [(0, 0), (30, 0)])
    VC.at_end(scene, item, C.PUT)
    t2 = on_wheels(scene, tractor(scene, (0, 20)))
    VC.at_end(scene, DR.add(scene, t2, [(0, 20), (30, 20)], 0.0), C.PICK, b)
    d, e, other = coupled(scene, "semi_flat", (0, 40))
    t3 = on_wheels(scene, tractor(scene, (0, 60)))
    said = ""
    try:
        VC.couple(scene, t3, b)
    except RuntimeError as exc:
        said = str(exc)
    got = VC.get(scene, other)
    assert got is not None and got.on and got.puller == d and got.trailer == e, f"the other pair is gone ({said})"
    assert not said, said


def test_a_path_lets_go_only_of_its_own_trailer(scene):
    """Truck 1's path puts the trailer down at its end; then the trailer is coupled behind truck 2. The film: truck 2 keeps it."""
    a, b, _n = coupled(scene)
    item, anim, _bl = drives(scene, a, [(0, 0), (30, 0)])
    VC.at_end(scene, item, C.PUT)
    t2 = on_wheels(scene, tractor(scene, (0, 20)))
    VC.couple(scene, t2, b)
    drives(scene, t2, [(0, 20), (50, 20)])
    warned = animation.bake(scene, anim)["warnings"]
    scene.frame_set(scene.frame_end)
    assert gap(scene, t2, b) < 0.01, warned


@pytest.mark.parametrize("early", (False, True), ids=("after each other", "truck 2 is on its way meanwhile"))
def test_one_truck_brings_it_and_another_takes_it(scene, early):
    """Truck 1 brings the trailer (1 … 12 s) and lets it go; truck 2 couples it at about 40 s – also when truck 2's path begins before truck 1's."""
    a, b, _n = coupled(scene)
    item, anim, _bl = drives(scene, a, [(0, 0), (30, 0)])
    VC.at_end(scene, item, C.PUT)
    animation.bake(scene, anim)
    scene.frame_set(scene.frame_end)
    stands, pin = place(b), eye(scene, b, "hitch")
    animation.clear_keys(scene)
    t2 = on_wheels(scene, tractor(scene, (20, 30)))
    way, end = under(scene, t2, pin, (20, 30))
    second, _an, _bl = VC._new_path(scene, t2, way, {})
    VC.at_end(scene, second, C.PICK, b)
    DR.add_step(scene, DR.add(scene, t2, [end, (end[0] + 30.0, end[1] + 4.0)], 0.0))
    if early:
        long = [x.duration for x in anim.blocks]
        for block, start in zip(anim.blocks, (1.0, 0.0, long[1])):
            block.start_rule, block.start = "AT", start
    home = places(scene)
    warned = animation.bake(scene, anim)["warnings"]
    was, most = None, 0.0
    for f in range(1, scene.frame_end + 1, 4):
        scene.frame_set(f)
        now = place(b)[:3, 3]
        most = max(most, 0.0 if was is None else float(np.linalg.norm(now - was)))
        was = now
    assert most < 3.4, f"the trailer jumps {most:.1f} m in four pictures: {warned}"
    scene.frame_set(scene.frame_end)
    assert gap(scene, t2, b) < 0.01 and place(b)[0, 3] > stands[0, 3] + 25.0
    animation.clear_keys(scene)
    assert apart(home, places(scene)) < 2e-5


# ------------------------------------------------------------------------------------------- driven live

def test_live_the_truck_does_not_climb_onto_the_trailer_it_couples(scene):
    """It backs under a standing trailer and goes on pushing it back: the truck stays on the ground (the film has it there)."""
    a, _b = in_front(scene, "semi_flat")
    live = L.Live(scene, a, kind="truck")
    try:
        high = 0.0
        for _ in range(8 * 60):
            live.tick({"DOWN"}, (), 1 / 60)
            high = max(high, float(live.G[2, 3]))
        assert live.towed.events
        assert high < 0.05, f"the truck stands {high:.2f} m above the ground"
    finally:
        live.close()


@pytest.fixture
def heavy(scene):
    """A path of a heavy trailer whose rear is steered by hand from 2 s on and that is put down at the end."""
    a, _b, name = coupled(scene, "semi_heavy", design="semi_heavy_flat")
    item, _an, _bl = drives(scene, a, [(0, 0), (60, 0), (120, 0)], speed=6.0)
    VC.set_hand(scene, item, VC.get(scene, name), [[2, 0, 0], [4, 12, 0], [60, 12, 0]])
    VC.at_end(scene, item, C.PUT)
    return scene, a, item, name


def test_live_from_the_middle_the_film_does_what_was_driven(heavy):
    """Driven again from 11 s without touching Q or E: at the end of the take the film's trailer stands as it did live."""
    sc, a, item, _name = heavy
    live = L.Live(sc, a, item=item, again=(0, 0.7))
    for _ in range(300):
        live.tick({"UP"}, (), 1 / 60)
    when, fold = live.t0 + live.rec.seconds, math.degrees(live.towed.f.angles[0])
    item, _words = live.keep()
    _m, got, _cs = VC.train(sc, item, 50.0)
    t = DR.track_of(sc, item, 50.0).t
    film = math.degrees(got.angles[int(np.argmin(np.abs(t - t[0] - when)))][0])
    assert film == pytest.approx(fold, abs=1.0), f"live {fold:.1f} degrees, the film {film:.1f}"


def test_live_from_the_middle_the_end_stays_as_it_was(heavy):
    """The take comes back onto the old path ("Back on the old path."): what the path does at its end is still there."""
    sc, a, item, _name = heavy
    live = L.Live(sc, a, item=item, again=(0, 0.3))
    for _ in range(120):
        live.tick({"UP"}, (), 1 / 60)
    item, words = live.keep()
    assert "Back on the old path" in words
    assert [e[:2] for e in VC.events(item)] == [("END", C.PUT)]


def test_live_back_before_the_coupling_and_esc(scene):
    """Coupled on the way, then Backspace to before it: the trailer stands where it stood, can be coupled again, and Esc leaves nothing."""
    a, b = in_front(scene, "semi_curtain", 4.0)
    stood, was = place(b), places(scene)
    live = L.Live(scene, a, kind="truck")
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    t = live.towed.events[0][0]
    assert np.abs(place(b) - stood).max() > 0.5
    live.back(live.rec.seconds - t + 1.0)
    assert not live.towed.events and np.abs(place(b) - stood).max() < 1e-6
    L.drive_with(live, ((3, {"DOWN"}),), 1 / 30)
    assert live.towed.events
    live.close()
    assert not len(VC.pairs(scene)) and apart(was, places(scene)) < 1e-6


# ------------------------------------------------------------------------------------------- the room it needs

def test_the_strip_holds_a_trailer_coupled_on_the_way(scene):
    """Coupled at 0 s of the path it needs the room it needs when it hangs there from the start."""
    a, b, name = coupled(scene)
    item, _an, _bl = drives(scene, a)
    wide = CR.sweep(scene, item).width
    VC.get(scene, name).on = False
    VC.set_extra(scene, item, {"events": [[0.0, C.PICK, name]]})
    assert CR.sweep(scene, item).width == pytest.approx(wide, abs=0.05)


def test_the_strip_names_things_as_the_user_does(scene):
    """A trailer in its way is named once, as the list names it – not the app's own names of its pieces."""
    a = on_wheels(scene, tractor(scene))
    b = on_wheels(scene, put(scene, "semi_flat", (25.0, 0.0)))
    item, _an, _bl = drives(scene, a, [(0, 0), (40, 0)])
    _ob, words = CR.make(scene, item)
    red = next(w for w in words if w.startswith("Red"))
    assert "FR " not in red and DR.shown_name(b) in red, red


def test_the_strip_lies_on_a_ramp(scene):
    me = bpy.data.meshes.new("Ramp")
    me.from_pydata([(10, -20, 0), (30, -20, 2), (60, -20, 2), (10, 20, 0), (30, 20, 2), (60, 20, 2)], [], [(0, 1, 4, 3), (1, 2, 5, 4)])
    scene.collection.objects.link(bpy.data.objects.new("Ramp", me))
    a, _b, _n = coupled(scene)
    item, _an, _bl = drives(scene, a, [(5, 0), (30, 0), (44, 2), (55, 6)])
    P = np.array([v.co for v in CR.make(scene, item)[0].data.vertices])
    over = P[:, 2] - np.interp(P[:, 0], [10, 30, 60], [0, 2, 2])
    assert 0.0 < over.min() and over.max() < 0.06


# ------------------------------------------------------------------------------------------- broken data in the file

BROKEN = ({"events": 5}, {"events": [[math.inf, "PUT", "x"]]}, {"angles": 5}, {"lands": 5}, {"lands": [5]}, {"lands": [[1, 5]]},
          {"hand": {"NAME": [[1, 10 ** 400]]}})


def test_a_path_with_broken_data_still_builds(scene):
    """Of another version, or damaged: Build makes the film (with a sentence, or without what cannot be read)."""
    a, _b, name = coupled(scene, "semi_heavy", design="semi_heavy_flat")
    item, anim, _bl = drives(scene, a, [(0, 0), (20, 0)])
    whole, stops = item.data, []
    for text in BROKEN:
        d = json.loads(whole)
        d["extra"]["combo"] = json.loads(json.dumps(text).replace("NAME", name))
        item.data = json.dumps(d)
        try:
            animation.bake(scene, anim)
        except Exception as exc:                                    # noqa: BLE001 (every one is a Build that stops with a traceback)
            stops.append(f"{str(text)[:32]}: {type(exc).__name__}")
        animation.clear_keys(scene)
    assert not stops


@pytest.mark.parametrize("text", ('{"angles": 5}', '{"angles": [0], "rel": [' + ", ".join(["NaN"] * 16) + "]}"), ids=("angles", "rel"))
def test_a_pair_with_broken_data_still_follows(scene, text):
    a, b, name = coupled(scene)
    VC.get(scene, name).data = text
    a.location.x += 1.0
    update()
    assert np.isfinite(place(b)).all() and gap(scene, a, b) < 0.01


def test_steering_far_beyond_unsorted_and_twice(heavy):
    """Points out of order, two at one time, thousands of degrees: it still hangs on its pin, in every picture."""
    sc, a, item, name = heavy
    b = VC.get(sc, name).trailer
    VC.set_hand(sc, item, VC.get(sc, name), [[5, 900000, 900000], [1, -900000], [5, 3], [0, 3], [-4, 90, -90]])
    animation.bake(sc, animation.active(sc))
    for f in range(1, sc.frame_end + 1, 60):
        sc.frame_set(f)
        assert gap(sc, a, b) < 0.01


# ------------------------------------------------------------------------------------------- Build, undo, speed

def test_built_twice_stopped_and_in_any_order(scene):
    """Two animations of one road; every picture the same however one comes to it; Stop puts everything exactly back."""
    a, b, _n = coupled(scene, "semi_heavy", design="semi_heavy_flat")
    _i, one, _b = drives(scene, a, [(0, 0), (20, 0), (34, 8), (40, 24)])
    was = places(scene)
    animation.bake(scene, one)
    film = {}
    for f in range(1, scene.frame_end + 1, 20):
        scene.frame_set(f)
        film[f] = places(scene)
    animation.bake(scene, one)
    for f in random.Random(1).sample(list(film), len(film)):
        scene.frame_set(f)
        assert apart(film[f], places(scene)) == 0.0
    animation.clear_keys(scene)
    assert apart(was, places(scene)) < 1e-6
    two = scene.fresing.animations.add()
    two.name = "Second"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    DR.add_step(scene, DR.add(scene, a, [(0, 0), (30, -3)], 0.0))
    animation.bake(scene, animation.active(scene))
    scene.frame_set(scene.frame_end)
    assert gap(scene, a, b) < 0.01
    animation.clear_keys(scene)
    assert apart(was, places(scene)) < 1e-6


def test_undo_and_redo_of_everything(scene):
    """Coupled, a path, its strip, built, stopped, uncoupled: back and forth, no pointer to something that is gone."""
    a, b = on_wheels(scene, tractor(scene)).name, on_wheels(scene, put(scene, "semi_curtain", (-25, 0))).name

    def path(sc):
        drives(sc, sc.objects[a], [(5, 0), (30, 0)])

    steps = [lambda sc: bpy.ops.fresing.combo_couple(puller=a, trailer=b), path, lambda sc: bpy.ops.fresing.combo_room(),
             lambda sc: animation.bake(sc, animation.active(sc)), lambda sc: animation.clear_keys(sc), lambda sc: bpy.ops.fresing.combo_uncouple()]

    def look():
        sc = bpy.context.scene
        known = {o.as_pointer() for o in bpy.data.objects}
        assert all(o.as_pointer() in known for c in bpy.data.collections for o in c.objects)
        assert all(o.parent is None or o.parent.as_pointer() in known for o in bpy.data.objects)
        assert all(o.as_pointer() in known for c in VC.pairs(sc) for o in (c.puller, c.trailer) if o is not None)
        for ob in hoses(sc):
            for n in ob.modifiers[0].node_group.nodes:
                if n.type == "OBJECT_INFO" and n.inputs["Object"].default_value is not None:
                    assert n.inputs["Object"].default_value.as_pointer() in known
        return places(sc), [(c.name, c.on) for c in VC.pairs(sc)]

    bpy.ops.ed.undo_push(message="one")
    bpy.ops.ed.undo_push(message="two")
    seen = [look()]
    for i, step in enumerate(steps):
        step(bpy.context.scene)
        update()
        bpy.ops.ed.undo_push(message=str(i))
        seen.append(look())
    k = len(seen) - 1
    for way in [-1] * 6 + [1] * 6 + [-1] * 3:
        (bpy.ops.ed.undo if way < 0 else bpy.ops.ed.redo)()
        update()
        k += way
        P, rows = look()
        assert rows == seen[k][1] and apart(seen[k][0], P) < 2e-5
        bpy.context.scene.frame_set(5)
        bpy.context.scene.frame_set(1)


def test_many_coupled_trailers_stay_quick(scene, monkeypatch):
    """Every change of the scene lets the trailers follow. The list of pairs (each look goes through the scene's objects by name, twice a pair) is
    looked up as often for 6 pairs as for 2 – with 25 pairs a change cost 281 ms, 7 without them (tests on a 4-core machine)."""
    looks = []
    real = VC.living
    count = {}
    for n in range(1, 7):
        coupled(scene, at=(0.0, 8.0 * n))
        if n in (2, 6):
            monkeypatch.setattr(VC, "living", lambda sc: looks.append(1) or real(sc))
            looks.clear()
            VC.follow(scene)
            count[n] = len(looks)
            monkeypatch.setattr(VC, "living", real)
    assert count[6] <= count[2] + 2, count
