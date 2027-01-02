"""Sliding curtains and roof. The web between two carriages has two equal leaves.
Each root rides on its own roller. Both tips meet at the same crease, even half open.
"""
from __future__ import annotations

import math

from ..kit import Door


def travel(span, bays, pitch, share):
    """Travel of the last carriage and included half-angle of a fold in degrees."""
    shift = (span - pitch * bays) * share
    return shift, math.degrees(math.acos(1 - shift / span))


def motion(length, left=0., right=0., roof=0., doors=0., posts=0.):
    """Fractions of running gear travel, including release before travel."""
    out = {}
    for key, share, count, pitch, margin in (("left", left, 24, .076, .32), ("right", right, 24, .076, .32), ("roof", roof, 19, .062, .29)):
        if not share:
            continue
        unlock = min(1., share * 8)
        run = max(0., (share * 8 - 1) / 7)
        span = length - margin
        _, angle = travel(span, count, pitch, run)
        turn = angle / travel(span, count, pitch, 1.)[1]
        for j in range(count + 1):
            name = f"{key}_{j}"
            out[name] = run
            if j:
                out[name + "_back"] = turn
            if j < count:
                out[name + "_front"] = turn
            if key != "roof":
                out[name + "_lever"] = unlock
                out[name + "_hook"] = unlock
        if key == "roof":
            out["header"] = unlock
        else:
            out[key + "_pole"] = unlock
            # Lift loose boards clear of their pockets and lay them inboard
            # before swinging a pillar clear of the sill.
            release = posts * max(0., (run - .90) * 10)
            out[key + "_laths"] = min(1., release * 5)
            out[key + "_in"] = min(1., max(0., (release - .2) * 5))
            for row in range(4):
                out[key + f"_row{row}"] = min(1., max(0., (release - .4) * 5))
            for i in range(1, 4):
                out[f"{key}_post_{i}"] = max(0., (release - .6) / .4)
    if doors:
        for side in "lr":
            for j in range(2):
                out[f"cam_{side}{j}"] = min(1., 8 * doors)
            out["door_r" + side] = max(0., (doors * 8 - 1) / 7)
    return out


def _side(s, sign, key):
    L, H, y = s.v.long, s.v.height, s.v.wide / 2
    z = H - .11
    span = L - .32
    shift, angle = travel(span, 24, .076, 1.)
    for j in range(25):
        d = .16 + span * j / 24
        node = f"{key}_{j}"
        s.m.doors[node] = Door((s.x(d), sign * y, z), "slide", (shift * j / 24, 0, 0))

        def box(label, mat, a, b, lo, hi, bottom, top, part=node):
            s.box(label, mat, (d + a, d + b), (sign * (y + lo), sign * (y + hi)), (bottom, top), .002, node=part)

        def pin(label, mat, x, a, b, h, r, part=node):
            s.tube(label, mat, [(d + x, sign * (y + q), h) for q in (a, b)], r, 12, node=part)

        # Trolley runs behind a return lip. A narrow shank passes through its slot.
        pin("CURTAIN ROLLER", "black", 0, -.031, -.013, z, .016)
        pin("ROLLER AXLE", "steel", 0, -.034, -.010, z, .005)
        box("HANGER", "galv", -.010, .010, -.024, -.019, z - .054, z)
        box("HANGER EYE", "galv", -.022, .022, -.025, .004, z - .061, z - .050)
        for k, suffix in ((1, "_front"), (-1, "_back")):
            if not 0 <= j + k <= 24:
                continue
            fold = node + suffix
            s.m.doors[fold] = Door((s.x(d), sign * y, z), "z", -k * sign * angle, on=node)
            # Reinforced hems wrap the sheet. No change of scale between the poses.
            end = k * span / 48
            box("CURTAIN", "tarp", 0, end, -.0015, 0, .018, z - .055, fold)
            for h in (.018, z - .098):
                box("WELDED HEM", "tarp", 0, end, 0, .001, h, h + .042, fold)
        box("WEBBING", "black", -.024, .024, .001, .004, .238, z - .052)
        box("STRAP", "tarp", -.021, .021, .004, .006, .242, z - .065)
        box("BUCKLE BACK", "steel", -.031, .031, .004, .011, .12, .251)
        for k in (-1, 1):
            x = k * .029
            box("RATCHET CHEEK", "galv", x - .002, x + .002, .010, .033, .115, .245)
        lever, hook = node + "_lever", node + "_hook"
        s.m.doors[lever] = Door((s.x(d), sign * (y + .022), .226), "x", sign * 64, on=node)
        s.m.doors[hook] = Door((s.x(d), sign * (y + .016), .144), "x", sign * 80, on=node)
        for h in (.226, .144):
            s.tube("RATCHET PIN", "steel", [(d + a, sign * (y + .022), h) for a in (-.034, .034)], .007, 10, node=node)
        box("RATCHET LEVER", "galv", -.023, .023, .022, .034, .121, .231, lever)
        for x in (-.016, .016):
            box("LEVER RIB", "steel", x - .002, x + .002, .034, .036, .153, .216, lever)
        box("RELEASE TAB", "dark", -.011, .011, .034, .040, .171, .196, lever)
        for h in (.151, .211):
            pin("BUCKLE RIVET", "steel", 0, .034, .037, h, .004, lever)
        for j in range(3):
            box("GRIP RIDGE", "dark", -.022, .022, .040, .042, .121 + j * .008, .124 + j * .008, lever)
        box("RATCHET GRIP", "black", -.024, .024, .034, .040, .118, .145, lever)
        box("TENSION STRAP", "black", -.021, .021, .013, .018, -.147, .144, hook)
        box("RAIL HOOK", "steel", -.025, .025, -.016, .018, -.153, -.145, hook)
        box("HOOK RETURN", "steel", -.025, .025, -.016, -.010, -.145, -.132, hook)
    pole = key + "_pole"
    s.m.doors[pole] = Door((s.x(d), sign * (y - .018), 0), "z", sign * 90, on=node)
    s.tube("TENSION POLE", "alu", [(d, sign * (y - .018), h) for h in (.042, z - .055)], .016, 14, node=pole)
    box("TENSIONER", "steel", -.027, .027, -.039, 0, .016, .09)
    box("TENSION HANDLE", "galv", -.023, 0, -.023, .004, .041, .063, pole)
    box("POLE SOCKET", "galv", -.028, .028, -.045, -.003, 0, .018, "body")


