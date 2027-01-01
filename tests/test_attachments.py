"""The excavators' attachments (task 0908e): each on the sizes it is made for, on tracks and on legs, with and without a tiltrotator – whole hoses, the right
number of them, nothing in one another – and in a row on the ground. (``test_machine_tools.py`` goes through every tool on the first size that takes it.)"""

SECS = 399      # until a run has recorded it (task 1022)
import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import machine_frame as F, modular as M, tool_row as R
from fresing_render.core.vehicles.machine_kinds._attachments import ATTACHMENTS, FAMILIES
from machine_hits import hits, loose, solid

MACHINES = (("digger", "8", {}), ("digger", "22", {}), ("digger", "50", {}), ("walker", "14", {}), ("digger", "8", {"tilt": "rotor_two"}), ("digger", "22", {"tilt": "rotor_two", "under": "low"}), ("walker", "14", {"tilt": "rotor_two", "under": "gripper"}))
MAY = ("PIN", "BOSS", "SHAFT", "EYE", "ROTATOR", "MOTOR", "BEARING", "LINK", "PISTON", "SHACKLE")      # what turns in something else on purpose


def machine(kind, size, more, tool=None, **pose):
    sp = V.new(kind, design="machine_" + kind, size=size)
    for a, b in more.items():
        sp = V.change(sp, **{a: b})
    if tool:
        sp = V.change(sp, tool=tool)
    return V.change(sp, **pose) if pose else sp


def own_hits(lay) -> dict:
    """{names: metres} of a tool's own moving parts in one another."""
    tools = {pc.node for pc in lay.pieces() if pc.kind == "tool"}
    rams = tuple(r.id for r in lay.rig.rams if r.a[0] in tools)
    P = [(pc.node, p, p.V.min(0), p.V.max(0)) for pc in lay.pieces() if pc.kind == "tool" or pc.kind == "ram" and rams and pc.node.startswith(rams) for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts if len(p.V)]
    S, out = {}, {}
    for i, a in enumerate(P):
        for j in range(i + 1, len(P)):
            b = P[j]
            if a[0] == b[0] or (np.minimum(a[3], b[3]) - np.maximum(a[2], b[2]) < .008).any() or any(w in n for n in (a[1].name, b[1].name) for w in MAY):
                continue
            for k in (i, j):
                if k not in S:
                    S[k] = solid(P[k][1])
            c = S[i] ^ S[j]
            if c.volume() > 2e-6:
                box = np.array(c.bounding_box())
                d = min(float((box[3:] - box[:3]).min()), 3 * c.volume() / c.surface_area())
                if d > .010:
                    out[f"{a[1].name} / {b[1].name}"] = round(d, 3)
    return out


def test_every_name_of_the_families_is_a_tool_and_stands_once():
    assert len(set(ATTACHMENTS)) == len(ATTACHMENTS) >= 50 and len(FAMILIES) == 7
    assert not [t for t in ATTACHMENTS if F.module("tool", t) is None]
    for kind in ("digger", "walker"):
        sp = V.new(kind, design="machine_" + kind)
        assert {o.id for o in V.field_of(sp, "tool").options} >= set(ATTACHMENTS)


@pytest.mark.parametrize("kind,size,more", MACHINES)
def test_a_tool_goes_on_or_says_why_not_in_one_sentence(kind, size, more):
    sp, on = machine(kind, size, more), 0
    for t in ATTACHMENTS:
        why = V.why_not(sp, "tool", t)
        if why:
            assert 20 < len(why) < 260 and "\n" not in why and why[0].isupper() and "Error" not in why, (t, why)
            continue
        q = V.change(sp, tool=t)
        assert q["size"] == size and all(q.get(a) == b for a, b in more.items()), t      # nothing else of the machine was changed for it
        lay = F.FRAME.layout(q)
        assert not lay.clashes, (t, [c.text for c in lay.clashes])
        on += 1
    assert on >= 24, on


def lines_to(lay):
    return [q for q in lay.rig.lines if q.id.startswith("tool_hose")]


@pytest.mark.parametrize("tool,plain,turned", [("digging", 0, 0), ("hammer", None, 2), ("cutter_drums", 3, 2), ("mowing", 2, None), ("mulcher", 3, None), ("sorting", None, None), ("grading", 0, 0), ("ripper", 0, 0), ("ripper_vibro", None, 2)])
def test_a_tool_has_the_hoses_its_work_asks_for(tool, plain, turned):
    """Two that bring and take the oil, a thin one more for a motor's own leaks; under a tiltrotator two come out of its lower side and none hangs at the stick."""
    a = lines_to(F.FRAME.layout(machine("digger", "22", {}, tool)))
    assert plain is None or len(a) == plain, [q.id for q in a]
    assert all(q.on == "stick" for q in a)
    up = machine("digger", "22", {"tilt": "rotor_two", "under": "low"})
    if V.why_not(up, "tool", tool):
        return
    b = lines_to(F.FRAME.layout(V.change(up, tool=tool)))
    assert bool(a) == bool(b) and (turned is None or len(b) == turned) and all(q.on == "rotor" for q in b)


