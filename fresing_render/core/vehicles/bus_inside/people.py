"""The people in a bus (task 0888e): the app's own persons (``core/props_detail.py``, task 0155) seated, standing at a rail and driving.

x = 0 the front end of their row, y = 0 the middle of their seat, z = 0 the platform; they look forward. Everybody fits every seat: its cushion is
0.45 high and the hollow of its back at x = -0.56 (``seats.py``)."""
from __future__ import annotations

import math

import numpy as np

from ... import props_detail as P
from ..bus_frame import Shape
from ._make import Bench, part, rbox, tube

SEATED, STANDING, DRIVER = 8, 6, 20      # who 0 – 7 sit, 10 – 15 stand, 20 drives
# skin, hair, top, legs, shoes, height in metres, long hair
WHO = {0: ("skin_a", "hair_brown", "wear_navy", "jeans", "shoes_light", 1.76, 0), 1: ("skin_c", "hair_dark", "wear_mustard", "trousers", "shoes", 1.68, 1), 2: ("skin_a", "hair_grey", "wear_green", "trousers", "shoes", 1.72, 0),
       3: ("skin_b", "hair_dark", "wear_white", "jeans", "shoes_light", 1.65, 1), 4: ("skin_d", "hair_dark", "wear_grey", "jeans", "shoes_light", 1.78, 0), 5: ("skin_a", "hair_blond", "wear_red", "jeans", "shoes", 1.66, 1),
       6: ("skin_b", "hair_dark", "wear_blue", "trousers", "shoes", 1.74, 0), 7: ("skin_a", "hair_grey", "wear_sand", "trousers", "shoes", 1.63, 1),
       10: ("skin_a", "hair_dark", "wear_grey", "jeans", "shoes_light", 1.80, 0), 11: ("skin_d", "hair_dark", "wear_red", "trousers", "shoes", 1.67, 1), 12: ("skin_b", "hair_brown", "wear_navy", "trousers", "shoes", 1.77, 0),
       13: ("skin_a", "hair_brown", "wear_mustard", "jeans", "shoes_light", 1.66, 1), 14: ("skin_c", "hair_dark", "wear_white", "jeans", "shoes", 1.82, 0), 15: ("skin_a", "hair_grey", "wear_blue", "trousers", "shoes", 1.74, 0),
       20: ("skin_a", "hair_brown", "wear_blue", "wear_navy", "shoes", 1.78, 0)}
# what the upper body does: head (forward, side, turn), arms (forward, out, turn), forearms, fingers; angles in degrees
LAP = {"l_arm": (20, 7, -10), "r_arm": (20, 7, -10), "l_forearm": 40, "r_forearm": 40, "l_twist": -80, "r_twist": -80}
PHONE = {"l_arm": (20, 7, -10), "r_arm": (30, 4, -22), "l_forearm": 38, "r_forearm": 82, "l_twist": -80, "r_twist": 70, "r_fingers": .7}
DOES = (LAP, {**PHONE, "head": (22, 0, 0)}, {**LAP, "head": (0, 0, 38)}, {**PHONE, "head": (16, 0, -6)}, {**LAP, "head": (0, 0, -32)}, {**LAP, "head": (4, 6, 14)}, {**PHONE, "head": (20, 3, 4)}, {**LAP, "head": (12, -5, 0)})


