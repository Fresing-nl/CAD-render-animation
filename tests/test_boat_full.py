"""Full, by request only, on the two 1042c designs. Angles in degrees, lengths in metres."""

SECS = 54      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import manifold3d as m3
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import boats, build_check
from fresing_render.core.boats import bake, boat_kit, ship_forms

TUG = "harbour_tug_pods"
CREW = "ctv_long_foredeck_2"


def indexed_tree(parts):
    vertices, faces, names = [], [], []
    for p in parts:
        faces.extend((p.T + len(vertices)).tolist())
        vertices.extend(p.V.tolist())
        names.extend([p.name]*len(p.T))
    assert len(faces)
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True), names


def tree(parts):
    return indexed_tree(parts)[0]


@pytest.fixture(scope="module", params=[TUG, CREW])
def vessel(request):
    name = request.param
    sp = boats.new(boats.design(name).kind, design=name)
    assert build_check.maker_level(sp, "full") == "full"
    return name, sp, bake.model(sp, "full")


def test_only_full_has_the_engine_rooms(vessel):
    name, sp, model = vessel
    bake.arrays(model.parts)
    assert sum(p.name == "ROCKER COVER" for p in model.parts) == 24
    assert {p.node for p in model.parts} <= {"body", *model.moves}
    for level, limit in zip(("close", "near", "light", "far"), (200000, 80000, 8000, 400)):
        old = bake.model(sp, level)
        print(name, level, bake.triangles(old))
        assert bake.triangles(old) <= limit
        assert not any(n.startswith("engine_hatch") for n in old.moves)
        assert not any(p.name == "ROCKER COVER" for p in old.parts)


def test_lids_clear_the_fixed_gear_and_open_into_the_hull(vessel):
    name, sp, model = vessel
    hatches = [n for n in model.moves if n.startswith("engine_hatch")]
    assert len(hatches) == (1 if name == TUG else 2)
    fixed = tree([p for p in model.parts if p.node == "body"])
    # Contact with the gasket is intended at the closed stop.
    hard = tree([p for p in model.parts if p.node == "body" and p.name != "HATCH GASKET"])
    for n in hatches:
        move = model.moves[n]
        assert move.lo == 0 and move.hi > 90
        parts = [p for p in model.parts if p.node == n]
        lid = next(p for p in parts if p.name == "HATCH OUTER SHEET")
        origin = (lid.V.max(0)+lid.V.min(0))/2 + [0, 0, .18]
        assert tree(parts).ray_cast(origin, (0, 0, -1))[3] < .20
        assert fixed.ray_cast(origin, (0, 0, -1))[3] > .75
        for f in np.linspace(0, 1, 25):
            opened = tree(build_check.posed(parts, model.moves, {n: move.hi*f}))
            assert not opened.overlap(fixed if f else hard), (n, f)
        assert opened.ray_cast(origin, (0, 0, -1))[0] is None


def test_screws_at_full_helm_and_during_the_turn(vessel):
    name, sp, model = vessel
    fixed = tree([p for p in model.parts if p.node == "body"])
    for side in "ps":
        pod = "pod_" + side
        helm, screw = (pod, pod+"_prop") if name == TUG else ("rudder_"+side, "prop_"+side)
        moving = [p for p in model.parts if p.node in (helm, screw, "tunnel_"+side)]
        travel = model.moves[helm]
        for f in np.linspace(0, 1, 25):
            state = {helm: travel.lo+f*(travel.hi-travel.lo), screw: f*360, "tunnel_"+side: -360*f}
            at = build_check.posed(moving, model.moves, state)
            blades = tree([p for p in at if p.node == screw and p.name == "PROPELLER BLADE"])
            steering = tree([p for p in at if p.node == helm and p.name not in ("LEG", "RUDDER STOCK")])
            assert not blades.overlap(steering) and not blades.overlap(fixed), (side, f)
            assert not steering.overlap(fixed), (side, f)
            if name == CREW:
                assert not tree([p for p in at if p.node == "tunnel_"+side]).overlap(fixed), (side, f)