# one of every family on the other machines and under a tiltrotator, at rest and at both ends of all it does
SOME = [("digger", "8", {"tilt": "rotor_two", "under": "low"}, t) for t in ("cable", "tree_shear", "sweeper", "level_beam")] + \
       [("digger", "22", {"tilt": "rotor_two", "under": "gripper"}, t) for t in ("trapezoid", "grading", "forks_pins")] + \
       [("digger", "50", {}, t) for t in ("crusher", "ripper_vibro", "piler", "dredge", "pulveriser_fixed")] + \
       [("walker", "14", {}, t) for t in ("harvester", "trench_cutter", "screener", "stump_shear", "ring_clamp")] + \
       [("walker", "14", {"tilt": "rotor_two", "under": "low"}, t) for t in ("vacuum", "splitter")]


@pytest.mark.parametrize("kind,size,more,tool", SOME)
def test_nothing_is_in_anything_else_over_the_whole_way(kind, size, more, tool):
    sp = machine(kind, size, more)
    assert not V.why_not(sp, "tool", tool), V.why_not(sp, "tool", tool)
    sp = V.change(sp, tool=tool)
    lay = F.FRAME.layout(sp)
    assert not hits(lay) and not own_hits(lay) and not loose(lay), (hits(lay), own_hits(lay), loose(lay))
    for m in lay.has["tool"].moves:
        q = next((x for x in lay.rig.moves if x.id == m.id), None)
        for end in (q.lo, q.hi) if q else ():
            a = F.FRAME.layout(V.change(sp, **{"to_" + m.id: end}))
            assert not [h for h in hits(a) if h[1] > .02] and not own_hits(a), (m.id, end, hits(a), own_hits(a))


@pytest.mark.parametrize("tool", ["drill", "drill_mast"])
def test_a_drill_s_mast_stands_up_beyond_the_stick(tool):
    lay = F.FRAME.layout(machine("digger", "22", {}, tool))
    P = np.concatenate([p.V for q in lay.pieces() if q.kind == "tool" for p in M.placed(M.model_of(q, "light", False, F.BUDGET), q).parts if len(p.V)])
    assert np.ptp(P[:, 2]) > 2.5 * np.ptp(P[:, 0]) and P[:, 2].min() > 0
    other = F.FRAME.layout(machine("digger", "22", {}, tool, to_raise=10.0))      # what somebody asked for stays
    assert other.pose["raise"] == pytest.approx(10.0)


def test_a_bigger_machine_has_a_bigger_tool_not_a_stretched_one():
    for t in ("hammer", "ripper", "crusher", "grading"):
        sizes = [np.ptp(R.Alone(t, w).points(), axis=0).max() for w in (22.0, 33.0, 45.0) if not R.Alone(t, w).faults()]
        assert len(sizes) > 1 and all(b > a * 1.01 for a, b in zip(sizes, sizes[1:])), (t, sizes)
        a, b = R.Alone(t, 22.0), R.Alone(t, 45.0)
        assert not callable(a.tool.mass) or b.tool.mass(b.v) > a.tool.mass(a.v)


def test_a_row_of_tools_lies_still_on_timbers_and_free_of_each_other():
    row = R.row(("cable", "grading", "hammer", "compactor", "forks_pins", "ripper"), 22.0, timbers=.10)
    boxes = [a.box() for a in row]
    for lo, hi in boxes:
        assert lo[2] == pytest.approx(.10, abs=.02) and hi[2] < 3.2
    for (_a, hi), (lo, _b) in zip(boxes, boxes[1:]):
        assert lo[1] - hi[1] > .35                                     # a man walks through
    assert len(R.beams(row)) == 12
    for a in row:                                                     # its pins can be reached: over the ground
        assert all(p[2] > .10 for p in a.pins())


@pytest.mark.parametrize("tool,tonnes,least,most", [("digging", 22, .7, 1.4), ("cable", 22, .3, .8), ("grading", 22, .6, 1.4), ("rock_bucket", 22, .7, 1.4), ("trapezoid", 22, .4, 1.1), ("digging", 8, .12, .5), ("grab_clam", 22, .3, 1.0)])
def test_a_bucket_says_what_goes_in_it(tool, tonnes, least, most):
    from fresing_render.core import carried_marks as cm
    from fresing_render.core.vehicles.machine_tools._holds import holds
    got = []
    for q in R.Alone(tool, float(tonnes)).pieces(True):
        h = holds(q)
        if h:
            V_, T, n = [], [], 0
            for p in M.model_of(q, "near", False, F.BUDGET).parts:
                V_.append(p.V)
                T.append(np.asarray(p.T) + n)
                n += len(p.V)
            got.append(cm.container(cm.mark(h[0], **h[1]), np.concatenate(V_), np.concatenate(T)).shape.heaped)
    assert got and least < got[0] < most, got