def _posts(s, key, sign):
    L, H, y = s.v.long, s.v.height, s.v.wide / 2
    z = H - .151
    centres = [.10, L / 4, L / 2, 3 * L / 4, L - .09]
    for i, d in enumerate(centres):
        if i not in (0, 4):
            node = f"{key}_post_{i}"
            s.m.doors[node] = Door((s.x(d), sign * (y - .068), z), "x", sign * 12)
            s.tube("POST PIN", "steel", [(d + a, sign * (y - .068), z) for a in (-.06, .06)], .010, 12)
            for k in (-1, 1):
                s.box("POST FORK", "galv", (d + k * .044, d + k * .057), (sign * (y - .084), sign * (y - .051)), (z - .015, z + .036), .003)
            s.box("SIDE POST", "galv", (d - .042, d + .042), (sign * (y - .088), sign * (y - .048)), (.018, z + .009), .005, node=node)
            s.box("POST FOOT", "steel", (d - .061, d + .061), (sign * (y - .095), sign * (y - .044)), (.005, .125), .005, node=node)
            s.box("POST LATCH", "galv", (d - .026, d + .026), (sign * (y - .048), sign * (y - .033)), (.058, .342), .004, node=node)
            s.box("LEVER GRIP", "black", (d - .019, d + .019), (sign * (y - .034), sign * (y - .025)), (.212, .335), .005, node=node)
        if i == 4:
            continue
        a, b = d + .046, centres[i + 1] - .046
        # Both pockets stay on the inside of the upright. A clear side has the
        # loose planks out of the sockets, as for loading from the side.
        # Guide each end as the loose boards are lifted from their pockets.
        # The stepped shoes lower the stack onto the floor inside the post.
        for edge in (a + .016, b - .016):
            s.box("BOARD GUIDE", "galv", (edge - .009, edge + .009), (sign * (y - .145), sign * (y - .132)), (0., H - .135), .002)
            s.box("GUIDE FOOT", "steel", (edge - .03, edge + .03), (sign * (y - .16), sign * (y - .128)), (0., .02), .003)
        for row, h in enumerate((.62, 1.18, 1.74, 2.30)):
            if h > H - .24:
                continue
            for edge, k in ((a, 1), (b, -1)):
                for low, high, top in ((.058, .087, -.055), (.058, .062, .008), (.083, .087, .008)):
                    s.box("LATH POCKET", "steel", (edge - k * .012, edge + k * .055), (sign * (y - high), sign * (y - low)), (h - .061, h + top), .001,
                          node=f"{key}_post_{i if k > 0 else i + 1}" if 0 < (i if k > 0 else i + 1) < 4 else "body")
            s.box("LATH", "alu", (a, b), (sign * (y - .082), sign * (y - .063)), (h - .055, h + .055), .003, node=key + f"_row{row}")
            for edge in (a + .016, b - .016):
                s.box("BOARD SHOE", "steel", (edge + .010, edge + .022), (sign * (y - .082), sign * (y - .137)),
                      (h + .014, h + .028), .002, node=key + f"_row{row}")
            s.m.doors[key + f"_row{row}"] = Door((0, 0, 0), "slide", (0, 0, .055 + row * .112 - h - .105), on=key + "_in")
    s.m.doors[key + "_in"] = Door((0, 0, 0), "slide", (0, -sign * .046, 0), on=key + "_laths")
    s.m.doors[key + "_laths"] = Door((0, 0, 0), "slide", (0, 0, .105))


