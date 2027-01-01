"""Measure the joined, split cab at both stops and 23 intermediate positions.
PYTHONPATH=. python tasks/1041/d/cabs.py [cab ...]
"""
from collections import Counter
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from fresing_render.core.vehicles import cab_kit, cab_room, kit, modular, parts, spec, truck_frame as F


def mesh(ps):
    p = kit.join(ps)
    return BVHTree.FromPolygons(p.V, p.T, all_triangles=True)


def check(kind,size,hand):
    sp = spec.new("truck", design="truck_"+kind, quality="full", seed=3)
    sp = spec.change(sp, cab="sleeper" if size=="sleeper_low" else size, drive=hand, cab_set="work", cab_load="few")
    for key,value in (("in_driver_seat","low_seat"),("in_bunk_low","bed_lift"),("in_bunk_high","upper_fold")):
        try:
            candidate = spec.change(sp, **{key:value})
            if candidate["cab"] == sp["cab"] and candidate.get(key)==value:
                sp = candidate
        except ValueError:
            pass
    lay = F.FRAME.layout(sp)
    pieces = [p for p in lay.full_pieces() if p.kind in ("cab","inside","behind","rails","cooling")]
    with kit.at_level("close"):
        model = modular.joined(pieces, [], "full", True, F.BUDGET)
    doors = model.doors
    ps = model.parts
    def named(*names):
        return [p for p in ps if p.name in names]
    def mid(p):
        return (p.V.min(0)+p.V.max(0))/2
    sleeves = named("CAB SEAT CLAMP SLEEVE")
    bolts = [p for p in ps if p.name.endswith("FLOOR BOLT")]
    assert len(sleeves)==8 and len(bolts)>=8, (len(sleeves),len(bolts))
    errors = [min(np.linalg.norm((mid(a)-mid(b))[:2]) for b in bolts) for a in sleeves]
    assert max(errors)<.0001,errors
    obstacles = named("CAB BOX SILL","A POST","LATCH POST")
    seat = named("BACK ROLL","BACK SHELL","BACK INLAY","CUSHION LEFT","CUSHION RIGHT","SEAT PAN")
    lower = [p for p in ps if p.name in ("BUNK MATTRESS","MATTRESS") and mid(p)[2]<lay.room.floor+1.25+lay.drop]
    upper = [p for p in ps if p.name in ("BUNK MATTRESS","MATTRESS") and mid(p)[2]>=lay.room.floor+1.25+lay.drop]
    fixed = named("RAIL SHOE","RECOVERY FLANGE","DROPPED EXTENSION","TOW BEAM","OUTRIGGER SEAT")
    moving = named("WASHER BOTTLE","FUSE BOARD","STRIKER PLATE","QUADRANT STAY","HINGE DOUBLER","FLAP ARM","SCUTTLE POST")
    door = named("DOOR CARD","DOOR CRASH BEAM","CHECK ANCHOR","HINGE NECK","DOOR POCKET")
    assert seat and door and obstacles and fixed and moving, tuple(map(len,(seat,door,obstacles,fixed,moving)))
    pairs = Counter()
    sill = mesh(obstacles)
    chassis = mesh(fixed)
    for t in np.linspace(0,1,25):
        state = {k:t for k in doors if k.startswith(("in_driver_seat.","in_passenger_seat.","door_","in_bunk_low.","in_bunk_high.")) or k.endswith(".check")}
        chairs = mesh(parts.opened(seat,doors,state))
        leaves = mesh(parts.opened(door,doors,state))
        bay = mesh(parts.opened(moving,doors,{"hatch":t,"cab":t}))
        if bay.overlap(chassis): pairs["service / chassis"] += 1
        if leaves.overlap(sill): pairs["door / sill"] += 1
        if chairs.overlap(leaves): pairs["seat / door"] += 1
        if chairs.overlap(sill): pairs["seat / sill"] += 1
        beds = [mesh(parts.opened(group,doors,state)) for group in (lower,upper) if group]
        if len(beds)==2 and beds[0].overlap(beds[1]): pairs["bed / bed"] += 1
        if any(chairs.overlap(bed) for bed in beds): pairs["seat / bed"] += 1
    print(kind,size,hand,sp.get("in_bunk_low"),sp.get("in_bunk_high"),len(lower),len(upper),pairs,flush=True)
    return pairs


if __name__=="__main__":
    failures = 0
    for cab in cab_kit.cabs().values():
        if len(sys.argv)>1 and cab.id not in sys.argv[1:]:
            continue
        for size in cab.sizes:
            for hand in ("standard","right"):
                try:
                    failures += bool(check(cab.id,size.id,hand))
                except Exception as exc:
                    print(cab.id,size.id,hand,repr(exc),flush=True)
                    failures += 1
    assert not failures, failures