def bones(who: int, supported=False):
    """(the pose, how much larger than the figure, where the hips are: x, z)."""
    k = WHO[who][5] / P.REST_HEIGHT
    if who == DRIVER:                                                 # the hands on the wheel, the right foot on a pedal: ``cab.py``
        lean, hip, foot = (-10, (-.925, .518), .12) if supported else (-16, (-.925, .515), .19)
        up = {"spine": (4, 0, 0), "chest": (2, 0, 0), "neck": (4, 0, 0), "head": (6, 0, 0), "l_arm": (48, 4, 0), "r_arm": (48, 4, 0), "l_forearm": 25, "r_forearm": 25, "l_twist": 20, "r_twist": 20, "l_fingers": .75, "r_fingers": .75}
    elif who < SEATED:
        lean, hip, foot = -13, (-.445, .525), .02 * (who % 3)
        if supported:
            # Keep knees above the hard lip and toes behind the next bulkhead.
            lean, hip = -7, (-.435, .539) if supported != "coach" else (-.458, .539)
            foot = (-.032 if supported == "box" else -.226) - (hip[0] + .43 * k)
        up = {"spine": (3, 0, 0), "chest": (1, 0, 0), "neck": (4, 0, 0), "l_fingers": .4, "r_fingers": .4, **DOES[who]}
        up["head"] = tuple(a + b for a, b in zip(up.get("head", (0, 0, 0)), (5, 0, 0)))
        if supported:
            for side in ("l_arm", "r_arm"):
                a, _, c = up[side]
                up[side] = (a, 1, c)
    else:                                                             # one hand up at the rail (it is on his left), the weight on one leg
        turn = (who % 3 - 1) * 14
        a = {"l_arm": (128, 16, 0), "l_forearm": 38, "l_fingers": .85, "r_arm": (4, 8, 0), "r_forearm": 14, "r_fingers": .4}
        if who % 2:
            a.update({k: v for k, v in PHONE.items() if k.startswith("r_")}, head=(18, 0, 0))
        return {"pelvis": (0, 1, 0), "head": (2, 0, turn), "l_thigh": (3, 5, 4), "r_thigh": (-3, 5, 4), "r_shin": 3, "l_foot": 3, "r_foot": 0, **a}, k, None
    # hips, knee, ankle: the soles on the floor, the shins ``foot`` metres forward of upright
    a = math.asin(min(1.0, foot / (.395 * k)))
    knee = P.ANKLE_H * k + .395 * k * math.cos(a)
    if supported and who < SEATED:
        knee = .525
    elif supported and who == DRIVER:
        knee += .006  # ribs on the heel mat
    drop = math.degrees(math.asin(max(-.6, min(.6, (hip[1] - knee) / (.43 * k)))))
    thigh = 90 - drop + lean
    shin = 90 - drop - math.degrees(a)
    legs = {f"{s}_{b}": v for s, o in (("l", 5), ("r", 4)) for b, v in (("thigh", (thigh, o, 0)), ("shin", shin), ("foot", -math.degrees(a)))}
    return {"pelvis": (lean, 0, 0), **legs, **up}, k, hip


class _Few(P._Body):
    """A person of few triangles: ``n`` points round a limb."""
    def __init__(self, sk, n):
        super().__init__(sk, P.LIGHT)
        self.n = n


TORSO = P._TORSO


