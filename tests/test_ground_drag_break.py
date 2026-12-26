"""Drag over the ground (task 0797), the independent tester's file: written from the brief by someone who did not write the
code. Sinking and floating are measured here with own rays (``sinks``), never with the app's reported numbers. The tests
under "faults" failed when they were written; a docstring there says what happened then, before task 0797 mended it."""

import math
import os
import sys
import types

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.blender import (animation, build, flex, ground_drag as D, joints, lesson, logic,  # noqa: E402
                                    maker_terrain, ops_ground_drag as O, place, surroundings, vessel_motion as VM)
from fresing_render.core import ground_place as G  # noqa: E402
from test_ground_drag import DATA, addon, fresh, lowest, select, slab  # noqa: E402,F401

FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


# ------------------------------------------------------------------------------------------------- helpers

def boxes(name, rows, prop="BOX"):
    """One object of boxes (x0, y0, z0, x1, y1, z1); ``prop``: something to drag, None: something to stand on."""
    v, f = [], []
    for a, b, c, d, e, g in rows:
        n = len(v)
        v += [(x, y, z) for z in (c, g) for x, y in ((a, b), (d, b), (d, e), (a, e))]
        f += [tuple(i + n for i in q) for q in FACES]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if prop:
        ob["fr_prop"] = prop
    bpy.context.view_layer.update()
    return ob


def plate(L, W, h=0.5):
    return boxes("Plate", [(-L / 2, -W / 2, 0, L / 2, W / 2, h)])


def bottom(ob) -> float:
    return min((ob.matrix_world @ v.co).z for v in ob.data.vertices)


def leans(ob) -> float:
    return math.degrees((ob.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))).angle(Vector((0, 0, 1))))


def _tree(ob):
    m = ob.matrix_world
    return BVHTree.FromPolygons([m @ v.co for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def sinks(thing, grounds, n=120) -> float:
    """How far the highest ground comes above the thing's lowest face (m, over a raster of rays; < 0 = it floats)."""
    t, gs = _tree(thing), [_tree(g) for g in grounds]
    P = np.array([thing.matrix_world @ v.co for v in thing.data.vertices])
    lo, hi = P.min(axis=0), P.max(axis=0)
    out = -math.inf
    for x in np.linspace(lo[0] + 1e-4, hi[0] - 1e-4, n):
        for y in np.linspace(lo[1] + 1e-4, hi[1] - 1e-4, max(5, int(n * (hi[1] - lo[1]) / (hi[0] - lo[0])))):
            a = t.ray_cast(Vector((x, y, lo[2] - 1)), Vector((0, 0, 1)))[0]
            if a is None:
                continue
            z = [p.z for p in (g.ray_cast(Vector((x, y, hi[2] + 200)), Vector((0, 0, -1)))[0] for g in gs)
                 if p is not None]
            if z:
                out = max(out, max(z) - a.z)
    return out


def path(scene, objs, x, y, turn=0.0, mode=None, off=None, step=0.5, real=None):
    """A mouse drag in a straight line to (x, y), seen from above, let go there."""
    d = D.Drag(scene, objs, real=real)
    if mode:
        d.mode = mode
    if off is not None:
        d.offset = off
    x0, y0 = d.x, d.y
    n = max(1, int(math.hypot(x - x0, y - y0) / step))
    for i in range(1, n + 1):
        p, q = x0 + (x - x0) * i / n, y0 + (y - y0) * i / n
        d.put(p, q, turn, pointed=lambda: d.ground.ray((p, q, 300.0), (0, 0, -1)))
    d.release()
    return d


def changed(scene, ob) -> bool:
    return D.changed(scene, ob, look=True)


def crane(built=False):
    scene, root = fresh()
    lesson.run(scene, "crane")
    if not built:
        animation.clear_keys(scene)
    return scene, build.model_roots(scene)[0]


def named(scene, name):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def places(scene) -> dict:
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world) for o in scene.objects}


# ------------------------------------------------------------------------ faults: the ship moves under the button

