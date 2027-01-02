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
    origin = origin + R @ np.array((0, -.014, -.019))
    width = 1 - .04 * woman + .02 * (look // 4 - 2)
    n = 48 if fine else 16
    start = len(b.shapes)

    def at(x, y, z):
        return origin + R @ (np.array((x * width, y, z * 1.085)) * .001)

    def oval(mat, x, y, z, a, d, h, count=10):
        b.shapes.append(P.ellipsoid(mat, at(x, y, z), a * width * .001, d * .001, h * .001 * 1.085, count, R))

    # Height from jaw, half width, front and back. The underside runs back under the ear.
    stations = np.array([
        (-6, 14, -83, -53), (0, 31, -93, -24), (12, 47, -94, 19),
        (23, 55, -93, 36), (37, 61, -94, 53), (55, 64, -94, 70),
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
        return (6 * bump(32, 102, 20, 10) - 3 * bump(37, 86, 21, 16)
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
    heights = np.unique(np.r_[stations[0], np.arange(24, 132, 4)]) if fine else np.unique(np.r_[stations[0, ::2], 66, 88, 112])
    for z in heights:
        w, f, r = profile(z)
        x = w * np.sin(t)
        y = (r+f)/2 - (r-f)/2 * np.cos(t)
        y += relief(x, z) * np.maximum(0, np.cos(t))
        rows.append(origin + .001*np.column_stack((width*x, y, np.full(n, z*1.085))) @ R.T)
    b.shapes.append(P._loft(skin, rows))
    for sign in (-1, 1):
        oval(skin, sign*74, 0, 93, 10, 17, 29, 12 if fine else 6)
        if not fine:
            for material, half, depth in (("eye_white", 13, 3), ("eye_dark", 5, 5)):
                opening = [[face(sign*(32 + half*u), 102 + h*(1-.85*u*u), depth)
                            for u in (-1, -.5, 0, .5, 1)] for h in (-4, 0, 5)]
                b.shapes.append(P._loft(material, opening, False, False))
            b.shapes.append(P.sweep(hair, [face(sign*x, z, 2) for x, z in
                                          [(16, 116), (32, 121), (51, 115)]], .0028, 5))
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
        b.shapes.append(P.sweep("belt", [face(sign*x, 62, .5) for x in (6, 9, 12)], .00085))
    if fine:
        u = np.linspace(-1, 1, 21)
        def lip(v, offset):
            return [face((27 - 3*woman + look%3)*a, 37 + (4*woman-older)*a*a + v*(1-a*a) - 1.3*math.exp(-(a/.19)**2), offset*(1-a*a)+.5)
                    for a in u]
        b.shapes.append(P._loft("lips", [lip(v, d) for v, d in [(-6, 0), (-3, 2), (0, 1.6), (3, 1.9), (5, 0)]],
                                False, False))
        b.shapes.append(P.sweep("belt", lip(0, 2.2), .00045))
    else:
        b.shapes.append(P.sweep("lips", [face(x, 37 + woman*(x/12)**2, 2) for x in (-24, -12, 0, 12, 24)],
                                .003, 5))
    # Hairline recedes at temples and drops behind the ears. Low bun clears the brim.
    t = np.arange(32 if fine else 12)*2*math.pi/(32 if fine else 12)
    z0 = 103 + 55*np.cos(t) + 10*np.sin(3*t) + 12*older
    z0 += 8*np.cos(5*t + look) - (15 if look % 3 == 2 else 0)*np.cos(2*t)
    rows = []
    for f in (0, .06, .25, .48, .72, .9, 1):
        row = []
        for a, h in zip(t, z0):
            z = h + (226-h)*f
            w, front, back = profile(z)
            extra = (2 if not f else 7 + 1.3*math.sin(21*a+f))
            row.append(at((w+extra)*math.sin(a), (front+back)/2-((back-front)/2+extra)*math.cos(a), z+(5 if helmet else 20)*f))
        rows.append(row)
    b.shapes.append(P._loft(hair, rows, caps=True))
    if fine and not helmet:
        # Comb from an off-centre part towards the temples.
        for j in range(0, len(t), 2):
            path = [row[(j + int(i*math.cos(t[j]))) % len(t)] for i, row in enumerate(rows[:5])]
            b.shapes.append(P.sweep(hair, path, 0, 5, radii=(.0007, .0028, .004, .003, .001)))
    if older and fine:
        # A crease outside each eye, a short descending cheek fold.
        for sign in (-1, 1):
            for x, z, dx, dz in ((45, 99, 9, -4), (19, 61, 11, -21)):
                crease = [face(sign*(x+t*dx), z+t*dz, .4) for t in (0, .35, .7, 1)]
                b.shapes.append(P.sweep(skin, crease, 0, 5, radii=(.0002, .0012, .001, .0002)))
    if woman:
        if helmet or look%3:
            oval(hair, 0, 100, 79, 45, 37, 39, 16 if fine else 8)
        else:
            oval(hair, 0, 61, 71, 79, 50, 93, 18 if fine else 8)
    if helmet:
        # Drawn shell with a pressed rim and a swept peak over the eyes.
        X, Y, Z = R.T
        c = origin + .003*Y + .017*Z
        def dome(z, x, y, shift=0):
            return P._ellipse(c + (z + max(0, z-151)*.16)*.001*Z + shift*.001*Y, X, Y, x*.001, y*.001, 32 if fine else 12)
        b.shapes.append(P._loft(shell, [dome(*s) for s in [(142, 104, 124), (146, 106, 126), (151, 103, 123),
                                                          (177, 101, 120), (211, 91, 109), (238, 70, 88),
                                                          (251, 45, 62), (255, 18, 30)]]))
        b.shapes.append(P._loft(shell, [dome(*s) for s in [(140, 103, 123), (137, 113, 151, -19),
                                                          (141, 113, 151, -19), (146, 104, 123)]]))
        if fine:
            for x in (-30, 30):
                path = [c + X*x*.001 + Y*y*.001 + Z*(z + (z-151)*.16)*.001 for y, z in
                        [(-104, 201), (-83, 231), (-54, 249), (0, 254), (54, 249), (83, 231), (104, 201)]]
                b.shapes.append(P.sweep(shell, path, .005))
    mark(b, start, "head")


def jacket(b, top, legs, vest, size, woman, work):
    """Tape, pockets, seams and zip all follow the cut of the same cloth."""
    start = len(b.shapes)
    fine = b.detailed
    n = 36 if fine else 24
    a = np.arange(n)*2*math.pi/n
    # Extra fullness at the hip and chest, with ease at the hem.
    stations = [
        ("pelvis", -.73, .055, .061, .003), ("pelvis", -.46, .14, .093, .004),
        ("pelvis", -.14, .172, .107, .004), ("pelvis", -.05, .177, .116, .003),
        ("pelvis", .02, .189, .135, .003), ("pelvis", .32, .187, .135, .003),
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
        # Continuous shoulder tapes, following the slope to the shoulder crest.
        for s in (-1, 1):
            tip = b.bone_point("chest", 1.012, s*.104, .003)
            across = b.sk["chest"][1][:, 0] * s*.027
            def half(col):
                patch = rings[14:16, [(col+i*s)%n for i in (-1, 0, 1)]]
                return patch + .037*(patch-rings[14:16].mean(axis=1, keepdims=True))
            if fine:
                b.shapes.append(P._loft("reflective", [*half(s*3), [tip-across, tip, tip+across],
                                                      *half(18-s*3)[::-1, ::-1]], False, False))
        for low in (6, 8):
            panel("reflective", low, low+1, gap=.018)
        for col in (3, -3, 15, 21):
            panel("reflective", 9, 14 if fine else 15, col-1, col+1, .037)
    if vest or top != "cloth_shirt":
        # Follow the front seam from the hem through every change of slope.
        seam = panel("belt", 4, 16, -1, 1, .022)
        # Narrow the placket to 20 mm.
        placket = seam[:, 1:2] + .32*(seam-seam[:, 1:2])
        b.shapes[-1] = P._loft("belt", placket, False, False)
        line = seam[:, 1] + (seam[:, 1] - rings[4:17].mean(axis=1))*.012
        b.shapes.append(P.sweep("zip", line, .003, 8 if fine else 5))
        b.shapes.append(P.sweep("zip", [line[-3], line[-3]+np.array([.007, -.008, -.032])], .005))
        for s in (-1, 1):
            if not vest:
                b.shapes.append(P.sweep("belt", rings[5:9, s*5], .004))
                continue
            col = 4*s
            pocket = panel(top, 11, 13, col-2, col+2, .061)
            panel("belt", 12, 13, col-2, col+2, .083)
            if not fine:
                continue
            b.shapes.append(P.sweep("zip", pocket[1], .0012))
            b.shapes.append(P.sweep("belt", rings[4:15, s*9], .002))
    if fine and top == "cloth_shirt" and not vest:
        for i in (10, 11, 12, 13, 14, 15):
            b.shapes.append(P.ellipsoid("zip", rings[i, 0], .005, .004, .005, 6))
        panel(top, 11, 13, 2, 5, .035)
    mark(b, start, "spine")
    if work:
        b.limb("belt", "neck", [(-.24, .093, .093), (.25, .085, .087), (.74, .075, .078)])
        b.limb("belt", "neck", [(.68, .076, .080), (.78, .076, .080)], caps=False)
    else:
        b.limb(top, "neck", [(-.17, .087, .083), (.28, .075, .075), (.45, .072, .074)])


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
        radius = scale + .024*np.sin(5*a+3*t) + fold*.038*np.cos(2*a+9*t) + .018*np.sin(3*a+17*t)
        skew = fold*.006*np.cos(a+4*t) + .006*np.cos(2*a+7*t)
        rings.append(h + t*(end-h) + np.outer(radius*w*np.cos(a), X) +
                     np.outer(radius*d*np.sin(a), Y) + np.outer(skew, Z))
    stop = len(rings)-2 if cuff else len(rings)-1
    if tape:
        first = 3 if bone.endswith("_shin") else 2
        for i, j, mat in ((0, first, material), (first, first+1, "reflective"), (first+1, stop, material)):
            b.shapes.append(P._loft(mat, rings[i:j+1], caps=False))
    else:
        b.shapes.append(P._loft(material, rings[:stop+1]))
    if cuff:
        b.shapes.append(P._loft("belt", rings[stop:]))
    if b.detailed:
        col = 0 if bone.startswith("l") else n//2
        b.shapes.append(P.sweep(material if material == "cloth_shirt" else "belt",
                                [r[col] for r in rings], .0016, 5))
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
    if b.far:
        distant(b, legs, top, vest, size, skin, hair, shell if helmet else None, glove if gloves else skin, shoe)
        return
    jacket(b, top, legs, vest, size, woman, work)
    b.limb(skin, "neck", ((.18, .066, .066), (.9, .055, .061, 0, .002), (1.55, .051, .056, 0, .003)))
    head(b, skin, hair, helmet, shell, look)
    for sign, side in ((1, "l"), (-1, "r")):
        def limb(part, mat, sections, tape=False, cuff=False):
            sleeve(b, side+"_"+part, mat, sections, size, tape, cuff)
        limb("arm", top, [(-.17,.017,.024,0), (-.125,.046,.054,0), (-.06,.062,.067,0), (.04,.072,.077,0),
                          (.24,.071,.074,0), (.54,.066,.067,0), (.76,.062,.063,1),
                          (.81,.056,.056,-1), (.88,.063,.064,1), (1,.058,.06,0), (1.05,.053,.054,0), (1.13,.027,.03,0)])
        limb("forearm", top, [(-.16,.037,.04,0), (-.04,.057,.058,0), (.15,.062,.061,0), (.35,.06,.062,0),
                               (.46,.055,.057,-1), (.52,.058,.057,1), (.69,.051,.05,1),
                               (.74,.046,.048,-1), (.83,.051,.053,1), (.91,.042,.044,0), (1,.036,.038,0)], work, True)
        limb("thigh", legs, [(-.13,.052,.064,0), (0,.091,.102,0), (.18,.091,.104,0),
                             (.44,.085,.092,0), (.67,.079,.085,0), (.83,.072,.073,-1), (.89,.075,.078,1),
                             (.94,.071,.071,-1), (1,.072,.073,0), (1.06,.064,.067,0), (1.135,.028,.03,0)])
        limb("shin", legs, [(-.135,.027,.033,0), (-.07,.062,.066,0), (-.015,.071,.072,0), (.18,.072,.079,0),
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
            for j in range(4):
                def lace(x):
                    return foot + R @ np.array((x, -.04-.016*j+x*.23, .035-.009*j-10*x*x))
                b.shapes.append(P.sweep("glove_grey" if gloves else "cloth_trousers",
                                        [lace(-.034), lace(0), lace(.034)], .0028, 6))
            b.shapes.append(P._loft("sole_rubber", [P._ellipse(foot+R @ np.array((0, -s, -.044)),
                                                              R[:, 0], R[:, 2], w, h, 16, 3)
                                                     for s,w,h in [(.135,.053,.034), (.165,.053,.034),
                                                                   (.192,.049,.03), (.215,.036,.021), (.226,.012,.009)]]))
        mark(b, start, side+"_foot")


def distant(b, legs, top, vest, size, skin, hair, shell, hands, shoes):
    """Silhouette and colour blocks beyond the far cut. No hidden or nested layers."""
    b.multi(legs, P._TORSO[:4], n=8, scale=size)
    b.multi(vest or top, P._TORSO[3::2], n=8, scale=size*1.04)
    if vest:
        b.limb("reflective", "spine", [(.08,.182,.134), (.34,.18,.134)], n=8, scale=size, caps=False)
    b.limb(skin, "neck", [(0,.058,.06),(1.6,.05,.06)], n=6)
    b.limb(skin, "head", [(-.08,.04,.058,0,-.045), (.26,.072,.088,0,-.025),
                          (.68,.076,.098,0,-.01), (.96,.055,.07)], n=8)
    b.limb(shell or hair, "head", [(.65,.112,.14,0,-.017), (.79,.102,.127), (1.17,.071,.089), (1.29,.03,.04)]
           if shell else [(.53,.079,.095), (.79,.081,.099), (1.155,.041,.054)], n=8)
    for s in ("l_", "r_"):
        b.limb(top, s+"arm", [(-.12,.045,.055), (.08,.071,.075), (1.12,.053,.058)], n=6, scale=size)
        b.limb(top, s+"forearm", [(-.09,.057,.06), (.28,.06,.062), (1,.038,.042)], n=6, scale=size)
        b.limb(hands, s+"hand", [(-.06,.023,.038), (.51,.025,.048), (.88,.019,.035,-.03 if s=="l_" else .03,0)], n=6)
        b.limb(legs, s+"thigh", [(-.06,.091,.105), (.4,.084,.093), (1.07,.061,.061)], n=8, scale=size)
        b.limb(legs, s+"shin", [(-.06,.061,.061), (.29,.072,.079), (.96,.062,.066)], n=8, scale=size)
        P._shoe(b, s[0], shoes)
