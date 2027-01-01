"""Frame ends of the cab irons. Positions relative to the rail tops, in metres."""
import numpy as np

from ..kit import tube
from ..modular import Fact
from . import _steel as S
from ._steel import rbox


def datums(lay):
    """Use the same recesses as cab_behind.steps and impact. Keep the cab's
    lower edge separate from the frame height on a raised cab.
    """
    from ..cab_room import places
    if lay.previous:
        return ()
    slots = places(lay.room)
    dz = lay.drop - lay.frame_z
    points = []
    step = slots.get("behind_steps")
    if step:
        x, y, z = step.at
        q = step.says
        back = -step.wide+.061 if q["open_steps"] else -max(d for _, d, _ in q["treads"])-.014
        half = step.deep/2 - (.099 if q["open_steps"] else .052)
        top = max(h for _, h in q["outline"])
        points.extend(("step", x+dx, y+back-.052, dz+z+top-.056) for dx in (-half, half))
    beam = slots.get("behind_bumper")
    if beam:
        x, _, z = beam.at
        if beam.high < .24:
            points.append(("beam", x-.132, .312, z+dz+beam.high/2))
        else:
            h = min(.224, beam.high*.29)
            x += float(np.interp(.425, *zip(*beam.says["front"])))
            inset = .216 if beam.says["intake_low"] < h+.04 else .168
            points.append(("beam", x-inset-.106, .425, z+dz+h))
    # Front spring centres, less 20 mm. See the suspension calls in cabs/.
    front = {"town": .74, "long_square": .88, "site": .86, "long_round": .92,
             "electric": 1.30 if lay.room.size == "low" else .80}.get(lay.room.kind)
    if front:
        points.append(("ram", front-.42, .495, -.20))
    if lay.tractor:
        points.append(("rack", lay.fifth_x+lay.gap+.002, 0., .092))
    return tuple(points)


FACTS = {"cab_irons": Fact("seats of the steps, bumper shoes and tilt cylinder", datums, ()),
         "power_source": Fact("medium at the frame manifold", lambda lay: lay.drive.engine.sort, "diesel")}


def irons(b):
    front = b.v.front
    for part, x, y, z in b.v._got.get("cab_irons", ()):
        for s in (-1, 1):
            if part == "rack":
                # Both posts of the trailer coupling panel sit forward of
                # the tread plate. Span both rail tops with a folded channel.
                if s == 1:
                    b.add(rbox("PANEL BEARER", "chassis", (.072,.842,.043), (x,0,.0215), .004, 1))
                foot = -.32 if s < 0 else .24
                b.add(rbox("PANEL PLINTH", "chassis", (.060,.080,.049), (x,foot,.0675), .004, 1),
                      S.bolts("PANEL BOLT", "steel", [(x+dx,s*.383,.043) for dx in (-.021,.021)],
                              (0,0,1), .016,.010))
                continue
            if part == "ram":
                if s < 0:
                    b.add(rbox("RAM BASE", "castiron", (.154, .016, .141), (x, -.433, z+.028), .006, 1),
                          S.bolts("RAM BOLT", "steel", S.pattern(x, z+.028, .110, .090, -.441), (0,-1,0), .021, .014),
                          tube("TILT CYLINDER PIN", "steel", [(x,-.44,z), (x,-.555,z)], .016, 10))
                    for dx in (-.042, .042):
                        b.add(rbox("RAM CLEVIS", "castiron", (.070, .016, .068), (x,-.495+dx,z), .006, 1))
                continue
            fx = min(front-.082, x) if part == "step" else front-.112
            h = max(-.196, min(-.074, z))
            a, end = (fx, s*.435, h), (x, s*y, z)
            b.add(rbox("OUTRIGGER FOOT", "chassis", (.15,.010,.135), (fx,s*.430,h), .008, 1),
                  S.bolts("OUTRIGGER BOLT", "steel", S.pattern(fx,h,.105,.094,s*.435), (0,s,0), .020,.013))
            if part == "step":
                b.add(tube("STEP OUTRIGGER", "chassis", [a,end], .030, 8),
                      rbox("STEP CLEAT", "steel", (.060,.008,.062), (x,s*(y-.004),z), .004, 1))
            else:
                b.add(tube("BUMPER IRON", "chassis", [a,end], .046, 8),
                      rbox("BUMPER IRON PLATE", "steel", (.012,.108,.096), (x-.006,s*y,z), .004, 1),
                      S.bolts("SHOE BOLT", "steel", [(x-.012,s*y+dy,z+dh) for dy in (-.04,.04)
                              for dh in (-.034,.034)], (-1,0,0), .016,.010))
