"""Full cab suspension. The side cheeks tip with the floor, the cradle rides
on the four springs. All stations in metres relative to the front axle.
"""
import numpy as np

from .. import cab_kit as K
from ..kit import SIDE, circle, plate, rbox, rect, revolve, tube


def bush(name, at, radius, bore, half, mat="steel"):
    return revolve(name, mat, [(bore, -half), (radius, -half), (radius, half), (bore, half)],
                   20, "y", closed=True).moved(t=at)


def pin(name, at, radius, half):
    return tube(name, "zinc", [np.add(at, (0, t, 0)) for t in (-half, half)], radius, 16)


def fork(parts, name, at, width, reach):
    """Two cheeks about the eye, with a retained transverse pin."""
    x, y, z = at
    for s in (-1, 1):
        a, b = sorted((y + s * width, y + s * (width + .012)))
        outline = rect(x - .041, z - reach, x + .041, z + .037, .016, 4)
        parts.append(plate(name, "castiron", outline, SIDE, a, b, holes=[circle(x, z, .0145, 16)]))
        parts.append(bush(name + " COLLAR", (x, y + s * (width + .015), z), .022, .014, .003))
    parts.append(pin(name.removesuffix(" FOOT") + " PIN", at, .014, width + .021))


def ram(k, a, b):
    # Two equal strokes. The rod and intermediate sleeve retain their length.
    L = np.linalg.norm(b - a)
    rest = np.linalg.norm(np.subtract(k.b, k.a))
    stroke = L - rest
    # The internal shoulders just touch at full tilt. Piston collars
    # run in the wide bores, journals in the narrow ends of the sleeves.
    first, second = .067+k.stroke/2, .102+k.stroke/2
    out = []
    profiles = [
        ("", "chassis", 0., [(.030, .022), (.035, .022), (.035, rest-.123),
                              (.028, rest-.123), (.028, first), (.030, first)]),
        (" GLAND", "steel", 0., [(.028, rest-.123), (.040, rest-.123),
                                  (.040, rest-.10), (.028, rest-.10)]),
        (" STAGE", "steel", stroke/2, [(.022, .055), (.0295, .055), (.0295, .067), (.0275, .067),
                                        (.0275, rest-.081), (.020, rest-.081), (.020, second), (.022, second)]),
        (" STOP", "zinc", stroke/2, [(.020, rest-.081), (.031, rest-.081),
                                      (.031, rest-.060), (.020, rest-.060)]),
        (" ROD", "chrome", stroke, [(0., .090), (.0215, .090), (.0215, .102),
                                    (.019, .102), (.019, rest-.022), (0., rest-.022)])]
    for suffix, finish, offset, section in profiles:
        prof = [(radius, z+offset) for radius, z in section]
        p = revolve(k.name+suffix, finish, prof, 16, "z", closed=bool(prof[0][0]))
        out.append(K._along(p, a, b))
    return out + [bush(k.name + " EYE", q, .031, .0145, .036, "castiron") for q in (a, b)]


def release(degrees):
    # The first fraction of a degree withdraws the claw past the cross-pin.
    return .047 * min(1., abs(degrees) / .12)


