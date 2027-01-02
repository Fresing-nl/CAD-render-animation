"""Original workwear and heads for the 0157 skeleton. Dimensions in metres except the head study (mm).

There is just one surface at each height of a garment. Tape, edging and patches follow
the very same rings and bone weights. There is no hidden body to break through a jacket.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import props_detail as P


@dataclass
class Panel(P.Loft):
    """Where to bind trim that would otherwise be closer to a neighbouring bone."""
    bone: str = ""


def mark(body, start, bone):
    for i in range(start, len(body.shapes)):
        s = body.shapes[i]
        body.shapes[i] = Panel(s.mat, s.rings, s.closed, s.caps, s.smooth, bone)


def head(b, skin, hair, helmet, shell, look):
    origin, R, _ = b.sk["head"]
    fine = b.detailed
    woman = look % 2
    older = look % 5 == 3
    width = 1 - .055 * woman + .02 * (look // 4 - 2)
    n = 64 if fine else 16
    start = len(b.shapes)

    def at(x, y, z):
        return origin + R @ (np.array((x * width, y, z)) * .001)

    def oval(mat, x, y, z, a, d, h, count=10):
        b.shapes.append(P.ellipsoid(mat, at(x, y, z), a * width * .001, d * .001, h * .001, count, R))

    # Height from jaw, half width, front and back. The underside runs back under the ear.
    stations = np.array([
        (-6, 14, -83, -51), (0, 29, -93, -20), (12, 46, -95, 14),
        (23, 55, -91, 33), (37, 61, -96, 50), (55, 64, -94, 70),
        (72, 69, -92, 83), (88, 75, -93, 93), (101, 75, -90, 99),
        (112, 74, -93, 102), (124, 76, -97, 103), (146, 77, -96, 102),
        (170, 72, -91, 96), (193, 63, -73, 82), (211, 47, -49, 61),
        (222, 29, -25, 37), (226, 9, -4, 17)], float).T
    stations[1, :6] -= woman * np.array([3, 5, 6, 6, 4, 2])

    def profile(z):
        return [np.interp(z, stations[0], row) for row in stations[1:]]

    def relief(x, z):
        # Paired hollows, cheek planes, brow and bridge. Keep the nose part of the face.
        a = np.abs(x)
        def bump(cx, cz, w, h):
            return np.exp(-((a - cx) / w)**2 - ((z - cz) / h)**2)
        return (7 * bump(32, 102, 20, 10) - 5 * bump(37, 86, 21, 14)
                - 4 * bump(28, 118, 22, 7) - 13 * bump(0, 88, 9, 22)
                - (21 - 3 * woman) * bump(0, 69, 11, 9) - 9 * bump(11, 64, 7, 6)
                - 3 * bump(0, 37, 21, 12) + (2 + 2 * older) * bump(33, 54, 14, 22))

    def face(x, z, out=0):
        w, f, r = profile(z)
        y = (f+r)/2 - (r-f)/2 * max(0, 1 - (x/w)**2)**.5
        return at(x, y + relief(x, z) - out, z)

    t = np.arange(n) * (2 * math.pi / n)
    # More columns across the front than the back.
    t -= .52 * np.sin(t)
    rows = []
    heights = np.unique(np.r_[stations[0], np.arange(30, 130, 3)]) if fine else stations[0, ::2]
    for z in heights:
        w, f, r = profile(z)
        x = w * np.sin(t)
        y = (r+f)/2 - (r-f)/2 * np.cos(t)
        y += relief(x, z) * np.maximum(0, np.cos(t))
        rows.append([at(u, v, z) for u, v in zip(x, y)])
    b.shapes.append(P._loft(skin, rows))
    for sign in (-1, 1):
        oval(skin, sign*74, 0, 93, 10, 17, 29, 12 if fine else 6)
        if not fine:
            oval("eye_dark", sign*31, -80, 102, 9, 4, 3, 6)
            continue
        oval(skin, sign*80, -5, 87, 5, 7, 11)
        b.shapes.append(P.sweep(skin, [at(sign*81, y, z) for y, z in
                                      [(-10, 97), (-12, 110), (0, 118), (12, 109), (11, 90), (5, 78)]], .003))
        # Almond-shaped opening, upper and lower lids, lashes and tapered brow.
        u = np.linspace(-1, 1, 17)
        x = sign * (32 + 13.5*u)
        z = 102 + u * 1.3
        def lid(v, d):
            return [face(a, h, d) for a, h in zip(x, z + v * (1.03 - u*u))]
        b.shapes.append(P._loft("eye_white", [lid(v, 2) for v in (-3.7, 0, 4.7)], False, False))
        for v in (-3.7, 4.7):
            b.shapes.append(P.sweep(skin, lid(v, 2.3), .0015))
        b.shapes.append(P.sweep("eye_dark", lid(4, 3.6), .00075))
        b.shapes.append(P._loft("eye_dark", [[face(sign*(32 + a), 102 + h, 3.5)
                                              for a in np.linspace(-w, w, 7)]
                                             for h, w in [(-3.3, 3), (0, 5.2), (3.4, 3.8)]], False, False))
        b.shapes.append(P.sweep(hair, [face(sign*x, z, 1.8) for x, z in
                                      [(14, 116), (23, 118), (35, 120 + 2*woman), (44, 120), (54, 114)]],
                                0, radii=(.001, .0032, .003, .0023, .0005)))
        b.shapes.append(P.sweep("lips", [face(sign*x, 62, 1.1) for x in (6, 9, 12)], .0014))
    if fine:
        u = np.linspace(-1, 1, 21)
        def lip(v, offset):
            return [face(24*a, 37 + 2.3*a*a + v*(1-a*a) - 1.3*math.exp(-(a/.19)**2), offset*(1-a*a)+.5)
                    for a in u]
        b.shapes.append(P._loft("lips", [lip(v, d) for v, d in [(-6, 0), (-3, 3), (0, 2), (3, 3), (5, 0)]],
                                False, False))
        b.shapes.append(P.sweep("belt", lip(0, 3), .0006))
    # Hairline recedes at temples and drops behind the ears. Low bun clears the brim.
    t = np.arange(32 if fine else 12)*2*math.pi/(32 if fine else 12)
    z0 = 103 + 55*np.cos(t) + 10*np.sin(3*t) + 12*older
    rows = []
    for f in (0, .06, .25, .48, .72, .9, 1):
        row = []
        for a, h in zip(t, z0):
            z = h + (226-h)*f
            w, front, back = profile(z)
            extra = (2 if not f else 7 + 1.3*math.sin(21*a+f))
            row.append(at((w+extra)*math.sin(a), (front+back)/2-((back-front)/2+extra)*math.cos(a), z+5*f))
        rows.append(row)
    b.shapes.append(P._loft(hair, rows, caps=False))
    if woman:
        oval(hair, 0, 100, 79, 45, 37, 39, 16 if fine else 8)
    if helmet:
        # Drawn shell with a pressed rim and a swept peak over the eyes.
        X, Y, Z = R.T
        c = origin + .003*Y
        def dome(z, x, y, shift=0):
            return P._ellipse(c + z*.001*Z + shift*.001*Y, X, Y, x*.001, y*.001, 32 if fine else 12)
        b.shapes.append(P._loft(shell, [dome(*s) for s in [(142, 104, 124), (146, 106, 126), (151, 103, 123),
                                                          (177, 101, 120), (211, 91, 109), (238, 70, 88),
                                                          (251, 45, 62), (255, 18, 30)]]))
        b.shapes.append(P._loft(shell, [dome(*s) for s in [(140, 103, 123), (137, 113, 151, -19),
                                                          (141, 113, 151, -19), (146, 104, 123)]]))
        if fine:
            for x in (-30, 30):
                path = [c + X*x*.001 + Y*y*.001 + Z*z*.001 for y, z in
                        [(-104, 201), (-83, 231), (-54, 249), (0, 254), (54, 249), (83, 231), (104, 201)]]
                b.shapes.append(P.sweep(shell, path, .005))
    mark(b, start, "head")


def jacket(b, top, legs, vest, size, woman, work):
    """Tape, pockets, seams and zip all follow the cut of the same cloth."""
    start = len(b.shapes)
    fine = b.detailed
    n = 36 if fine else 12
    a = np.arange(n)*2*math.pi/n
    # Extra fullness at the hip and chest, with ease at the hem.
    stations = [
        ("pelvis", -.92, .112, .084, .009), ("pelvis", -.58, .159, .118, .008),
        ("pelvis", .1, .178, .128, .006), ("pelvis", .68, .169, .124, .003),
        ("pelvis", .75, .181, .133, .003), ("pelvis", .88, .18, .132, .003),
        ("spine", .08, .177, .129, .001), ("spine", .33, .174, .128, -.003),
        ("spine", .45, .172, .126, -.005), ("spine", .70, .177, .13, -.009),
        ("spine", .83, .179, .133, -.01), ("chest", .06, .183, .134, -.009),
        ("chest", .27, .188, .135, -.008), ("chest", .52, .192, .127, -.005),
        ("chest", .81, .194, .109, .001), ("chest", .95, .153, .093, .003),
        ("chest", 1.05, .088, .077, .004), ("chest", 1.08, .066, .062, .004)]
    rings = []
    for i, (bone, t, w, d, offset) in enumerate(stations):
        X, Y, Z = b.sk[bone][1].T
        c = b.bone_point(bone, t, 0, offset)
        waist = woman * math.exp(-((i-8)/4)**2)
        w *= size * (1 - .105*waist + .035*woman*(i < 4))
        d *= size * (1 - .075*waist)
        ripple = (.003*np.cos(7*a+.26*i) + .002*np.sin(11*a-.41*i)) if fine else 0
        front = (d + ripple)*np.cos(a)
        front += .019*woman*math.exp(-((i-12)/2)**2)*np.maximum(0, np.cos(a))
        rings.append(c + np.outer((w+ripple)*np.sin(a), X) - np.outer(front, Y)
                     + np.outer(.004*np.sin(3*a+.3*i), Z))
    rings = np.array(rings)
    def panel(mat, low, high, left=None, right=None, gap=.0):
        full = left is None
        patch = rings[low:high+1]
        if not full:
            patch = patch[:, np.arange(round(n*left/36), round(n*right/36)+1) % n]
        centres = rings[low:high+1].mean(axis=1, keepdims=True)
        layer = patch + gap*(patch-centres)
        b.shapes.append(P._loft(mat, layer, full, full and not gap))
        return layer
    panel(legs, 0, 4)
    panel(vest or top, 4, 14)
    panel(top, 14, 17)
    if vest:
        # Shoulder panels continue over the top, leaving a V of the shirt.
        for s in (-1, 1):
            panel(vest, 14, 16, s*5-3, s*5+3, .018)
            panel(vest, 14, 16, 18+s*5-3, 18+s*5+3, .018)
        for low in (6, 8):
            panel("reflective", low, low+1, gap=.018)
        for col in (3, -3, 15, 21):
            panel("reflective", 9, 15, col-1, col+1, .037)
    if fine:
        # Follow the front seam from the hem through every change of slope.
        seam = panel("belt", 4, 16, -1, 1, .022)
        # Narrow the placket to 20 mm.
        placket = seam[:, 1:2] + .32*(seam-seam[:, 1:2])
        b.shapes[-1] = P._loft("belt", placket, False, False)
        line = seam[:, 1] + (seam[:, 1] - rings[4:17].mean(axis=1))*.012
        b.shapes.append(P.sweep("zip", line, .003))
        b.shapes.append(P.sweep("zip", [line[-3], line[-3]+np.array([.007, -.008, -.032])], .005))
        for s in (-1, 1):
            col = 4*s
            pocket = panel(top if vest else "belt", 11, 13, col-2, col+2, .061)
            panel("belt" if vest else top, 12, 13, col-2, col+2, .083)
            b.shapes.append(P.sweep("zip", pocket[1], .0012))
            b.shapes.append(P.sweep("belt", rings[4:15, s*9]*1.0, .002))
    mark(b, start, "spine")
    b.limb("belt" if work else top, "neck", [(-.23, .087, .083), (.35, .08, .081), (.55, .077, .078)])
    b.limb("belt", "neck", [(.5, .079, .08), (.6, .078, .08)], caps=False)


def sleeve(b, bone, material, section, scale, tape=False, cuff=False):
    """Sections along a bent limb. Skewed gathers change direction across a joint."""
    start = len(b.shapes)
    h, rot, end = b.sk[bone]
    X, Y, Z = rot.T
    n = 20 if b.detailed else 8
    a = np.arange(n)*2*math.pi/n
    rings = []
    for t, w, d, fold in section:
        # Broad ridges where the sleeve or trouser leg meets a joint.
        radius = scale + .024*np.sin(5*a+3*t) + fold*.065*np.cos(2*a+9*t)
        skew = fold*.009*np.cos(a+4*t)
        rings.append(h + t*(end-h) + np.outer(radius*w*np.cos(a), X) +
                     np.outer(radius*d*np.sin(a), Y) + np.outer(skew, Z))
    stop = len(rings)-2 if cuff else len(rings)-1
    if tape:
        for i, j, mat in ((0, 2, material), (2, 3, "reflective"), (3, stop, material)):
            b.shapes.append(P._loft(mat, rings[i:j+1], caps=False))
    else:
        b.shapes.append(P._loft(material, rings[:stop+1]))
    if cuff:
        b.shapes.append(P._loft("belt", rings[stop:]))
    if b.detailed:
        col = 0 if bone.startswith("l") else n//2
        b.shapes.append(P.sweep("belt", [r[col] for r in rings], .0016, 5))
    mark(b, start, bone)


def clothes(b, outfit, helmet, gloves, look, pose):
    woman = look % 2
    size = (.99 if woman else 1.035) + ((look*7 % 11)-5)*.012
    legs, top, glove, shell, shoe = P._outfit_mats(outfit)
    skin, _ = P.LOOKS[look % 4]
    hair = ("hair_dark", "hair_brown", "hair_dark", "hair_grey", "hair_fair")[look % 5]
    work = outfit in ("OFFSHORE", "WORKSHOP", "SITE", "QUAY")
    vest = ("hivis_yellow" if outfit in ("WORKSHOP", "SITE", "OFFICE") else
            "cloth_orange" if outfit in ("OFFSHORE", "QUAY") else None)
    if outfit in ("STREET", "PASSENGER"):
        top = ("cloth_teal", "cloth_wine", "cloth_sage", "cloth_sand", "cloth_navy")[look % 5]
    jacket(b, top, legs, vest, size, woman, work)
    b.limb(skin, "neck", ((.28, .054, .055), (1.0, .052, .056, 0, .008), (1.65, .05, .054, 0, .01)))
    head(b, skin, hair, helmet, shell, look)
    for sign, side in ((1, "l"), (-1, "r")):
        def limb(part, mat, sections, tape=False, cuff=False):
            sleeve(b, side+"_"+part, mat, sections, size, tape, cuff)
        limb("arm", top, [(-.14,.033,.044,0), (-.09,.056,.064,0), (.04,.072,.077,0),
                          (.24,.071,.074,0), (.54,.066,.067,0), (.76,.062,.063,1),
                          (.81,.056,.056,-1), (.88,.063,.064,1), (1,.058,.06,0), (1.12,.04,.04,0)])
        limb("forearm", top, [(-.16,.037,.04,0), (-.04,.057,.058,0), (.15,.062,.061,0), (.35,.06,.062,0),
                               (.46,.055,.057,-1), (.52,.058,.057,1), (.69,.051,.05,1),
                               (.74,.046,.048,-1), (.83,.051,.053,1), (.91,.042,.044,0), (1,.036,.038,0)], work, True)
        limb("thigh", legs, [(-.13,.052,.064,0), (0,.091,.102,0), (.18,.091,.104,0),
                             (.44,.085,.092,0), (.67,.079,.085,0), (.83,.072,.073,-1), (.89,.075,.078,1),
                             (.94,.071,.071,-1), (1,.072,.073,0), (1.12,.04,.045,0)])
        limb("shin", legs, [(-.12,.041,.045,0), (-.015,.071,.072,0), (.18,.072,.079,0),
                            (.31,.072,.079,0), (.54,.065,.069,-1), (.64,.068,.071,1),
                            (.72,.059,.063,-1), (.79,.064,.073,1), (.86,.061,.064,-1),
                            (.92,.066,.07,1), (.96,.058,.06,0)], work)
        start = len(b.shapes)
        P._hand(b, sign, side, glove if gloves else skin, pose.get(side+"_fingers", .35), pose.get(side+"_point", 0))
        mark(b, start, side+"_hand")
        start = len(b.shapes)
        P._shoe(b, side, shoe)
        foot, R, _ = b.sk[side+"_foot"]
        if b.detailed:
            for j in range(5):
                def lace(x):
                    return foot + R @ np.array((x, -.018-.014*j+x*.18, .056-.011*j))
                b.shapes.append(P.sweep("glove_grey" if gloves else "cloth_trousers",
                                        [lace(-.034), lace(0), lace(.034)], .0028, 6))
            b.shapes.append(P._loft("sole_rubber", [P._ellipse(foot+R @ np.array((0, -s, -.044)),
                                                              R[:, 0], R[:, 2], w, h, 16, 3)
                                                     for s,w,h in [(.138,.053,.028), (.17,.051,.026),
                                                                   (.202,.042,.023), (.226,.014,.013)]]))
        mark(b, start, side+"_foot")