def test_loading_in_seawater(vessel):
    """Solve immersion for each displacement. KG is an estimate, not the builder's inclining test."""
    name, sp, model = vessel
    V, T = model.hull
    solid = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert solid.status() == m3.Error.NoError and solid.volume() > 0
    lay = boats.design(name).frame.layout(sp)
    # 2312 displacement and two estimates. The crew load cases are the 26 m example.
    cases = ((440, 3.65), (491, 3.70)) if name == TUG else ((73, 2.45), (100, 2.80))
    for tonnes, kg in cases:
        lo, hi = -.8, .8
        for _ in range(13):
            rise = (lo+hi)/2
            if solid.trim_by_plane((0, 0, -1), -rise).volume()*ship_forms.RHO < tonnes:
                lo = rise
            else:
                hi = rise
        w = ship_forms.weigh(solid, lay.draught+rise, rise)
        gm = w.kb+w.bm-kg
        print(name, tonnes, "water above marks", round(rise, 3), "GM", round(gm, 3), "LCB", round(w.lcb, 3))
        assert w.weight == pytest.approx(tonnes, abs=.08)
        assert gm > .35 and lay.depth-lay.draught-rise > .45


def contacts(a, b):
    return {(a[1][i], b[1][j]) for i, j in a[0].overlap(b[0])}


def test_all_movers_together(vessel):
    """Check all moving pairs and the fixed steel at 25 steps. Report new contacts by name.
    The resting pose includes bearings and seals. Separate tests check the blades and lids
    without subtracting these contacts.
    """
    _, _, model = vessel
    check_travel(model, -62)
    if "crane_slew" in model.moves:
        check_travel(model, 62)


def check_travel(model, slew):
    fixed = indexed_tree([p for p in model.parts if p.node == "body"])
    moving = [p for p in model.parts if p.node != "body"]
    crane = boat_kit.Crane((0, 0, 0))
    rest = set()
    for i, f in enumerate(np.linspace(0, 1, 25)):
        state = {}
        for n, a in model.moves.items():
            if n.startswith(("rudder_", "pod_", "search", "mob")):
                state[n] = (1-f)*a.lo+f*a.hi
            else:
                state[n] = 360*f if a.free else f*(a.lo if a.hi == 0 else a.hi)
        # Move the boom, jib, tackle, pistons and rods together.
        state.update(crane.to(*((1-f)*np.array(crane.REST)+f*np.array(crane.WORK)), slew*f))
        groups = {}
        for p in build_check.posed(moving, model.moves, state):
            groups.setdefault(p.node, []).append(p)
        nodes = {"body": fixed}
        touched = set()
        for n in sorted(groups, reverse=True):
            current = indexed_tree(groups[n])
            for other, mesh in nodes.items():
                touched.update((n, other, x, y) for x, y in contacts(current, mesh))
            nodes[n] = current
        if not i:
            rest = touched
        assert not touched-rest, (i, touched-rest)


def test_crane_rod_engagement():
    """Measure from the generated cylinder base through the gland to the moving piston."""
    crane = boat_kit.Crane((0, 0, 0), detailed=True)
    parts, moves = crane.build()
    for i in (1, 2):
        ram, rod = f"crane_ram{i}", f"crane_rod{i}"
        axis, base = moves[rod].axis, moves[rod].at
        gland = max(((p.V-base) @ axis).max() for p in parts if p.node == ram and p.name == "CRANE RAM")
        piston = min(((p.V-base) @ axis).min() for p in parts if p.node == rod and p.name == "CRANE ROD")
        for f in np.linspace(0, 1, 25):
            travel = crane.to(-57+131*f, 123-94*f)[rod]
            assert .04 < piston+travel < gland-.04, (i, f, gland, piston+travel)


def test_towing_line_runs_from_winch_to_deck():
    sp = boats.new(boats.design(TUG).kind, design=TUG)
    model = bake.model(sp, "full")
    lines = [p for p in model.parts if p.name == "TOW ROPE"]
    drums = [p for p in model.parts if p.name == "WINCH ROPE"]
    assert len(lines) == 1
    assert tree(lines).overlap(tree(drums))
    line = lines[0].V
    lay = boats.design(TUG).frame.layout(sp)
    z = lay.depth - lay.draught + 1.30
    assert np.ptp(line[line[:, 2] < z+.1, 1]) > .8
