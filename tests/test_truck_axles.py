"""Driven axles, springs and axle sets of a truck (task 0896b): what goes together, how high it stands, and that nothing comes off when an axle moves."""

SECS = 111      # until a run has recorded it (task 1022)
import os
import sys

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import build, joints, vehicle_rig, vehicles as B
from fresing_render.core import vehicle_rig as VR, vehicles as V
from fresing_render.core.vehicles import modular, truck_frame as F, truck_rig
from fresing_render.core.vehicles.chassis import springs as SP

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import truck_axles_sheet as T  # noqa: E402

REAR, FRONT = [o[0] for o in F.SPRINGS], [o[0] for o in F.SPRINGS_FRONT]
DRIVEN = {"4x4": 2, "6x6": 3, "8x6": 3, "8x8": 4, "10x8": 4, "8x4": 2, "8x4_pusher": 2}


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy.context.scene
    fresing_render.unregister()


def lay(**k):
    return T.layout(T.truck(**k))


def axles(sp, level="near"):
    return [(p, modular.model_of(p, level, True, F.BUDGET)) for p in T.layout(sp).pieces() if p.kind == "axle"]


def names(m):
    return {q.name for q in m.parts}


def test_each_set_has_its_driven_axles():
    for a, n in DRIVEN.items():
        sp = T.truck(axles=a)
        got = axles(sp)
        assert sum("AXLE HOUSING" in names(m) for _p, m in got) == n, a
    assert ["AXLE HOUSING" in names(m) for _p, m in axles(T.truck(axles="8x6"))] == [False, True, True, True]


def test_the_transfer_box_and_the_front_shaft_come_with_a_driven_front_axle():
    for a, box in (("4x2", 0), ("4x4", 1), ("6x6", 1), ("8x6", 1), ("8x8", 1)):
        pieces = T.layout(T.truck(axles=a)).pieces()
        made = [modular.model_of(p, "near", True, F.BUDGET) for p in pieces if p.kind in ("gearbox", "shafts", "axle")]
        assert sum("TRANSFER BOX" in names(m) for m in made) == box, a


def test_hub_reduction_has_the_small_housing_and_stands_freer():
    """The large crown wheel is gone from the middle: the housing is smaller and more road is free under it."""
    one, hub = (T.truck(axles="4x2", final_drive=f) for f in ("single", "hub"))
    a, b = (next(q for q in axles(s)[1][1].parts if q.name == "AXLE HOUSING") for s in (one, hub))
    high = [np.ptp(q.V[abs(q.V[:, 1]) < .1][:, 2]) for q in (a, b)]
    assert high[1] < high[0] - .08
    clear = [T.layout(s).axle_facts()[1]["clear"] for s in (one, hub)]
    assert clear[1] > clear[0] + .02 and clear[0] > .20
    assert T.layout(hub).axle_facts()[1]["hub"] == "planets" and T.layout(one).axle_facts()[1]["hub"] == ""
    assert T.layout(hub).more() > T.layout(one).more()


def test_a_driven_front_axle_lifts_the_frame():
    assert lay(axles="4x4").frame_z >= lay(axles="4x2").frame_z + .07
    assert lay(axles="4x2", front_drive="hydraulic").frame_z == lay(axles="4x2").frame_z        # oil motors: the frame stays where it is


@pytest.mark.parametrize("kind", ["steel", "leaves", "air", "air_two", "hydraulic"])
def test_a_load_bends_leaves_and_leaves_bellows_level(kind):
    empty, full = (lay(axles="4x2", springs=kind, **k) for k in ({}, {"load": 9.0}))
    sinks = empty.frame_z - full.frame_z
    assert (sinks > .02) == (kind in ("steel", "leaves")) and sinks < .08
    if kind in ("steel", "leaves"):                                   # a loaded leaf lies flatter
        dip = [np.ptp(np.concatenate([q.V for q in axles(T.truck(axles="4x2", springs=kind, **k))[1][1].parts if q.name == "LEAF SPRING"])[:, 2]) for k in ({}, {"load": 9.0})]
        assert dip[1] < dip[0] - .01
    assert full.axle_facts()[1]["travel"][1] <= empty.axle_facts()[1]["travel"][1]


@pytest.mark.parametrize("own,word", [
    ({"axles": "4x2", "springs": "rubber"}, "walking beam"), ({"axles": "4x4", "springs_front": "independent"}, "Independent front wheels"), ({"axles": "8x4", "springs_front": "independent"}, "one front axle"),
    ({"axles": "4x2", "springs_front": "independent", "front_drive": "hydraulic"}, "Oil motors"), ({"axles": "4x2", "final_drive": "electric"}, "batteries"),
    ({"axles": "4x4", "left": ["traction"], "final_drive": "electric"}, "no electric drive"), ({"axles": "4x2", "locks": "all"}, "no driven front axle")])
