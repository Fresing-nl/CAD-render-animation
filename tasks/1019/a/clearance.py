"""1019a local triangle checks, independent of the reserved boxes.
Run as for measure.py. Does not rely on the depth threshold of build_check.
"""
from collections import Counter
import bpy  # noqa: F401
import numpy as np
from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import kit, lines, modular as M, truck_frame as F, truck_rig as T

SOLIDS = {
    "CHASSIS RAIL", "CROSS MEMBER", "CROSS MEMBER FOOT", "FAN SHROUD",
    "FAN SHROUD RING", "FAN BLADE", "SPRING HANGER", "TORQUE ROD",
    "OIL PAN", "LEAF SPRING", "DIFFERENTIAL", "AXLE HOUSING", "TYRE",
    "AIR TANK", "PROPSHAFT", "AXLE MOTOR", "BRAKE CALIPER", "CHASSIS RAIL LIP",
    "END MEMBER", "E-MOTOR MOUNT", "FAN MOTOR ARM", "FRONT CROSS TUBE", "CROSS TUBE",
}


def check(sp):
    lay = F.FRAME.layout(sp)
    net = lines.truck(lay)
    assert not net.check(), net.check()
    parts, doors = [], {}
    with kit.at_level("close"):
        for p in lay.pieces(True):
            if p.kind not in ("engine", "gearbox", "axle", "cooling", "shafts", "rails", "wheel", "thing"):
                continue
            model = M.spun(p.module.make(p.v.at(M.level_of(p.module, "full"), True)), p)
            parts.extend(model.parts)
            doors.update(model.doors)
    spec, plan = T.running_gear(lay, {p.node for p in parts}, doors)
    obstacles = [p for p in parts if p.name in SOLIDS]
    for pose in (0, -1, 1):
        steer = .35 if pose else 0
        turns = T.drive(lay, 0., steer=steer)
        travel = [[a["travel"][int(pose>0)]*abs(pose)]*2 for a in spec["axles"]]
        m = T.pose(spec, plan, turns, travel, steer=steer)
        current = net.posed(m)
        assert not current.check(), current.check()
        solids = [build_check._Part(i,p.moved(m[p.node][:3,:3],m[p.node][:3,3]) if p.node in m else p)
                  for i,p in enumerate(obstacles)]
        hits = Counter()
        for key,line in current.lines.items():
            a = build_check._Part(-1, line.draw(6))
            for b in solids:
                if np.any(b.hi<a.lo) or np.any(a.hi<b.lo):
                    continue
                count = len(a.tree.overlap(b.tree))
                if count:
                    hits[key,b.name] += count
        print(sp["design"], sp["axles"], pose, hits, flush=True)
        yield sum(hits.values())


if __name__ == "__main__":
    loader = V.change(V.new("truck", design="truck_site"), body="flat", axles="6x4",
                      crane="loader", crane_size="m", crane_tool="winch")
    cases = [loader, V.new("truck",design="truck_long_round"),
             V.new("truck",design="truck_electric",engine="electric_axle"),
             V.new("truck",design="truck_electric",engine="electric")]
    assert not sum(sum(check(sp)) for sp in cases)