def figure(who: int, n: int, supported=False) -> list:
    """[(material, rings)] as the app's person, without its vest: long sleeves, collar, belt line."""
    skin, hair, top, legs, shoes, _h, long = WHO[who]
    pose, k, hip = bones(who, supported)
    sk = P.skeleton(pose)
    b = _Few(sk, n)
    fine = n > 7
    pick = (lambda s: s) if fine else (lambda s: (s[1], s[-2]))
    b.multi(legs, TORSO[:P._SPLIT + 1] if fine else (TORSO[1], TORSO[P._SPLIT]))
    b.multi(top, [(q, t, rx * 1.03, ry * 1.05, dx, dy) for q, t, rx, ry, dx, dy in (TORSO[P._SPLIT - 1:] if fine else (TORSO[P._SPLIT], TORSO[-4], TORSO[-2]))])
    for sd, s in ((1, "l"), (-1, "r")):
        b.limb(top, f"{s}_arm", pick(((-.1, .045, .05, -.022 * sd, 0.0), (.02, .06, .063, 0, 0), (.25, .057, .059, 0, 0), (.6, .050, .052, 0, 0), (1.0, .046, .048, 0, 0), (1.10, .03, .03, 0, 0))))
        b.limb(top, f"{s}_forearm", pick(((-.08, .044, .046), (.25, .046, .045), (.7, .039, .037), (.93, .036, .034), (.94, .028, .025))))
        b.limb(legs, f"{s}_thigh", pick(((-.08, .085, .09, -.01 * sd, 0.0), (.05, .088, .092, 0, 0), (.45, .077, .080, 0, 0), (.85, .063, .065, 0, 0), (1.0, .059, .062, 0, 0), (1.1, .04, .04, 0, 0))), n=8 if fine else None)
        b.limb(legs, f"{s}_shin", pick(((-.08, .056, .058, 0, 0), (.05, .058, .06, 0, 0), (.3, .06, .064, 0, .008), (.7, .053, .056, 0, .004), (.95, .052, .056, 0, 0), (.96, .035, .035, 0, 0))), n=8 if fine else None)
        if fine:
            b.limb(skin, f"{s}_forearm", ((.90, .028, .022), (1.03, .025, .02)), n=8)
            hand(b, sd, s, skin, pose.get(s + "_fingers", .4))
            shoe(b, s, shoes, .207 if supported else .225)
        else:
            b.limb(skin, f"{s}_hand", ((0, .02, .034), (.8, .014, .036)), n=3, caps=False)
            h, R, _t = sk[f"{s}_foot"]
            b.shapes.append(P._loft(shoes, [P._ellipse(h - R[:, 1] * a + R[:, 2] * c, R[:, 0], R[:, 2], w, q, 4, 3.0) for a, c, w, q in ((-.06, -.03, .04, .055), (.20, -.055, .04, .027))]))
    head(b, skin, hair, long, fine)
    pts = np.array([p for q in b.shapes for r in q.rings for p in r])
    up = -pts[:, 2].min() * k if hip is None else hip[1] - (.95 - .04) * k
    out = []
    for q in b.shapes:                                                # (the app's person looks along -y)
        V = np.array(q.rings, float) * k
        out.append((q.mat, np.stack([-V[..., 1] + (hip[0] if hip else 0.0), V[..., 0], V[..., 2] + up], -1)))
    return out


def hand(b, sd, side, mat, curl):
    """A closed hand of two blocks: the palm and the fingers bent over; a thumb."""
    h, R, _t = b.sk[f"{side}_hand"]
    X, Y, Z = R[:, 0] * sd, R[:, 1], -R[:, 2]
    a = math.radians(105 * curl)
    f = Z * math.cos(a) - X * math.sin(a)
    m = h + Z * .092
    b.limb(mat, f"{side}_hand", ((-.05, .017, .027), (.2, .017, .041), (.52, .014, .043), (.55, .009, .036)), n=8)
    ring = lambda c, d, w, t: P._ellipse(c, np.cross(Y, d), Y, t, w, 8, 3.0)                       # noqa: E731
    g = Z * math.cos(1.9 * a) - X * math.sin(1.9 * a)
    b.shapes.append(P._loft(mat, [ring(m - f * .012, f, .040, .012), ring(m + f * .038, f, .040, .0105), ring(m + f * .040 + g * .036, g, .034, .0085)]))
    t0 = h + Z * .028 - Y * .034
    d = P._unit(Z * .7 - Y * .5 - X * (.3 + .6 * curl))
    b.shapes.append(P._loft(mat, [P._ellipse(t0 + d * s, np.cross(Y, d), P._unit(np.cross(d, np.cross(Y, d))), r, r, 6) for s, r in ((0, .012), (.035, .0105), (.062, .007))]))