@pytest.mark.parametrize("what", ["stand", "mode", "height"])
def test_the_buttons_on_a_moving_ship_do_not_move_the_machine(what):
    """Nothing changed on the deck; at frame 37 (the sea moves the crane 0.37 m) each button wrote the sea's motion into
    the stored place: 0.37 m into the deck and 3.0 degrees askew; Height above it twice: 6.1 degrees."""
    scene, root = fresh()
    scene.fresing.background = "DECK"
    scene.fresing.sea_state = "ROUGH"
    scene.fresing.vessel.enabled = True
    bpy.context.view_layer.update()
    with VM.at_rest(scene):
        path(scene, [root], 4, 4)
        rest = root.matrix_world.copy()
    scene.frame_set(37)
    assert (root.matrix_world.translation - rest.translation).length > 0.1      # the ship does move
    select(root)
    if what == "stand":
        bpy.ops.fresing.ground_stand()
    elif what == "mode":
        bpy.ops.fresing.ground_mode(mode=G.UPRIGHT)
    else:
        scene.fresing.place.ground_height = 0.2
        scene.fresing.place.ground_height = 0.0
    with VM.at_rest(scene):
        assert leans(root) < 0.05, leans(root)
        assert abs(lowest(scene, root)) < 2e-3, lowest(scene, root)              # the deck is at 0


# -------------------------------------------------------------------------------- faults: something sinks in

@pytest.mark.parametrize("L,b,at", [(10, 0.05, (-3.5, 0.9)), (30, 0.2, (-8.1, 3.6)), (130, 0.8, (-39.4, 14.2))])
def test_a_small_thing_on_the_floor_is_not_swallowed(L, b, at):
    """A loose stone / bolt / block under a flat base sinks in whole when none of the ~80 drag points or fine points
    happens to lie on it: its corners are only looked at when a drag point had already met it (``Drag._stand``: who)."""
    bad = []
    for k in range(6):
        x, y = at[0] + k * 0.137 * L / 2, at[1] * (1 - 0.31 * k)
        scene, _ = fresh(None)
        slab("Floor", -90, -90, 90, 90, 0.0)
        boxes("Stone", [(x, y, 0, x + b, y + b, b)], None)
        t = plate(L, L / 2)
        path(scene, [t], 0, 0)
        bad.append(round(b - bottom(t), 4))
    assert max(bad) < 1e-3, bad


