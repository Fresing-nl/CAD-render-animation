"""Task 0858c: the five built-in cranes for ships without Blender – their files, invented SAMPLE charts per wave height, the rope against
the plate on the hook, the A-frame's tilt table, closed solids, no part drawn into another and no maker's name. The rope
is worked out here by hand, not with the app's own functions."""

from __future__ import annotations

import json
import os
import sys

import pytest

pytest.importorskip("OCP")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.dirname(os.path.abspath(__file__))]

import model_overlaps as MO  # noqa: E402
from fresing_render.core import lifting, lifting_library as LL  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.importer import packed  # noqa: E402
from fresing_render.lifting_model import classes as C, make as M  # noqa: E402

NAMES = ["SC-10", "SC-50", "SC-150", "SK-100", "AF-25"]
RATED = {"SC-10": 10.0, "SC-50": 50.0, "SC-150": 150.0, "SK-100": 100.0, "AF-25": 25.0}
DATA = os.path.join(ROOT, "fresing_render", "data", "lifting")
G = 9.80665


def load(name):
    with open(os.path.join(DATA, name, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


def rows(d):
    """{wave height: [(radius or tilt, t)]} of a crane's charts, 0 = still water."""
    if "charts" in d:
        return {c["config"].get("hs", 0.0): list(zip(c["radius"], c["capacity"])) for c in d["charts"]}
    return {c.get("hs", 0.0): list(zip(c["tilt"], c["still"])) for c in d["tilt_charts"]}


def test_five_and_apart_from_the_twelve():
    assert sorted(C.ships()) == sorted(NAMES) and not set(NAMES) & set(C.CLASSES)
    items = {it.cls: it for it in LL.list_items(None)}
    for n in NAMES:
        it = items[n]
        assert it.builtin and it.sample and it.ok and it.warnings == [] and it.notes == [], (n, it.problems, it.warnings, it.notes)
        assert load(n)["stands_on"] == "vessel"


@pytest.mark.parametrize("name", NAMES)
def test_charts_say_sample_and_fall_with_the_waves(name):
    d = load(name)
    assert d["sample"] is True and d["source"] == "invented sample – Fresing Render"
    assert all(c["sample"] is True and "SAMPLE" in c["name"] for c in d.get("charts", []))
    for c in d.get("tilt_charts", []):
        assert all(m < t for m, t in zip(c["moving"], c["still"]))                 # less while the frame tilts
    by = rows(d)
    assert 0.0 in by and 2 <= len([h for h in by if h]) <= 3
    assert max(t for _x, t in by[0.0]) == RATED[name] == d["hook_blocks"][0]["wll"]
    hs = sorted(by)
    for a, b in zip(hs, hs[1:]):
        assert [x for x, _t in by[a]] == [x for x, _t in by[b]]
        assert all(t2 < t1 for (_x, t1), (_y, t2) in zip(by[a], by[b])), (a, b)
    for h in hs:
        ts = [t for _x, t in by[h]]
        assert ts == sorted(ts, reverse=True)


@pytest.mark.parametrize("name", NAMES)
def test_winch_and_side_pull_are_filled_in(name):
    d = load(name)
    w, lim = d["winch"], d["limits"]
    assert 0 < w["accel"] <= w["speed"] * 2 and 0 < w["delay"] < 1 and 0.5 < w["speed"] < 4
    assert 1 <= lim["off_lead"] <= 10 and 1 <= lim["side_lead"] <= 10


def test_the_rope_carries_what_the_plate_says():
    """The rule of task 0833e, summed fall by fall: each sheave takes 2 %."""
    for n in NAMES:
        d = load(n)
        hb, rv, pull = d["hook_blocks"][0], d["reeving"], d["limits"]["max_line_pull"]
        k = hb["falls"] // rv.get("ropes", 1)
        can = rv.get("ropes", 1) * sum(pull * 0.98 ** i for i in range(1, k + 1))
        assert hb["wll"] <= can <= 1.12 * hb["wll"], (n, can)
        assert 0.86 * rv["rope_d"] ** 2 / G / pull >= 4.5, n
        r = lifting.hoist_line_pull(lifting.kg(hb["wll"]), hb["falls"], lifting.kg(pull), k=rv["k"], ropes=rv.get("ropes", 1))
        assert r.status in (lifting.OK, lifting.AMBER)


@pytest.mark.parametrize("name", NAMES[:4])
def test_the_hook_at_every_pose(name):
    """Radius and height at every named pose: the slew changes neither, a metre of rope lowers the hook a metre."""
    c, L = C.find(name), C.layout(C.find(name))
    p = L.pts
    for pose in L.poses:
        v = pose["values"]
        r, z = C.hook_radius_height(L, {**v, "Slew": 0.0})
        r2, z2 = C.hook_radius_height(L, {**v, "Slew": 77.0})
        assert (r2, z2) == (pytest.approx(r, abs=1e-6), pytest.approx(z, abs=1e-6))
        z3 = C.hook_radius_height(L, {**v, "Slew": 0.0, "Hoist": v.get("Hoist", 0.0) + 1000.0})[1]
        assert z - z3 == pytest.approx(1.0, abs=1e-6)
    assert p and c.max_cap == RATED[name]


@pytest.mark.parametrize("name", NAMES)
def test_every_part_is_a_closed_solid(name):
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_SHELL, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    root, _L = M.model(name)
    seen, bad = set(), []
    for x, *_ in g.walk(root):
        if not isinstance(x, g.Part) or id(x.shape) in seen:
            continue
        seen.add(id(x.shape))
        n, e = 0, TopExp_Explorer(x.shape, TopAbs_SOLID)
        while e.More():
            n += 1
            e.Next()
        s = TopExp_Explorer(x.shape, TopAbs_SHELL)
        while s.More():
            if not BRep_Tool.IsClosed_s(TopoDS.Shell(s.Current())):
                bad.append((x.name, "open"))
            s.Next()
        m = GProp_GProps()
        BRepGProp.VolumeProperties_s(x.shape, m)
        if not n or m.Mass() <= 0 or not BRepCheck_Analyzer(x.shape).IsValid():
            bad.append((x.name, n, m.Mass()))
    assert bad == [] and len(seen) > 40


@pytest.mark.parametrize("name", NAMES)
def test_no_parts_drawn_into_each_other(name):
    assert MO.crane(name) == []


@pytest.mark.parametrize("name", NAMES)
def test_what_a_close_picture_needs(name):
    root, _L = M.model(name)
    have = {x.name for x, *_ in g.walk(root) if isinstance(x, g.Part)}
    want = ["HOIST WINCH DRUM", "HEAD SHEAVE", "CYLINDER ROD", "HOSE", "BOLT", "LAMP", "HOOK LATCH"]
    want += ["LADDER"] if name == "AF-25" else ["LADDER", "PLATFORM", "HANDRAIL", "CRANE CAB", "BOOM REST", "PEDESTAL"]
    assert [w for w in want if not any(w in n for n in have)] == []


def test_no_makers_name():
    from test_lifting_cranes import MAKERS
    for n in NAMES:
        t = packed.read_bytes(os.path.join(DATA, n, n + ".step")).decode("utf-8", "replace").lower() + json.dumps(load(n)).lower()
        assert [m for m in MAKERS + ("macgregor", "nov ", "heila", "triplex", "dreggen", "effer") if m in t] == []


def test_a_frame_reaches_out_over_the_stern():
    """The hook goes along a circle round the hinge line (x 0): from inboard to more than 5 m astern."""
    L = C.layout(C.find("AF-25"))
    at = {t: C.hook_point(L, {"Tilt": t}) for t in (-20.0, 0.0, 45.0)}
    assert at[-20.0][0] < 0 < at[0.0][0] and at[45.0][0] > 5000.0
    assert at[-20.0][1] == pytest.approx(at[45.0][1], abs=1e-6)