def shoe(b, s, mat, toe):
    h, R, _t = b.sk[f"{s}_foot"]
    b.shapes.append(P._loft(mat, [P._ellipse(h - R[:, 1] * a + R[:, 2] * (lo + hi) / 2, R[:, 0], R[:, 2], w, (hi - lo) / 2, 8, 3.2)
                                  for a, w, lo, hi in ((-.068, .032, -.084, -.030), (-.055, .042, -.085, .030), (-.015, .047, -.085, .062), (.040, .050, -.085, .020), (.15, .051, -.085, -.028), (toe - .020, .038, -.084, -.043), (toe, .016, -.078, -.058))]))


def head(b, skin, hair, long, fine):
    h, R, t = b.sk["head"]
    X, Y = R[:, 0], R[:, 1]
    n = 12 if fine else 6
    st = ((0.0, .044, .05, -.004, 2.0), (.1, .057, .069, -.012, 2.2), (.26, .064, .082, -.014, 2.3), (.42, .072, .093, -.008, 2.3), (.58, .076, .098, -.002, 2.2), (.74, .073, .096, .004, 2.1), (.87, .062, .083, .008, 2.0), (.96, .04, .055, .01, 2.0))
    b.shapes.append(P._loft(skin, [P._ellipse(h + (t - h) * a + Y * d, X, Y, x, y, n, p) for a, x, y, d, p in (st if fine else (st[0], st[3], st[6]))]))
    if fine:
        b.limb(skin, "neck", ((-.3, .054, .056, 0, 0), (1.25, .048, .054, 0, .012)), n=10)
    at = lambda a, x, y: h + (t - h) * a + X * x + Y * y              # noqa: E731
    tilt = R @ P._rx(math.radians(-24))
    if fine:
        b.shapes.append(P.ellipsoid(hair, at(.66, 0.0, .012), .080, .101, .109, n, tilt, lat_from=-10.0))
    else:
        b.shapes.append(P._loft(hair, [P._ellipse(at(a, 0, .012), tilt[:, 0], tilt[:, 1], x, y, 6) for a, x, y in ((.60, .083, .104), (.98, .066, .085), (1.13, .030, .040))]))
    if long and fine:                                                          # down to the shoulders, behind the ears
        b.shapes.append(P._loft(hair, [P._ellipse(at(a, 0, y), X, Y, x, d, n, 2.2) for a, y, x, d in ((.80, .030, .080, .078), (.45, .046, .084, .064), (.05, .062, .080, .046), (-.22, .070, .062, .030))]))
    if fine:
        b.shapes.append(P._loft(skin, [P._ellipse(at(a, 0, y), X, Y, w, q, 7) for a, y, w, q in ((.55, -.088, .006, .010), (.44, -.094, .008, .014), (.345, -.099, .0125, .019), (.305, -.096, .011, .013))]))
        for s in (1, -1):
            b.shapes.append(P._loft("hair_dark", [P._ellipse(at(.475, .031 * s, -.0915 - d), X, R[:, 2], w, q, 6) for d, w, q in ((0, .013, .007), (.004, .011, .0055))]))
            b.shapes.append(P._loft(hair, [P._ellipse(at(.550, .031 * s, -.090 - d), X, R[:, 2], w, q, 6) for d, w, q in ((0, .018, .0045), (.005, .015, .003))]))
            b.shapes.append(P._loft(skin, [P._ellipse(at(.44, (.070 + d) * s, .008), Y, R[:, 2], w, q, 7) for d, w, q in ((0, .017, .028), (.012, .015, .025))]))


def solid(mat, rings):
    m, n, _ = rings.shape
    i = np.arange(n)
    j = (i + 1) % n
    T = [q for r in range(m - 1) for q in (np.stack([r * n + i, r * n + j, (r + 1) * n + j], 1), np.stack([r * n + i, (r + 1) * n + j, (r + 1) * n + i], 1))]
    fan = np.array([(0, q, q + 1) for q in range(1, n - 1)])
    T = np.concatenate([*T, fan[:, ::-1], fan + (m - 1) * n])
    V = rings.reshape(-1, 3)
    c = V[T] - V.mean(0)
    return part("PERSON", mat, V, T[:, ::-1] if np.einsum("ij,ij->", c[:, 0], np.cross(c[:, 1], c[:, 2])) < 0 else T, 65)