def test_a_stud_beside_a_finely_meshed_mat():
    """Only the 200 HIGHEST corners of the ground are looked at (``_from_bumps``): those of a mat under the belly used them
    all up, and the 30 mm stud under a foot sank in 29 mm."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 40, 40, 0.0)
    rows = [(-1 + i * .05, -1 + j * .05, 0, -.96 + i * .05, -.96 + j * .05, .3) for i in range(20) for j in range(20)]
    boxes("Mat", rows + [(2.513, .213, -.1, 2.53, .23, .03), (-4, -3, -.1, 4, 3, .001)], None)
    t = boxes("Frame", [(-3, -1, 0, -2, 1, 1.5), (2, -1, 0, 3, 1, 1.5), (-3, -1, 1, 3, 1, 1.5)])
    path(scene, [t], 0, 0)
    assert bottom(t) > 0.029, bottom(t)


@pytest.mark.parametrize("L,slope", [(16, 0.2), (24, 0.1)])
def test_a_long_thing_on_a_ramp_sees_the_ground_at_its_uphill_end(L, slope):
    """The rays start 1 m above its MIDDLE: where the ramp is more than 1 m higher at the uphill end they start inside it and
    fall through. The words then say "largest gap 8569 mm, part of it hangs over nothing" for a thing lying flat on the
    ramp, and a 0.3 m kerb up there goes 0.29 m into it."""
    scene, _ = fresh(None)
    grounds = [slab("Ramp", 10, -20, 90, 20, 0.0, slope=slope), slab("Floor", -60, -20, 10, 20, 0.0)]
    t = plate(L, 3)
    d = path(scene, [t], 45, 0, mode=G.FOLLOW)
    words, gap = d.words(), d.stand.gap
    x = 45 + L / 2 - 0.6
    z = (x - 10) * slope
    grounds.append(boxes("Kerb", [(x, -1.5, z - .1, x + .5, 1.5, z + .3)], None))
    path(scene, [t], 45, 0, mode=G.FOLLOW)
    assert (gap < 0.01, "nothing" not in words, sinks(t, grounds) < 0.005) == (True, True, True), \
        (gap, words, sinks(t, grounds))


def test_one_big_step_puts_a_long_thing_upright_on_a_ramp():
    """A typed distance or a flick = one step: 0.55 m into the ramp (the same drag in small steps: 0)."""
    scene, _ = fresh(None)
    grounds = [slab("Ramp", 10, -20, 90, 20, 0.0, slope=0.2), slab("Floor", -60, -20, 10, 20, 0.0)]
    t = plate(24, 3)
    path(scene, [t], 45, 0, mode=G.UPRIGHT, step=1e6)
    assert sinks(t, grounds) < 0.005, sinks(t, grounds)


def test_ground_with_shade_auto_smooth_is_ground():
    """Blender's own "Smooth by Angle" is a NODES modifier: ``_is_ground`` leaves such an object out and the thing stands on the
    floor, 0.6 m inside the pad."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 40, 40, 0.0)
    pad = slab("Pad", 5, -5, 15, 5, 0.6)
    ng = bpy.data.node_groups.new("Smooth by Angle", "GeometryNodeTree")
    ng.interface.new_socket("G", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("G", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.links.new(ng.nodes.new("NodeGroupInput").outputs[0], ng.nodes.new("NodeGroupOutput").inputs[0])
    pad.modifiers.new("Smooth by Angle", "NODES").node_group = ng
    t = plate(2, 2)
    path(scene, [t], 10, 0)
    assert abs(bottom(t) - 0.6) < 1e-3, bottom(t)


def test_a_pad_with_its_faces_inside_out():
    """It stands on the pad's BOTTOM face (0.5 m inside it) and says "On 'Pad'"."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 40, 40, 0.0)
    slab("Pad", 5, -5, 15, 5, 0.6, 0.5).data.flip_normals()
    bpy.context.view_layer.update()
    t = plate(2, 2)
    path(scene, [t], 10, 0)
    assert abs(bottom(t) - 0.6) < 1e-3, bottom(t)


# ---------------------------------------------------------------------------- faults: more than one thing selected

def test_a_prop_that_hangs_on_the_machine_moves_once():
    """Machine and the trolley parented to it both selected (a box select): the trolley was moved twice and ended 17.5 / 8.5 m
    beside the machine (``what_moves`` / ``move``)."""
    scene, root = fresh()
    slab("Floor", -40, -40, 60, 60, 0.0)
    p = surroundings.add_prop(scene, "TOOL_TROLLEY")
    p.location = (0, 0, 3)
    p.parent, p.matrix_parent_inverse = root, root.matrix_world.inverted()
    bpy.context.view_layer.update()
    rel = root.matrix_world.inverted() @ p.matrix_world
    select(root, p)
    path(scene, D.what_moves(bpy.context)[0], 20, 10)
    now = root.matrix_world.inverted() @ p.matrix_world
    assert (now.translation - rel.translation).length < 1e-4, now.translation


def test_two_things_leant_together_can_stand_up_again():
    """L while two things are held leans both; the lean is not kept on them, so each stays askew for good: 5.7 degrees on a flat
    floor with "Stay upright" on."""
    scene, root = fresh()
    slab("Floor", -40, -40, 0, 60, 0.0)
    slab("Ramp", 0, -40, 60, 60, 0.0, slope=0.1)
    p = surroundings.add_prop(scene, "PALLET")
    p.location = (3, 8, 0)
    bpy.context.view_layer.update()
    path(scene, [root, p], 30, 0, mode=G.FOLLOW)
    assert leans(root) > 5
    path(scene, [root], -20, 0, mode=G.UPRIGHT)
    assert leans(root) < 0.05, leans(root)


def test_a_subassembly_taken_off_a_leaning_machine_stands_up():
    """The machine's lean is known, the subassembly's is not: on the flat floor it stays 5.7 degrees askew on one edge, and the
    words are just "On 'Floor'"."""
    scene, root = fresh()
    slab("Floor", -60, -60, 0, 60, 0.0)
    slab("Ramp", 0, -60, 60, 60, 0.0, slope=0.1)
    path(scene, [root], 30, 0, mode=G.FOLLOW)
    boom = named(scene, "BOOM.ASM")
    logic.set_locked(boom, False, logic.cached_tree(scene))
    d = path(scene, [boom], -20, 0)
    assert leans(boom) < 0.05 or "lean" in d.words(), (leans(boom), d.words())


# ----------------------------------------------------------------------------- faults: Height above it, the choice

def test_height_above_it_stays_on_the_same_level():
    """The level is worked out as z - the NEW height: 2.5 m above a 3 m platform came out 2.5 m above the floor UNDER it."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 60, 60, 0.0)
    slab("Platform", 20, -20, 50, 30, 3.0)
    t = plate(4, 2)
    t.location = (35, 5, 3.0)
    bpy.context.view_layer.update()
    path(scene, [t], 36, 5)
    assert abs(bottom(t) - 3.0) < 1e-3
    select(t)
    scene.fresing.place.ground_height = 2.5
    assert abs(bottom(t) - 5.5) < 1e-3, bottom(t)


def test_height_back_to_nothing_does_not_jump_onto_the_roof():
    """3 m above the floor, then 0 again: it ended on top of the platform over it, at 3.0 m."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 60, 60, 0.0)
    slab("Platform", 20, -20, 50, 30, 3.0)
    t = plate(4, 2)
    path(scene, [t], 35, 5)
    assert abs(bottom(t)) < 1e-3
    select(t)
    scene.fresing.place.ground_height = 2.0
    scene.fresing.place.ground_height = 0.0
    a = bottom(t)
    scene.fresing.place.ground_height = 3.0
    scene.fresing.place.ground_height = 0.0
    assert abs(a) < 1e-3 and abs(bottom(t)) < 1e-3, (a, bottom(t))


def test_a_choice_does_not_drop_a_thing_that_was_lifted_since():
    """Put 4 m up with Place on purpose, then "Stay upright" clicked: it fell back to the floor ("one that STANDS already is
    set upright at once" - it does not stand)."""
    scene, root = fresh()
    slab("Floor", -40, -40, 60, 60, 0.0)
    path(scene, [root], 25, 5)
    place.move(scene, [root], Matrix.Translation((0, 0, 4)))
    select(root)
    bpy.ops.fresing.ground_mode(mode=G.UPRIGHT)
    assert abs(lowest(scene, root) - 4.0) < 1e-3, lowest(scene, root)


# ----------------------------------------------------------------------- faults: "the ground under it changed"

@pytest.mark.parametrize("x0", [5.00049, 5.12345])
def test_no_alarm_right_after_the_drag(x0):
    """The contact points are kept rounded to 1 mm: one on the pad's own edge then lies beside the pad."""
    scene, _ = fresh(None)
    slab("Floor", -60, -60, 60, 60, 0.0)
    slab("Pad", x0, -3, x0 + 2.0, 3, 0.4)
    t = plate(6, 3)
    path(scene, [t], x0 + 1, 0)
    assert not changed(scene, t)


def test_no_alarm_for_something_it_never_stood_on():
    """A pallet under its belly, 0.85 m clear of it, taken away: "The ground under it changed"."""
    scene, _ = fresh(None)
    slab("Floor", -60, -60, 60, 60, 0.0)
    p = surroundings.add_prop(scene, "PALLET")
    p.location = (10, 0, 0)
    bpy.context.view_layer.update()
    t = boxes("Frame", [(-3, -1, 0, -2, 1, 1.5), (2, -1, 0, 3, 1, 1.5), (-3, -1, 1, 3, 1, 1.5)])
    path(scene, [t], 10, 0)
    assert bottom(t) < 1e-4
    bpy.data.objects.remove(p)
    bpy.context.view_layer.update()
    assert not changed(scene, t)


def test_no_alarm_for_a_ground_with_another_name():
    scene, _ = fresh(None)
    f = slab("Floor", -60, -60, 60, 60, 0.0)
    t = plate(2, 2)
    path(scene, [t], 10, 0)
    f.name = "Hall floor"
    bpy.context.view_layer.update()
    assert not changed(scene, t)


def test_a_floor_two_metres_higher_is_seen():
    """The look starts 0.5 m above the contacts, inside the new solid floor, and falls through it: not seen – and "Stand on it
    again" leaves the thing at 0, 2 m inside it, "On 'Floor'"."""
    scene, _ = fresh(None)
    slab("Floor", -60, -60, 60, 60, 0.0)
    t = plate(4, 2, 1.5)
    path(scene, [t], 10, 0)
    slab("New hall floor", -30, -30, 30, 30, 2.0, 2.5)
    seen = changed(scene, t)
    select(t)
    bpy.ops.fresing.ground_stand()
    assert seen and abs(bottom(t) - 2.0) < 1e-3, (seen, bottom(t))


def test_ground_that_comes_up_under_the_part_that_hung_free_is_seen():
    """Only the spots it touched are kept (here all on the kerb): a hump 0.8 m high under the end that hung 0.3 m free
    goes 0.5 m into it without a word. On terrain an upright machine touches in ONE 0.4 m patch: a brush anywhere else
    under it is not seen."""
    scene, _ = fresh(None)
    slab("Low", -60, -60, 60, 60, 0.0)
    slab("Kerb", 5, -10, 6, 10, 0.3)
    t = plate(6, 2, 1.5)
    path(scene, [t], 7.5, 0)
    assert abs(bottom(t) - 0.3) < 1e-4 and not changed(scene, t)
    slab("Hump", 8, -10, 9, 10, 0.8)
    assert changed(scene, t)


# --------------------------------------------------------------------------- faults: an error in the release

def _release_with_an_error(scene, objs, mod, name, monkeypatch, real=None):
    """The operator's own way: ``_put_down`` meets an error, ``_failed`` says "... is back where it was"."""
    said = []
    d = D.Drag(scene, objs, real=real)
    d.put(20, 5)
    hold = types.SimpleNamespace(drag=d, what="It", ties="", close=lambda: None)
    op = types.SimpleNamespace(hold=hold, report=lambda _k, t: said.append(t), _end=lambda _c, r: r)

    def broken(*_a, **_k):
        raise ValueError("broken on purpose")
    with monkeypatch.context() as m:
        m.setattr(mod, name, broken)
        try:
            O.FRESING_OT_ground_drag._put_down(op, bpy.context)
        except ValueError as exc:
            assert O.FRESING_OT_ground_drag._failed(op, bpy.context, exc) == {"CANCELLED"}
    assert "back where it was" in said[-1]


@pytest.mark.parametrize("what,mod,name", [("whole", D, "keep"), ("sub", D, "keep"), ("sub", place, "_rederive")])
def test_an_error_in_the_release_puts_everything_back(what, mod, name, monkeypatch):
    """Shown as an outline (every big, built or cabled machine and every subassembly) nothing is put back: the machine stays
    at the new place, its CAD places rewritten, CANCELLED = no undo step – and the message says it is back."""
    scene, root = crane()
    slab("Floor", -60, -60, 60, 60, 0.0)
    boom = named(scene, "BOOM.ASM")
    logic.set_locked(boom, False, logic.cached_tree(scene))
    before = places(scene)
    cad = {o.name: list(o[build.PROP_CAD_BASIS]) for o in scene.objects if build.PROP_CAD_BASIS in o}
    _release_with_an_error(scene, [root] if what == "whole" else [boom], mod, name, monkeypatch, real=False)
    after = places(scene)
    off = [k for k in before if "FR " not in k and np.abs(before[k] - after[k]).max() > 1e-3]
    cad2 = [k for k in cad if np.abs(np.array(cad[k]) - np.array(list(scene.objects[k][build.PROP_CAD_BASIS]))).max() > 1e-4]
    assert (off, cad2) == ([], [])


# ------------------------------------------------------------------------- faults: typed numbers, broken data

def _keys(scene, ob, moved, seq):
    h = O.Hold(bpy.context, types.SimpleNamespace(mouse_x=0, mouse_y=0), [ob], None, False)
    h.region = types.SimpleNamespace(tag_redraw=lambda: None)
    h._radius = lambda: 0.3
    try:
        h.moved, h.at = True, moved
        h.drag.put(*moved)
        for k in seq:
            kind, uni = (k, k.lower()) if k in "RHL" else ("X", k)
            h.key(bpy.context, kind, uni, types.SimpleNamespace(shift=False))
        return h.drag.x - h.drag.x0, h.drag.y - h.drag.y0, h.turned, h.drag.offset
    finally:
        h.close()


@pytest.mark.parametrize("seq,want", [("6R90", (0, 6, 90, 0)), ("6H0.2", (0, 6, 0, 0.2))])
def test_a_typed_distance_stays_when_a_turn_or_a_height_is_typed_after_it(seq, want):
    """"6" then R: the 6 m are dropped, it jumps back under the mouse (3 m)."""
    scene, _ = fresh(None)
    slab("Floor", -90, -90, 90, 90, 0.0)
    got = _keys(scene, plate(4, 2), (0.0, 3.0), seq)
    assert got == pytest.approx(want, abs=1e-6), got


@pytest.mark.parametrize("seq,want", [("6", (0, 6, 0, 0)), ("1,5", (0, 1.5, 0, 0)), ("6;2", (6, 2, 0, 0)), ("-", (0, 3, 0, 0)),
                                      ("-2", (0, -2, 0, 0)), ("R90", (0, 3, 90, 0)), ("R-90", (0, 3, -90, 0)),
                                      ("H0,2", (0, 3, 0, 0.2)), ("H-0.2", (0, 3, 0, -0.2)), ("6;-2", (6, -2, 0, 0))])
def test_typed_numbers(seq, want):
    scene, _ = fresh(None)
    slab("Floor", -90, -90, 90, 90, 0.0)
    assert _keys(scene, plate(4, 2), (0.0, 3.0), seq) == pytest.approx(want, abs=1e-6)


@pytest.mark.parametrize("raw", ['{"at":[[1,2,3]],"m":[1,2]}', '{"lean":"x","up":[0,0,1]}', '{"up":[0,1],"lean":3}',
                                 '{"off":"abc"}', '{"off":NaN}', '{"on":5,"at":[[0,0,0]],"m":'
                                 '[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]}'])
def test_stored_data_of_the_wrong_kind_is_as_none(raw):
    """Valid JSON, wrong inside: the thing can never be dragged again ("could not convert string to float"), and a NaN height
    puts it at (nan, nan, nan)."""
    scene, _ = fresh(None)
    slab("Floor", -60, -60, 60, 60, 0.0)
    t = plate(2, 2)
    t[D.KEY] = raw
    assert not changed(scene, t)
    path(scene, [t], 5, 5)
    assert abs(bottom(t)) < 1e-4 and math.isfinite(t.location.x)


# ============================================================================ what held (kept, quick)

@pytest.mark.parametrize("scale", [(-1, 1, 1), (2, 1, .5), (1, 1, -1)])
def test_scaled_and_mirrored_props(scale):
    scene, _ = fresh(None)
    f, r = slab("Floor", -40, -40, 0, 40, 0.3), slab("Ramp", 0, -20, 40, 20, 0.3, slope=0.1)
    t = boxes("T", [(-1, -1, 0, 1, 1, .5), (-1, -1, 0, -.8, 1, 1.5)])
    t.scale, t.location = scale, (-10, 0, .3)
    bpy.context.view_layer.update()
    det = t.matrix_world.determinant()
    path(scene, [t], 10, 0, 30, mode=G.FOLLOW)
    assert abs(sinks(t, [r], 50)) < 1e-3
    path(scene, [t], -10, 0, mode=G.UPRIGHT)
    assert abs(sinks(t, [f], 50)) < 1e-3 and abs(t.matrix_world.determinant() - det) < 1e-4


def test_a_posed_crane_keeps_its_joints_and_every_part_its_place():
    scene, root = crane()
    slab("Floor", -60, -60, 0, 60, 0.0)
    slab("Ramp", 0, -60, 60, 60, 0.0, slope=0.1)
    joints.set_value(scene.fresing.joints[0], 0.3)
    joints.set_value(scene.fresing.joints[1], 0.1)
    bpy.context.view_layer.update()
    parts = [o.name for o in logic.cached_tree(scene).descendants(root)]
    a, inv = places(scene), np.linalg.inv(np.array(root.matrix_world))
    path(scene, [root], 30, 5, 30, mode=G.FOLLOW)
    b, inv2 = places(scene), np.linalg.inv(np.array(root.matrix_world))
    assert max(np.abs(inv @ a[n] - inv2 @ b[n]).max() for n in parts) < 1e-4
    assert [round(joints.get_value(j), 6) for j in list(scene.fresing.joints)[:2]] == [0.3, 0.1]
    # turned by Place while it leans, then upright on the flat floor; and back where it was imported
    place.move(scene, [root], Matrix.Rotation(math.radians(37), 4, "Z"))
    path(scene, [root], -30, 0, mode=G.UPRIGHT)
    assert leans(root) < 0.01 and abs(lowest(scene, root)) < 1e-3
    place.back_to_cad(scene, [root])
    assert max(np.abs(a[n] - places(scene)[n]).max() for n in parts) < 1e-4


def test_a_subassembly_with_a_posed_joint():
    scene, root = crane()
    slab("Floor", -60, -60, 60, 60, 0.0)
    slab("Table", 8, -20, 40, 20, 1.0)
    joints.set_value(scene.fresing.joints[0], 0.3)
    bpy.context.view_layer.update()
    boom = named(scene, "BOOM.ASM")
    logic.set_locked(boom, False, logic.cached_tree(scene))
    a = places(scene)
    d = path(scene, [boom], 20, 5)
    b = places(scene)
    assert np.abs(b["BOOM.ASM"] @ np.linalg.inv(a["BOOM.ASM"]) - np.array(d.thing.delta(d.stand))).max() < 1e-5
    assert abs(joints.get_value(scene.fresing.joints[0]) - 0.3) < 1e-6
    joints.set_value(scene.fresing.joints[0], 0.0)
    joints.set_value(scene.fresing.joints[0], 0.3)
    assert np.abs(places(scene)["BOOM.ASM"] - b["BOOM.ASM"]).max() < 1e-5
    place.back_to_cad(scene, [boom])
    c = places(scene)
    assert max(np.abs(a[k] - c[k]).max() for k in a if "FR " not in k) < 1e-4


def test_undo_and_redo():
    scene, root = fresh()
    slab("Ramp", -10, -60, 60, 60, 0.0, slope=0.1)
    bpy.ops.ed.undo_push(message="a")
    want = [root.matrix_world.copy()]
    for x, m in ((20, G.FOLLOW), (40, G.UPRIGHT)):
        path(scene, [root], x, 0, mode=m)
        want.append(root.matrix_world.copy())
        bpy.ops.ed.undo_push(message="b")
    for op, k in ((bpy.ops.ed.undo, 1), (bpy.ops.ed.undo, 0), (bpy.ops.ed.redo, 1)):
        op()
        scene = bpy.context.scene
        root = build.model_roots(scene)[0]
        bpy.context.view_layer.update()
        assert np.abs(np.array(root.matrix_world) - np.array(want[k])).max() < 1e-6
        assert D.stored(root).get("mode") == (G.FOLLOW if k else None)


def test_a_new_revision_of_a_leaning_crane():
    scene, root = crane()
    slab("Floor", -60, -60, 0, 60, 0.0)
    slab("Ramp", 0, -60, 60, 60, 0.0, slope=0.1)
    path(scene, [root], 30, 0, 40, mode=G.FOLLOW)
    m = np.array(root.matrix_world)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    root = build.model_roots(scene)[0]
    bpy.context.view_layer.update()
    assert np.abs(np.array(root.matrix_world) - m).max() < 1e-5 and not changed(scene, root)
    path(scene, [root], -30, 0, mode=G.UPRIGHT)
    assert leans(root) < 0.01 and abs(lowest(scene, root)) < 1e-3


@pytest.mark.parametrize("seed", (0, 1, 2, 3, 51, 119))
def test_heaps_of_blocks(seed):
    """Random blocks up to 0.8 m, a plate / two skids, both ways (at first up to 3.7 mm in; after the closer look round every
    spot that touches the worst of 120 seeds is 0.7 mm)."""
    import random
    random.seed(seed)
    scene, _ = fresh(None)
    rows = []
    for _i in range(8):
        x, y = random.uniform(6, 14), random.uniform(-4, 4)
        rows.append((x, y, -.1, x + random.uniform(.05, 2.5), y + random.uniform(.05, 2.5), random.uniform(.02, .8)))
    g = [slab("Floor", -30, -30, 30, 30, 0.0), boxes("Heap", rows, None)]
    t = boxes("T", [[(-3, -1, 0, 3, 1, .4)],
                    [(-3, -1.1, 0, 3, -.7, .6), (-3, .7, 0, 3, 1.1, .6), (-3, -1.1, .6, 3, 1.1, 1.2)]][seed % 2])
    path(scene, [t], 10, 0, random.uniform(0, 90), mode=(G.UPRIGHT, G.FOLLOW)[seed // 2 % 2])
    assert -1e-3 < sinks(t, g, 400) < 1e-3


def test_hoses_follow_a_leaning_drag():
    scene, _ = fresh("test_flex_hoses_a")
    flex.set_up_test_hoses(scene)
    root = build.model_roots(scene)[0]
    slab("Floor", -60, -60, 60, 60, 0.0, slope=0.1)
    d = path(scene, [root], 20, 5, 30, mode=G.FOLLOW, step=1e6)
    assert d.real is False and d.stand.leans > 5
    dg = bpy.context.evaluated_depsgraph_get()
    for it in scene.fresing.flex:
        ob = it.a_part
        near = min((Vector(p) - it.b_part.matrix_world.translation).length for p in
                   ((it.b_part.evaluated_get(dg).matrix_world @ Vector(c)) for c in it.b_part.bound_box))
        assert near < 5 and (ob.matrix_world.translation - root.matrix_world.translation).length < 8


def test_a_machine_far_from_the_origin():
    scene, _ = fresh(None)
    f = slab("Floor", 9900, 9960, 10100, 10040, 0.3)
    t = plate(2, 2)
    path(scene, [t], 10000.123, 10000.456, step=1e6)
    assert abs(bottom(t) - 0.3) < 2e-3 and not changed(scene, t) and f


def test_a_terrain_and_a_long_plate():
    """30 m on hills: upright within 1 mm; leaning up to 6 mm of the ground came through it at first."""
    scene, _ = fresh(None)
    maker_terrain.set_up_test(scene)
    t = maker_terrain.current(scene)
    p = plate(30, 7.5, 1.0)
    u, v = np.meshgrid(np.linspace(-15, 15, 400), np.linspace(-3.75, 3.75, 100))
    P = np.column_stack([u.ravel(), v.ravel(), 0 * u.ravel()])
    for mode in (G.UPRIGHT, G.FOLLOW):
        path(scene, [p], 20, 10, 20, mode=mode, step=5)
        M = np.array(p.matrix_world)
        W = P @ M[:3, :3].T + M[:3, 3]
        s = float((t.height(W[:, 0], W[:, 1]) - W[:, 2]).max())
        assert -0.002 < s < 0.001, (mode, s)