def _roof(s):
    L, H, y = s.v.long, s.v.height, s.v.wide / 2
    span = L - .29
    shift, angle = travel(span, 19, .062, 1.)
    for j in range(20):
        d = .13 + j * span / 19
        name = f"roof_{j}"
        s.m.doors[name] = Door((s.x(d), 0, H), "slide", (shift * j / 19, 0, 0))
        for k, suffix in ((1, "_front"), (-1, "_back")):
            if not 0 <= j + k <= 19:
                continue
            fold = name + suffix
            s.m.doors[fold] = Door((s.x(d), 0, H), "y", -k * angle, on=name)
            s.box("ROOF SHEET", "tarp", (d, d + k * span / 38), (-y + .044, y - .044), (H - .002, H), 0, node=fold)
        s.box("ROOF BOW", "alu", (d - .018, d + .018), (-y + .074, y - .074), (H - .038, H - .002), .004, node=name)
        s.box("BOW SHOE", "galv", (d - .025, d + .025), (y - .102, y - .071), (H - .046, H - .010), .003, both=True, node=name)
        s.tube("ROOF ROLLER", "black", [(d, y - a, H - .030) for a in (.068, .048)], .020, 14, both=True, node=name)
        s.tube("BOW AXLE", "steel", [(d, y - a, H - .030) for a in (.085, .046)], .006, 10, both=True, node=name)
    s.m.doors["header"] = Door((s.x(d), 0, H - .026), "y", -100, on=name)
    s.tube("HEADER PIN", "steel", [(d, y - a, H - .026) for a in (.16, .08)], .012, 12, both=True, node=name)
    s.box("HEADER LINK", "galv", (d - .01, L - .080), (y - .139, y - .095), (H - .043, H - .012), .003, both=True, node="header")


def running_gear(s):
    L, H, y = s.v.long, s.v.height, s.v.wide / 2
    for a, b, lo, hi in ((.002, .008, .135, .001), (.008, .075, .007, .001), (.008, .092, .058, .050),
                         (.036, .043, .137, .058), (.043, .089, .135, .063), (.008, .017, .133, .126), (.030, .036, .133, .126)):
        s.box("CANT RAIL", "alu", (.102, L - .111), (y - b, y - a), (H - lo, H - hi), .001, both=True)
    s.box("FRONT HEADER", "alu", (.01, .103), (-y + .095, y - .095), (H - .126, H), .006)
    _roof(s)
    for sign, side in ((1, "left"), (-1, "right")):
        _posts(s, side, sign)
        _side(s, sign, side)


def finish(s):
    """Hinge the rear header and rotate each pair of cams with its own handle."""
    L, H, y = s.v.long, s.v.height, s.v.wide / 2
    for p in s.m.parts:
        if p.name == "REAR HEAD" or p.name == "LOCK KEEPER" and p.V[:, 2].mean() > H - .135:
            p.node = "header"
        if p.name in ("LOCK HANDLE", "LOCK BAR", "LOCK CAM"):
            side = p.node[-1]
            k = int(abs(p.V[:, 1].mean()) > (y - .075) * .5)
            p.node = f"cam_{side}{k}"
    for sign, side in ((1, "l"), (-1, "r")):
        for i, a in enumerate((.17, .66)):
            q = sign * (y - .075) * a
            node = f"cam_{side}{i}"
            s.m.doors[node] = Door((s.x(L + .030), q, 0), "z", sign * 72, on="door_r" + side)
            h = .55 if i else .67
            s.box("HANDLE GRIP", "black", (L + .033, L + .051), (q + sign * .091, q + sign * .226), (h - .019, h + .019), .004, node=node)
            for z in (-.045, H - .135 * .45):
                s.box("CAM TOE", "steel", (L + .023, L + .042), (q, q + sign * .049), (z - .011, z + .011), .003, node=node)
    for d in (.17, L - .18):
        s.box("CORNER DOUBLER", "galv", (d - .10, d + .10), (y - .05, y - .005), (-.103, .002), .003, both=True)
    s.box("BUFFER BRACKET", "chassis", (L - .20, L - .001), (y - .183, y - .081), (-.248, -.075), .004, both=True)
    for i in range(1, 6):
        a = H * i / 6
        s.box("FRONT FOLD", "alu", (.001, .008), (-y + .112, y - .112), (a - .009, a + .009), .002)
        for q in (y - .148, y * .50, .085):
            s.tube("HEADBOARD RIVET", "steel", [(-.002, q, a), (.006, q, a)], .006, 8, both=True)