def person(v):
    b, who = Bench(v), v.who
    if b.near:
        support = False
        if v.full:
            support = "box" if v.box_row else "coach" if v.touring else "city"
        shapes = figure(who, v.pick(10, 5, 0), support)
        b.add(*(solid(m, r) for m, r in shapes))
        if v.full and 10 <= who < 20:
            # One webbing loop on the rail directly above the raised hand.
            h, _, t = P.skeleton(bones(who)[0])["l_hand"]
            k = WHO[who][5] / P.REST_HEIGHT
            a, c, z = (.4 * h + .6 * t) * k
            x, y = -c, v.grip_y
            z += (P.ANKLE_H - P.skeleton(bones(who)[0])["l_foot"][0][2]) * k
            z = min(z, v.rail - .035)
            b.block("STRAP CLIP", "black", (.045, .045, .045), (x, y, v.rail), .004, 1)
            for s in (-1, 1):
                b.add(tube("STRAP", "black", [(x, y, v.rail), (x + s * .06, a, z)], .010, 6, flat=.26))
            b.rail("STRAP GRIP", "rail_yellow", [(x - .062, a, z), (x + .062, a, z)], .011, 10)
        if v.full and who < SEATED:
            z = min(r[..., 2].min() for m, r in shapes if m.startswith("shoes"))
            x = .044 if v.box_row else -.132
            b.block("FOOTREST", "black", (.208, .355, .014), (x, 0, z - .007), .005, 1)
            for s in (-1, 1):
                y = s * .166
                anchor = (-.14, y, z + .02) if v.box_row else (-.39, y, .315)
                b.rail("FOOTREST ARM", "steel", [anchor, (x - .119, y, z + .016), (x - .09, y, z - .012)], .009, 8)

        if v.close and who % 2 and who != DRIVER:                     # what he looks at: a phone in the right hand
            h, R, _t = P.skeleton(bones(who, support)[0])["r_hand"]
            hip, k = bones(who, support)[2], WHO[who][5] / P.REST_HEIGHT
            c = h - R[:, 2] * .105 + R[:, 0] * .030
            q = np.array([[-R[1, 1], R[0, 1], R[2, 1]], [-R[1, 2], R[0, 2], R[2, 2]], [-R[1, 0], R[0, 0], R[2, 0]]]).T
            if hip:
                b.add(rbox("PHONE", "gloss", (.072, .150, .008), (0, 0, 0), .003, 1).moved(q, (-c[1] * k + hip[0], c[0] * k, c[2] * k + hip[1] - .91 * k)))
        return b.done()
    _skin, hair, top, legs, *_ = WHO[who]
    x, z = (-.99, .52) if who == DRIVER else (-.49, .50) if who < SEATED else (0, .85)
    # Traffic sees the outline through glass. Three sides from lap to shoulders
    # and an octahedron for the head use 14 triangles even in an 81-person coach.
    waist = [(-.12, -.155), (.12, 0), (-.12, .155)]
    shoulders = [(-.12, -.21), (.12, 0), (-.12, .21)]
    body = [(x + a, y, z + h) for h, row in ((-.02, waist), (.58, shoulders)) for a, y in row]
    faces = [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]
    crown = np.vstack((np.eye(3), -np.eye(3))) * [.095, .075, .12] + [x + .02, 0, z + .74]
    cap = [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)]
    b.add(part("PERSON", top, np.array(body), np.array(faces)), part("PERSON", hair, crown[[0, 1, 3, 4, 2, 5]], np.array(cap)))
    if who >= 10 and who != DRIVER:
        b.block("PERSON", legs, (.16, .30, .86), (0, 0, .43), 0, 0)
    return b.done()


MODULE = Shape("person", "Person", person, asks=("who",))