def test_what_does_not_go_together_is_said(own, word):
    sp = T.truck(axles=own["axles"])
    sp = {**sp, **{k: v for k, v in own.items() if k != "left"}}
    if "left" in own:
        sp["left"] = V.change(sp, left=own["left"])["left"]
    said = V.problems(sp)
    assert any(word.lower() in str(getattr(t, "text", t)).lower() for t in said), said


def test_a_choice_the_user_made_gives_way_to_nothing_unsaid():
    """Two axles on one pack: rubber blocks go there, and the choice stays when it fits."""
    sp = V.change(T.truck(axles="6x4"), springs="rubber")
    assert V.problems(sp) == [] and V.value(sp, "springs") == "rubber" and V.read(V.write(sp)) == sp


def test_an_8x4_with_a_fifth_wheel():
    for a in ("8x4", "8x4_pusher"):
        sp = T.truck(axles=a, body="tractor")
        assert V.problems(sp) == [] and T.layout(sp).tractor
        got = truck_rig.plate(sp, {p.prefix + "plate": "u" for p in T.layout(sp).pieces()})
        assert got["parts"] == ["u"] and .9 < got["at"][2] < 1.4 and got["at"][0] < -2


# --------------------------------------------------------------------------------------------- on the rig
KINDS = [{"axles": "4x2", "springs": k} for k in REAR if k != "rubber"] + [{"axles": "6x4", "springs": k} for k in REAR] + [{"axles": "4x2", "springs_front": k} for k in FRONT if k not in ("auto", "independent")]
KINDS += [{"axles": "8x8"}, {"axles": "10x8", "springs": "leaves"}, {"axles": "8x6"}, {"axles": "4x4", "springs": "steel"}]


def text_of(sp):
    """The rig's text of a truck, every node its own part."""
    nodes = {q.node for p in T.layout(sp).pieces() if p.kind == "axle" for q in modular.placed(modular.model_of(p, "near", True, F.BUDGET), p).parts}
    return truck_rig.suspension(sp, {n: n for n in nodes})


@pytest.mark.parametrize("own", KINDS, ids=lambda k: "-".join(k.values()))
def test_what_hangs_on_an_axle_keeps_hold_of_it(own):
    """Both ends stay together, both wheels up, both down, crossed: the end of each arm, leaf and rod is as high as the axle's place it is bolted to."""
    sp = T.truck(**own)
    axle = text_of(sp)
    spec = {"axles": []}
    for a, x in zip(axle, T.layout(sp).xs):
        half = .5 * 2.05
        one = {"sides": {s: {"wheel": {"at": [x[0], half * w, .5], "r": .5, "w": .3, "parts": ["w"]}} for s, w in (("L", 1), ("R", -1))}}
        truck_rig.onto(one, a)
        spec["axles"].append(one)
    plan, seen = VR.plan(spec), 0
    for left, right in ((.08, .08), (-.08, -.08), (.07, -.07)):
        values = {VR.key(i, s, "travel"): (v if i % 2 == 0 else -v) for i, a in enumerate(spec["axles"]) for s, v in (("L", left), ("R", right))}
        at = VR.place(plan, values)
        for i, a in enumerate(spec["axles"]):
            for n, h in enumerate(a["beam"].get("hung") or []):
                q = np.r_[h["to"], 1.0]
                d = (at[VR.key(i, "", f"hung{n + 1}")] @ q - at[VR.key(i, "", "axle")] @ q)[:3]
                assert abs(d[2]) < .012 and np.linalg.norm(d) < .05, (own, i, h["name"], d)
                if h.get("on") is not None:                           # … and a shaft between two axles begins at the first one
                    p = np.r_[h["at"], 1.0]
                    e = (at[VR.key(i, "", f"hung{n + 1}")] @ p - at[VR.key(h["on"], "", "axle")] @ p)[:3]
                    assert np.linalg.norm(e) < .03, (own, h["name"], e)
                seen += 1
    assert seen >= 9