def draw(c, r, station):
    zf, rail, rear, front, spring, u, y = station
    F, C, P, links = c.fixed, c.carrier, c.cab, c.links
    px, _, pz = c.pivot
    zb = zf - .185
    # Keep the rear tie across the floor on the cabin side of the tunnel return.
    floor = r.floor
    bridge = max(rear+.046, r.back + .076)
    # On a short cab the lock is behind the floor tie. The higher
    # bearing face leaves the exhaust bend below it unobstructed.
    setback = .053 if bridge-rear > .14 else .075
    top = min(floor - setback, u + .118)
    arch = min((np.abs(p.V[:, 1]).min() for p in F if p.name == "WHEEL HOUSE"), default=.72)
    latch_y = max(y + .135, .605)
    # Drop only the ends of the tie to the spring seats. A straight
    # low member here would pass through the clutch or flywheel housing.
    for s in (-1, 1):
        inside = .489
        edge = latch_y+.04
        P.append(rbox("CAB REAR BEAM", "chassis", (.074, edge-inside, .05),
                      (bridge, s*(inside+edge)/2, top-.025), .006, 1))
        P.append(rbox("REAR BEAM WEB", "steel", (.066, .041, floor-top),
                      (bridge, s*.555, (floor+top)/2), .005, 1))
        # The damper and spring each have their own flat mounting faces.
        for end, x, w, h in (("REAR", rear, y, top - .092), ("FRONT", front, rail + .092, min(u - .020, floor - .177))):
            # In a narrow wheel housing keep the damper between the
            # frame and the battery tray. The exhaust bends ahead of it.
            tucked = end == "REAR" and arch-w < .10
            damper_y = min(w, rail+.085) if tucked else w
            hand = 1 if end == "REAR" and not tucked else -1
            dx = hand*.146
            at = (x, s * w, zb)
            F += [rbox("CAB SPRING BRACKET", "chassis", (.31, .014, .20), (x - .066, s * (rail + .007), zf - .138), .004, 1),
                  rbox("CAB SPRING BEAM", "steel", (.190, w + .083 - rail, .030), (x, s * (w + .083 + rail) / 2, zb - .015), .005, 1),
                  rbox("DAMPER GUSSET", "steel", (.031, .05, .048), (x+hand*.076, s*damper_y, zb-.045), .003, 1),
                  rbox("DAMPER LUG", "steel", (.099, .056, .046), (x + dx-hand*.037, s * damper_y, zb - .081), .004, 1)]
            for a in (-.19, .053):
                for b in (-.157, -.068):
                    F.append(pin("CAB BRACKET BOLT", (x + a, s * (rail + .005), zf + b), .009, .021))
            C.append(rbox("CAB " + end + " SPRING HEAD", "chassis", (.303, .158+w-damper_y, .026),
                          (x + hand*.067, s * (w+damper_y)/2, h + .013), .006, 1))
            links.append(K.Link("CAB " + end + " SPRING", spring, at, (x, s * w, h), .070 if spring == "bellows" else .053))
            links.append(K.Link("CAB " + end + " DAMPER", "damper", (x + dx, s * damper_y, zb - .085),
                                (x + dx, s * damper_y, h + .009), .026))
        # Open the sliding pawl before the striker rises out of its saddle.
        x, w, z = rear, s * latch_y, top - .052
        C += [rbox("CAB LOCK HOUSING", "castiron", (.09, .055, .025),
                   (x, w, z - .026), .005, 1),
              rbox("CAB LOCK BACK", "castiron", (.016, .055, .044), (x-.028, w, z-.009), .003, 1),
              rbox("CAB LOCK CLAW", "steel", (.049, .045, .011), (x-.005, w, z+.020), .002, 1)]
        C.append(rbox("LOCK BRIDGE", "chassis", (.074, abs(w)-y+.022, .025), (x, (s*y+w)/2, z-.048), .004, 1))
        P += [pin("CAB LOCK STRIKER", (x, w, z), .013, .054),
              rbox("STRIKER BACKING", "steel", (bridge-x+.078, .105, .010), ((bridge+x)/2, w, top-.005), .002, 1)]
        for dy in (-.041, .041):
            P.append(rbox("STRIKER EAR", "steel", (.034, .012, .066), (x, w+dy, z+.016), .004, 1))
        if floor > top + .01:
            P.append(rbox("REAR FLOOR PEDESTAL", "steel", (.065, .080, floor-top), (bridge, w, (top+floor)/2), .005, 1))
        # Fixed cheeks surround the moving bush. No second bearing on the rails.
        w = s * .515
        h = min(u - .020, floor - .177)
        C.append(rbox("CAB FRONT BRACKET", "castiron", (.095, .152, .025),
                      (front, w, h+.037), .006, 1))
        # The carrier reaches the pin from below, either side of the rotating arm.
        for dy in (-.045, .045):
            start = np.array((front, w+dy, h+.038))
            tip = np.array((px, w+dy, pz))
            tip += (start-tip)*(.028/np.linalg.norm(start-tip))
            C += [tube("CAB PIVOT STAY", "castiron", [start, tip], .012, 12),
                  bush("CAB PIVOT BUSH", (px, w+dy, pz), .035, .015, .011)]
        C.append(pin("CAB HINGE PIN", (px, w, pz), .0145, .062))
        P.append(bush("CAB HINGE", (px, w, pz), .034, .015, .031))
        mount = (front-.1, w, floor-.055)
        P.append(tube("CAB HINGE ARM", "chassis", [(px-.023, w, pz+.017), (px-.125, w, max(pz+.120, floor-.096)), mount], .027, 12))
        P.append(rbox("CAB FRONT FLOOR PAD", "steel", (.165, .128, .042), mount, .005, 1))
    if front > 1.:
        for s in (-1, 1):
            F.append(rbox("FRONT SPRING EXTENSION", "steel", (front-.72, .021, .147),
                          ((front+.72)/2, s*rail, zf-.133), .004, 1))
    P.append(tube("CAB ROLL BAR", "steel", [(px-.125, y, max(pz+.120, floor-.096)) for y in (-.515, .515)], .017, 12))
    # The low floor cannot contain an upper eye above the seat track.
    a = (front-.42, -min(.655, arch-.042), zf-.20)
    b = (front+.02, a[1], min(u+.13, floor-.103))
    fork(F, "TILT CYLINDER FOOT", a, .037, .061)
    F.append(rbox("TILT CROSS FOOT", "chassis", (.105, abs(a[1])-rail+.041, .034),
                  (a[0], (a[1]-.041-rail)/2, a[2]-.059), .006, 1))
    # Invert the top fork against the floor.
    upper = []
    fork(upper, "TILT HEAD", b, .037, floor-b[2]-.03)
    P.extend(q.moved(np.diag([1., 1., -1.]), (0, 0, 2*b[2])) for q in upper)
    P.append(rbox("TILT HEAD PLATE", "steel", (.123, .129, .028), (b[0], b[1], floor-.038), .004, 1))
    P.append(rbox("TILT FLOOR TIE", "steel", (.108, abs(a[1])-.46, .035),
                  (b[0], (a[1]-.46)/2, floor-.055), .005, 1))
    raised = K._ry(np.radians(c.tilt)) @ np.subtract(b, c.pivot) + c.pivot
    stroke = np.linalg.norm(raised-a) - np.linalg.norm(np.subtract(b, a))
    links.append(K.Link("CAB TILT CYLINDER", "cylinder", a, b, .035, stroke=stroke))
    c.ties = [p for k in links for p in K.link_parts(k)]


def recess(c):
    """Clear the two cheeks and their swing in the fixed inner grille.
    Punch only the overlapping plies. A slat may become three short lengths.
    """
    from .. import kit
    x, _, z = c.pivot
    cuts = [kit.manifold(rbox("POCKET", "steel", (.305, .139, .306),
                              (x+.008, s*.515, z+.090), .021, 3)) for s in (-1, 1)]
    for i, p in enumerate(c.fixed):
        if not p.name.startswith(("INTAKE", "BUMPER")):
            continue
        lo, hi = p.V.min(0), p.V.max(0)
        if hi[0] < x-.15 or lo[0] > x+.17 or hi[2] < z-.064 or lo[2] > z+.244:
            continue
        if not any(lo[1] < s*.515+.07 and hi[1] > s*.515-.07 for s in (-1, 1)):
            continue
        blank = kit.manifold(p)
        pressed = blank - cuts[0] - cuts[1]
        if pressed.num_tri() and pressed.volume() < blank.volume()-1.e-11:
            face = kit.solid(p.name, p.mat, pressed, node=p.node)
            face.panel = p.panel
            c.fixed[i] = face
