"""Full cab body in white. Closed sections in metres, sized for drawing only."""
import numpy as np

from .. import cab_room
from ..kit import TOP, plate, rect, revolve, rbox


def section(name, a, b, width, depth, gauge=.0018, mat="galv"):
    """Rounded hollow section. Width across the cab except for crossmembers."""
    d = np.subtract(b, a)
    length = np.linalg.norm(d)
    z = d / length
    x = np.eye(3)[0 if abs(z[1]) > .8 else 1]
    y = np.cross(z, x)
    y /= np.linalg.norm(y)
    def loop(t):
        w, h = width / 2 - t, depth / 2 - t
        return rect(-w, -h, w, h, min(.006, w/2, h/2), 3)
    p = plate(name, mat, loop(0), TOP, 0, length, holes=[loop(gauge)])
    return p.moved(np.stack((np.cross(y, z), y, z), axis=1), a)


def seat_mounts(foot, low_back):
    """Floor stations shared by the crossmembers and removable seat bases."""
    forward = min(.041, max(0., .167-low_back))
    pitch = min(.197, foot-.003)-.021
    return forward, ((-.093, pitch-.038), (.355, pitch))


def draw(c, r):
    P = c.cab
    slots = cab_room.places(r)
    floor, rear = r.floor, r.back
    front = r.doors["door_fl"]["front"]
    back = min(rear + .045, min(d["rear"] for d in r.doors.values()) - .044)
    # Pull the top corners in with the tumblehome of the windows.
    base = floor - .065
    side = float(r.across(r.hip[0], floor + .3)) - .142
    roof = slots["behind_roof"]
    rail = .389 * roof.wide
    eave = min(side+.025, float(r.across(r.hip[0], r.screen_high))-.025)
    brow = min(front+.03, float(r.ahead(.75, r.screen_high))-.025)
    end = front + .036
    def top(x):
        return float(r.above(x, eave)) + .026
    # The low floor falls below the wheel arch. Step the outboard
    # steel over the crown, keeping the seat hats at floor height.
    houses = [p for p in c.fixed if p.name == "WHEEL HOUSE"]
    crown = max((p.V[(p.V[:, 0] > back-.06) & (p.V[:, 0] < end+.06), 2].max(initial=0.)
                 for p in houses), default=0.)
    ledge = max(base, crown+.064)
    apron = max((p.V[:, 2].max() for p in c.fixed if p.name == "BUMPER CORNER"), default=0.)
    def crossmember(x, name, z, width, depth):
        # Only the rear tie has to climb over the arch. The seat hats
        # run flat under the seat tracks and rise at the outside of the pan.
        over = ledge-base > .05 and x < max((p.V[:, 0].max() for p in houses), default=0.)-.10
        shoulder = .572 if over else side+(.034 if ledge-base > .05 else 0.)
        P.append(section(name, (x, -shoulder, z), (x, shoulder, z), width, depth))
        if ledge-base <= .05:
            return
        for sign in (-1, 1):
            y = sign*shoulder
            high = ledge+.027 if over else ledge
            P.append(section("CAB FLOOR RISER", (x, y, z-.012), (x, y, high+.012), .039, width))
            if over:
                P.append(section("ARCH TIE", (x, y, high), (x, sign*side, high), width, depth))

    for s in (-1, 1):
        y, w = s*side, s*eave
        P.append(section("CAB BOX SILL", (back-.03, y, ledge), (end+.030, y, ledge), .075, .110))
        stations = [(back, "REAR CORNER", .070), (end, "A POST", .085)]
        for door in r.doors.values():
            x = door["rear"] - .050
            if x > back+.072:
                stations.append((x, "LATCH POST", .100))
        if "door_rl" in r.doors:
            stations.append((r.doors["door_rl"]["front"]+.04, "CREW POST", .085))
        for x, name, size in stations:
            u = min(x, brow)
            foot = min(base, r.doors["door_fl"]["low"]+.085) if name == "A POST" else ledge
            foot = max(foot, c.pivot[2]+.105, apron+.012) if c.tilt else foot
            waist = min(r.screen_low, floor + .62)
            if name == "A POST" and "behind_engine_wall" in slots:
                wall = slots["behind_engine_wall"]
                post = min(.953, wall.wide/2-.130) - .034
                tie_z = min(waist-.025, max(foot+.025, wall.at[2]+wall.high*.65))
                P.append(section("SCUTTLE TIE", (x, y, tie_z),
                                 (wall.at[0]+wall.says["carrier"]+.003, s*post, tie_z),
                                 .028, .036))
            P.extend([section(name, (x, y, foot), (x, y, waist), .050, size),
                      section(name, (x, y, waist-.012), (u, w, top(u)), .050, size),
                      rbox("SILL DOUBLER", "steel", (size+.024, .004, .165),
                           (x, y-s*.026, ledge+.101), .002, 1)])
        # Several short lengths follow the rise of the roof. The ends land
        # on the corner posts even where the roof narrows at its brow.
        xs = np.linspace(back, brow, 7)
        zs = r.above(xs, eave) + .026
        for a, b, za, zb in zip(xs, xs[1:], zs, zs[1:]):
            P.append(section("CAB CANT RAIL", (a-.003, w, za), (b+.003, w, zb), .075, .045))
        for x in (roof.at[0]+.101, roof.at[0]+roof.deep-.085):
            a = min(x, brow)
            z = float(r.above(x, rail))+.020
            P.append(section("ROOF OUTRIGGER", (x, s*rail, z), (a, w, top(a)), .056, .031))
        # Two longitudinal members connect the seat hats and cab mounts.
        P.append(section("CAB FLOOR LONGITUDINAL", (back, s*.555, base), (end, s*.555, base), .070, .062))
    for x, name in ((back, "REAR HEADER"), (brow, "SCREEN HEADER")):
        P.append(section(name, (x, -eave, top(x)), (x, eave, top(x)), .080, .045))
    for x in (back, end):
        if x == end and r.kind == "site" and r.size == "short_day":
            # The shallow nose puts the two charge elbows directly below
            # this tie. Step over both between the longitudinal members.
            raised = base + .190
            P.append(section("CAB FLOOR END TIE", (x, -.527, raised), (x, .527, raised), .073, .065))
            for s in (-1, 1):
                P.extend([section("CAB FLOOR END TIE", (x, s*.52, base), (x, s*.52, raised), .068, .064),
                          section("CAB FLOOR END TIE", (x, s*.51, base), (x, s*side, base), .073, .065)])
        else:
            crossmember(x, "CAB FLOOR END TIE", base, .073, .065)
    # The bolt heads are on the rails and their inboard rear ears. Captive
    # plates and crush tubes are installed before closing the seat hats.
    for slot in ("in_driver_seat", "in_passenger_seat"):
        place = slots[slot]
        x, y, _ = place.at
        forward, stations = seat_mounts(place.says["foot"], place.says["low_back"])
        x += forward
        for dx, pitch in stations:
            for sign in (-1, 1):
                at = (x+dx, y+sign*pitch, floor)
                P.append(rbox("CAB SEAT CAPTIVE PLATE", "steel", (.066, .059, .005), np.add(at, (0, 0, -.0065)), .002, 1))
                P.append(revolve("CAB SEAT CLAMP SLEEVE", "zinc", [(.006, -.058), (.010, -.058), (.010, 0), (.006, 0)],
                                 12, "z", closed=True).moved(t=at))
            if slot == "in_driver_seat":
                crossmember(x+dx, "CAB SEAT CROSSMEMBER", floor-.034, .080, .050)
    for slot in ("in_bunk_low", "in_bunk_high"):
        if slot not in slots:
            continue
        p = slots[slot]
        x, _, z = p.at
        P.append(section("BERTH BACKING", (x-.012, -side, z+.071), (x-.012, side, z+.071), .052, .063))
        for s in (-1, 1):
            P.append(rbox("BERTH CORNER PLATE", "steel", (abs(back-x+.012)+.034, .041, .057),
                          ((x-.012+back)/2, s*side, z+.071), .005, 1))
            if slot == "in_bunk_high":
                h = z + p.says["clearance"]
                P.append(section("BERTH CLIP BRIDGE", (x+.58, s*rail, float(r.above(x+.58, rail))+.02),
                                 (x+.58, s*.94, h+.003), .057, .028))
