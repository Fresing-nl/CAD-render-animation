"""1017q witness trucks. Run with bpy on both revisions and compare the multisets by name."""
from pathlib import Path
import sys

import bpy  # noqa: F401
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import build_check
from fresing_render.core.vehicles import cab_kit, kit, modular, parts, spec, truck_frame

CASES = dict(long_round="sleeper", site="day", electric="low_entry")


def installed(ps, doors):
    """Check the assembly after the replacement slots have removed the plain interior."""
    def named(name):
        return [p for p in ps if p.name == name]

    def tree(p):
        return BVHTree.FromPolygons(p.V, p.T, all_triangles=True)

    def contacts(name, target, required):
        fixed = [tree(q) for q in named(target)]
        assert len(named(name)) == required, name
        for p in named(name):
            mesh = tree(p)
            assert any(mesh.overlap(q) for q in fixed), (name, target)

    contacts("CAB SEAT CLAMP SLEEVE", "CAB SEAT CROSSMEMBER", 8)
    contacts("HANGER TOE", "OUTRIGGER TOE PLATE", 4)
    contacts("OUTRIGGER TOE PLATE", "STEP OUTRIGGER", 4)
    contacts("STEP OUTRIGGER", "OUTRIGGER SEAT", 8)
    for seat in named("OUTRIGGER SEAT"):
        assert any(tree(seat).overlap(tree(q)) for q in named("CHASSIS RAIL")+named("DROPPED EXTENSION"))
    contacts("DROPPED EXTENSION", "CHASSIS RAIL", 2)
    contacts("DROPPED EXTENSION", "RECOVERY FLANGE", 2)
    contacts("VENT LID PAD", "ROOF HATCH", 2)
    contacts("VENT KEEPER", "ROOF HATCH", 1)
    if named("ROOF BAR CLIP"):
        contacts("ROOF BAR CLIP", "BERTH CLIP BRIDGE", 2)
        contacts("BERTH CLIP BRIDGE", "ROOF SIDE RAIL", 2)
    if named("BERTH WALL FLANGE"):
        contacts("BERTH WALL FLANGE", "BERTH BACKING", len(named("BERTH WALL FLANGE")))
    contacts("RECOVERY FLANGE", "RAIL SHOE" if named("RAIL SHOE") else "CHANNEL CLEAT", 2)
    contacts("SASH FOOT", "DOOR GLASS", 2*len(named("DOOR GLASS")))
    if named("CAB HINGE PIN"):
        contacts("DAMPER GUSSET", "DAMPER LUG", 4)
        contacts("DAMPER GUSSET", "CAB SPRING BEAM", 4)
        for pin in named("CAB HINGE PIN"):
            assert not any(tree(pin).overlap(tree(q)) for q in named("LEFT FLOOR RAIL")+named("RIGHT FLOOR RAIL"))

    pins = named("HINGE PIN")+named("CHECK PIN")
    assert len(pins) == 3*len(named("DOOR GLASS"))
    glass = named("DOOR GLASS")
    leaf = [tree(p) for p in ps if p.node in ("door_fl", "door_fr", "door_rl", "door_rr", "mirror_l", "mirror_r")
            and "GLASS" not in p.name]
    moving = [p for p in ps if p.name in ("HINGE KNUCKLE", "HINGE NECK", "DOOR CHECK STRAP", "CHECK DETENT",
                                          "CHECK ANCHOR", "LOCK CASE", "LATCH FORK", "DOOR CRASH BEAM")]
    fixed = [tree(p) for p in ps if p.name in ("LOCK KEEPER", "KEEPER PLATE", "PILLAR EAR", "CHECK CLEVIS",
                                               "CHECK PIN", "CHECK GUIDE", "CAB BOX SILL", "A POST", "LATCH POST")]
    for share in np.linspace(0., 1., 26):
        state = {n: share for n in doors if n.startswith("door_") or n.endswith(".check")}
        for p, q in zip(pins, parts.opened(pins, doors, state)):
            assert np.array_equal(q.V, p.V), p.name
        state.update({n: float(share > 0) for n in doors if n.endswith(".latch")})
        for p in parts.opened(moving, doors, state):
            t = tree(p)
            assert not any(t.overlap(q) for q in fixed), p.name
        for p in parts.opened(glass, doors, {q.node: share for q in glass}):
            t = tree(p)
            assert not any(t.overlap(q) for q in leaf), p.node
    print("checked installed mounts and pins", flush=True)


def measure(names):
    for cab in cab_kit.cabs().values():
        for option in cab.sizes:
            kind, size = cab.id, option.id
            if names and kind not in names:
                continue
            choice = "sleeper" if size == "sleeper_low" else size
            sp = spec.change(spec.new("truck", design="truck_"+kind, seed=3, quality="full"),
                             cab=choice, cab_set="work", cab_load="few")
            layout = truck_frame.FRAME.layout(sp)
            assert layout.one("cab") == choice
            print("starting", kind, size, flush=True)
            with kit.at_level("close"):
                pieces = modular.pieces_at(layout, "full")
                model = modular.joined(pieces, layout.axle_list(), "full", True, truck_frame.BUDGET)
            print("made", kind, size, len(model.parts), kit.triangles(model.parts), flush=True)
            if "--baseline" not in sys.argv:
                installed(model.parts, model.doors)
            for share in ([0, .5, 1] if CASES.get(kind) == size else [0]):
                state = dict.fromkeys(("door_fl", "behind_door.check", "behind_door.lift", "behind_roof.vent"), share)
                ps = parts.opened(model.parts, model.doors, state) if share else model.parts
                rows = build_check.check(ps, "full", opened=("door_fl",) if share else ())
                print("result", kind, size, share, len(rows), sorted((r.kind, tuple(sorted(r.names))) for r in rows), flush=True)


if __name__ == "__main__":
    measure([n for n in sys.argv[1:] if n != "--baseline"])