def test_blender_puts_them_where_the_plan_says(scene):
    """The joints in Blender give the same places as the plan: a leaf, the stabiliser's ends, the propeller shaft, crossed axles."""
    root = B.add(scene, T.truck(axles="6x4", springs="leaves", final_drive="hub", body="tractor"), parts=True)
    text = B.rig(root)
    assert VR.problems(text) == [] and text["plate"]["parts"]
    rig = vehicle_rig.set_up(scene, root, text)
    js = vehicle_rig.joints_of(scene, rig)
    of = {o[build.PROP_UID]: o for o in root.children_recursive if build.PROP_UID in o}
    bpy.context.view_layer.update()
    rest = {u: np.linalg.inv(np.array(o.matrix_world)) for u, o in of.items()}
    values = {f"{i + 1}{s}.travel": v for i in range(3) for s, v in (("L", .06 * (-1) ** i), ("R", -.04 * (-1) ** i))} | {"plate": .12}
    for k, v in values.items():
        joints.set_value(js[k], v)
    bpy.context.view_layer.update()
    plan = VR.plan(text)
    at, n = VR.place(plan, values), 0
    for p in plan:
        if ".hung" not in p.key and p.key != "plate":
            continue
        for u in p.parts:
            q = np.r_[p.at + [.3, .1, 0], 1.0]
            got = np.array(of[u].matrix_world) @ rest[u] @ q
            assert np.allclose(got[:3], (at[p.key] @ q)[:3], atol=2e-3), p.name
            n += 1
    assert n >= 12
    assert not [t for t in VR.check(text) if t.bad]


def test_independent_front_wheels_go_by_themselves(scene):
    root = B.add(scene, T.truck(axles="4x2", springs_front="independent"), parts=True)
    text = B.rig(root)
    assert VR.problems(text) == [] and [a["suspension"] for a in text["axles"]] == ["DOUBLE_WISHBONE", "RIGID"] and text["rack"]["parts"]
    rig = vehicle_rig.set_up(scene, root, text)
    js = vehicle_rig.joints_of(scene, rig)
    of = {o[B.PART]: o for o in B._own_objects(root) if B.PART in o}
    z = lambda n: float((np.array(of[n].matrix_world) @ np.r_[0, 0, 0, 1.0])[2])        # noqa: E731
    bpy.context.view_layer.update()
    was = {n: np.array(of[n].matrix_world) for n in of}
    joints.set_value(js["1L.travel"], .06)
    bpy.context.view_layer.update()
    moved = {n for n in of if not np.allclose(np.array(of[n].matrix_world), was[n], atol=1e-4)}
    assert "axle1.knuckle.L" in moved and any("arm" in n and n.endswith(".L") for n in moved) and not [n for n in moved if n.endswith(".R")]


def test_a_leaf_is_left_out_of_the_clash_check_and_a_rod_is_not():
    sp = T.truck(axles="4x2", springs="steel")
    a = text_of(sp)[1]
    one = {"sides": {s: {"wheel": {"at": [-4, w, .5], "r": .5, "w": .3, "parts": ["w"]}} for s, w in (("L", 1), ("R", -1))}}
    truck_rig.onto(one, a)
    out = VR.springs({"axles": [one]})
    assert any("leaf_front" in p for p in out) and not any("steady" in p for p in out)


def test_the_rigs_form_says_what_is_missing():
    side = {s: {"wheel": {"at": [0, w, .5], "r": .5, "w": .3, "parts": ["w" + s]}} for s, w in (("L", 1), ("R", -1))}
    good = {"format": VR.FORMAT, "axles": [{"suspension": "RIGID", "sides": side, "beam": {"parts": ["b"], "hung": [{"parts": ["a"], "at": [1, .4, .6], "to": [0, .4, .5]}]}}]}
    was = VR.problems(good)
    bad = {"format": VR.FORMAT, "axles": [{**good["axles"][0], "beam": {"parts": ["b"], "hung": [{"parts": ["a"], "at": [1, .4]}]}}]}
    assert not any("hung" in t for t in was) and any("hung" in t for t in VR.problems(bad))


def test_every_kind_keeps_to_the_triangles():
    for own in ({"axles": "4x2", "springs": k} for k in REAR if k != "rubber"):
        for level, most in (("close", 25000), ("near", 3300)):
            for p, m in axles(T.truck(**own), level):
                assert sum(len(q.T) for q in m.parts) <= most, (own, level)


def test_the_page_shows_every_option():
    named = " ".join(T.P)
    for k in REAR:
        assert f"rear_{k}" in named, k
    for k in FRONT:
        assert k == "auto" or f"front_{k}" in named, k
    assert {f"set_{a}" for a in ("4x4", "6x6", "8x6", "8x8", "10x8", "8x4_pusher")} <= set(T.P) and SP.KINDS
