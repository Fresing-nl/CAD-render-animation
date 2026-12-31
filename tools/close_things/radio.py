"""1034a - a truck's CB radio with its hand microphone. Sizes in mm.

Made as the real ones: a chassis with a cover folded from 1 mm steel and four screws, a moulded front with a window for the meter and one for
the channel number, turned-in knobs with a flat spring on the pot's shaft, a four-pin microphone socket with its nut; a U bracket of 2 mm
steel with two thumb screws; a hand microphone of two half shells whose round stud hangs in a slotted steel clip; a coiled cord with a
moulded strain relief at both ends. Sources: tasks/1034/a/REF.md. x = right, -y = to the driver, z = up.
"""
import math

import numpy as np

import kit as K
import looks as L

# ------------------------------------------------------------ sizes
W, H, D = 156., 51., 178.             # case, without knobs
BEZEL = 15.                           # depth of the moulded front
SHEET = 1.0
TILT = 9.                             # degrees, held by the thumb screws
BRACKET_T, BRACKET_D = 2.0, 30.
MIC = (61., 88., 27.)                 # width, height, depth of the hand microphone
STUD_R, STUD_NECK = 6.2, 3.6          # the stud on its back
CORD, COIL_R, COIL_PITCH = 4.3, 6.4, 4.9
NUMBER = "19"

FRONT = np.array(((1., 0, 0, 0), (0, 0, -1., 0), (0, 1., 0, 0), (0, 0, 0, 1)))      # drawn on the front: x right, y up, z to the driver


def seven(text, size, shape="on"):
    """Seven-segment figures; the dark ones stay visible as in the real display."""
    h, w, t = size, size * .56, size * .115
    segs = {"a": ((0, h), (w, h)), "b": ((w, h), (w, h / 2)), "c": ((w, h / 2), (w, 0)), "d": ((0, 0), (w, 0)), "e": ((0, h / 2), (0, 0)), "f": ((0, h), (0, h / 2)), "g": ((0, h / 2), (w, h / 2))}
    use = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
    out = []
    for i, ch in enumerate(text):
        for k, (a, b) in segs.items():
            if (k in use[ch]) != (shape == "on"):
                continue
            a, b = np.array(a, float), np.array(b, float)
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array((-d[1], d[0]))
            a, b = a + d * t * .62, b - d * t * .62
            q = np.array((a, a + d * t / 2 + n * t / 2, b - d * t / 2 + n * t / 2, b, b - d * t / 2 - n * t / 2, a + d * t / 2 - n * t / 2))
            q[:, 0] += q[:, 1] * .12 + i * (w + size * .34)
            out.append(K.plate([q[::-1]], .25))
    g = K.join(out)
    return g.move(x=-(len(text) * w + (len(text) - 1) * size * .34) / 2, y=-h / 2)


def knob(r, h, flutes=24, skirt=0.):
    """A moulded knob: skirt, grip with flutes, a domed cap; standing on z = 0."""
    n = K.level(flutes * 6, 36, 12)
    prof = [(r + skirt, .6), (r + skirt, 1.6), (r + skirt * .55, 2.6), (r, 3.4), (r * .985, h * .5), (r * .96, h - 1.4), (r * .93, h - .5), (r * .86, h), (r * .78, h + .05), (r * .76, h - .5), (0, h - .5)]
    a = np.arange(n) * 2 * math.pi / n
    p = np.array(prof)
    m = len(p)
    v = np.zeros((n, m, 3))
    for j, (q, z) in enumerate(p):
        k = q - (.55 if 3 <= j <= 6 else .3 if j == 7 else 0) * (np.clip(np.cos(a * flutes) * 1.6, -1, 1) * .5 + .5) * (0 if K.LEVEL else 1)
        v[:, j] = np.c_[k * np.cos(a), k * np.sin(a), np.full(n, z)]
    f = [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 2)]
    f += [tuple(i * m + m - 2 for i in range(n))]
    keep = v.reshape(-1, 3)
    return K.outward(K.Geo(keep, f))


def shell(outline, layers):
    """A moulded half shell: the outline drawn in at every height. ``layers`` = (height, how far in)."""
    o = np.asarray(outline, float)
    n = len(o)
    t = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nn = np.c_[t[:, 1], -t[:, 0]]
    if (nn * (o - o.mean(0))).sum() < 0:
        nn = -nn
    v = [np.c_[o - nn * i, np.full(n, z)] for z, i in layers]
    f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(v) - 1) for i in range(n)]
    f.append(tuple(range((len(v) - 1) * n, len(v) * n)))
    return K.Geo(np.vstack(v), f)


def mic_outline(n=120):
    w, h, _ = MIC
    p = K.loop(np.array(((-w * .40, -h / 2), (w * .40, -h / 2), (w / 2, h * .10), (w * .485, h / 2), (-w * .485, h / 2), (-w / 2, h * .10))), (13, 13, 40, 11, 11, 40), K.level(7, 18, 40))
    return K.even(np.vstack((p, p[:1])), K.level(n, 48, 20), True)


def microphone(mats, parent):
    """Its grille looks along +z, up is +y; the stud's neck is at (0, 14) on its back."""
    body, soft, steel, white, dark = mats
    w, h, d = MIC
    o = mic_outline()
    front = shell(o, [(.25, .25), (.5, 0), (d * .30, .1), (d * .42, .9), (d * .48, 2.2), (d * .515, 4.2), (d * .53, 6.6)])
    back = shell(o, [(-.25, .25), (-.5, 0), (-d * .20, .1), (-d * .34, 1.2), (-d * .41, 3.0), (-d * .45, 6.), (-d * .465, 9.5)])
    f = K.add("mic front shell", K.outward(front), body, smooth=40, parent=parent)
    K.add("mic back shell", K.outward(back), body, smooth=40, parent=parent)
    zt = d * .53
    # the grille: a sunk field with ribs over a dark cloth
    gx, gy, gw, gh = 0., 13., 41., 45.
    K.cut(f, K.plate([K.rect(gw, gh, 5.)], 6).move(gx, gy, zt))
    for m in (body,):
        f.data.materials.clear()
        f.data.materials.append(m)
    f.data.shade_smooth()
    f.data.set_sharp_from_angle(angle=math.radians(34))
    K.add("mic cloth", K.plate([K.rect(gw - .4, gh - .4, 5.)], .5).move(gx, gy, zt - 2.8), dark, smooth=0, parent=parent)
    ribs = []
    for i in range(9):
        y = gy - gh / 2 + 4.1 + i * (gh - 8.2) / 8
        half = gw / 2 - (.2 if 0 < i < 8 else 1.4)
        sec = np.array(((-1.35, -1.6), (1.35, -1.6), (1.05, .55), (.6, .95), (-.6, .95), (-1.05, .55)))
        x = np.array((-half, half))
        ribs.append(K.sweep(np.c_[x, np.full(2, y), np.full(2, zt - 1.2)], sec[:, ::-1] * (1, 1), up=(0, 1, 0)))
    K.add("mic ribs", K.outward(K.join(ribs)), body, smooth=20, bevel=(.15, 1), parent=parent)
    # talk key on its left, in a slot with a dark gap
    key = K.block(5.2, 31, 12.5, 1.8, 3)
    key.v[:, 0] -= 1.6 * np.clip(1 - np.abs(key.v[:, 1]) / 15, 0, 1) ** .6
    K.add("talk key gap", K.block(1.6, 33.4, 14.2, .6).move(-w / 2 + .3, 12, -.4), dark, smooth=0, parent=parent)
    K.add("talk key", key.move(-w / 2 - .6, 12, -.4), soft, smooth=40, parent=parent)
    for i in range(3 if K.LEVEL == 0 else 0):
        K.add("key rib", K.block(1., 1.1, 9.6, .4, 2).move(-w / 2 - 4.6 + .25 * abs(i - 1), 12 + (i - 1) * 3.4, -.4), soft, smooth=40, parent=parent)
    # screws and the stud on its back
    down = K.look((0, 0, -1), (0, 0, 0))
    for x, y in ((-19, 33), (19, 33), (-16, -34), (16, -34)):
        K.add("mic screw", K.screw(2.9, "pan").at(K.look((0, 0, -1), (x, y, -d * .40))), steel, smooth=30, parent=parent)
    stud = K.lathe([(STUD_NECK, -2), (STUD_NECK, 3.2), (STUD_R - .5, 3.3), (STUD_R, 3.9), (STUD_R - .2, 5.4), (STUD_R * .7, 6.2), (0, 6.5)], 36)
    K.add("mic stud", stud.at(K.look((0, 0, -1), (0, 14, -d * .465))), steel, smooth=40, parent=parent)
    # strain relief: ribbed rubber
    pr = [(4.9, 3), (4.9, 0)]
    for i in range(6):
        z = -1.2 - i * 3.6
        r = 4.7 - i * .33
        pr += [(r, z), (r, z - 1.9), (r - 1.1, z - 2.2), (r - 1.1, z - 3.3)]
    pr += [(2.6, -24), (2.2, -25.)]
    K.add("mic strain relief", K.outward(K.lathe(pr[::-1], 24)).turn("X", -90).move(0, -h / 2 + 1, -1), soft, smooth=45, parent=parent)


def cord(path, ends, seed, black):
    """Straight tail, coil, straight tail along ``path`` (mm). ends = the tails' lengths. The coil is wider where it hangs slack."""
    p = K.curve(np.array(path), 900)
    s = K.lengths(p)
    a, b = np.searchsorted(s, ends[0]), np.searchsorted(s, s[-1] - ends[1])
    mid = p[a:b]
    q = K.coil(mid, COIL_R, CORD, COIL_PITCH, per=16, uneven=.13)
    u = np.linspace(0, 1, len(q))
    rng = np.random.default_rng(seed)
    # the first and last turn come in to the cord's middle
    ax = np.stack([np.interp(u, np.linspace(0, 1, len(mid)), mid[:, i]) for i in range(3)], 1)
    k = np.clip(np.minimum(u, 1 - u) * len(q) / 16, 0, 1)
    k = k * k * (3 - 2 * k)
    slack = 1 + .05 * np.sin(u * 23 + rng.uniform(0, 6)) + .04 * np.sin(u * 61)
    q = ax + (q - ax) * (k * slack)[:, None]
    step = K.level(14, 5, 3)
    line = np.vstack((p[:a:step], q, p[b::step], p[-1:]))
    keep = np.r_[True, np.linalg.norm(np.diff(line, axis=0), axis=1) > .3]
    line = line[keep]
    for _ in range(2):
        line[1:-1] = line[1:-1] * .6 + (line[:-2] + line[2:]) * .2
    K.add("cord", K.tube(line, CORD / 2, K.level(9, 6, 4)), black, smooth=180)


def build(mic="hung", tilt=TILT, seed=6, lit=1., drop=0.):
    root = K.begin("CB radio")
    coatb = L.paint("black crinkle coat", (.019, .0175, .016), rough=.36, peel=.09, chips=.35, dust=.16, coat=.0)
    body = L.plastic("moulded front", (.021, .022, .025), rough=.52, grain=.42, depth=.016, dust=.24)
    soft = L.rubber("soft plastic", (.013, .013, .014), rough=.55, dust=.16)
    pvc = L.rubber("cord", (.007, .007, .0075), rough=.27, dust=.14, grain=1.2, depth=.006)
    knobm = L.plastic("knobs", (.008, .008, .009), rough=.28, grain=.5, depth=.006, dust=.45)
    micm = L.plastic("mic shell", (.030, .029, .028), rough=.40, grain=.62, depth=.045, shine=.6, dust=.2)
    steel = L.metal("nickel plate", (.62, .60, .56), .2, pits=.1, dust=.2)
    blackz = L.metal("black zinc", (.055, .055, .06), .33, dust=.3)
    alu = L.metal("turned aluminium", (.68, .68, .69), .24, brushed=.01, dust=.15)
    white = L.ink("white print", (.72, .72, .69))
    redink = L.light("red print", (.75, .03, .015), .9 * lit)
    dark = L.plastic("dark inside", (.004, .004, .004), rough=.8, grain=.6, depth=.02, dust=.0)
    face = L.light("meter face", (1., .80, .50), 1.15 * lit)
    ledr = L.light("lit segments", (1., .016, .004), 4.2 * lit)
    off = L.plastic("dark segments", (.10, .030, .022), rough=.4, depth=0)
    green = L.light("green lamp", (.12, 1., .16), 4. * lit)
    window = L.glass("window", (.97, .97, .97), rough=.01)
    smoke = L.glass("red window", (.80, .16, .12), rough=.02)
    case = K.pivot("case", (0, 0, 0))
    cz = H / 2 + 14                    # the case's middle over what the bracket stands on
    case.location = (0, 0, cz * .001)
    case.rotation_euler[0] = math.radians(-tilt)
    y0 = -D / 2                        # the front face
    # the case turns about the thumb screws
    A = lambda g, x=0, y=0, z=0: g.at(FRONT).move(x, y0 - z, y)
    # ---- the cover: folded steel, open at the front, a joggled seam low at the sides
    r = 2.0
    prof = np.array(((W / 2 - 1, -H / 2 + 7), (W / 2 - 1, H / 2 - 1), (-W / 2 + 1, H / 2 - 1), (-W / 2 + 1, -H / 2 + 7)))
    prof2 = np.array(((-W / 2 + 1.9, H / 2 - 12), (-W / 2 + 1.9, -H / 2 + 1.), (W / 2 - 1.9, -H / 2 + 1.), (W / 2 - 1.9, H / 2 - 12)))
    for nme, pp in (("cover", prof), ("chassis", prof2)):
        q = K.fillet(np.c_[pp[:, 0], np.zeros(4), pp[:, 1]], r, K.level(15, 30, 90))
        ys = (-D / 2 + BEZEL + (.9 if nme == "cover" else -2), D / 2 - (0 if nme == "cover" else .8))
        n = len(q)
        v = np.vstack((q + (0, ys[0], 0), q + (0, ys[1], 0)))
        g = K.Geo(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
        ob = K.add(nme, g, coatb, smooth=30, solid=(SHEET, 0), bevel=(.18, 2, 50), parent=case)
        if nme == "cover" and K.LEVEL < 2:
            # punched louvres over the output stage, both sides
            slots = K.join([K.plate([K.rect(2.6, 20, 1.29)], 12).move(-58 + i * 6.4, 34, H / 2) for i in range(19)])
            K.cut(ob, slots)
            ob.data.shade_smooth()
            ob.data.set_sharp_from_angle(angle=math.radians(30))
    K.add("inside", K.block(W - 6, D - BEZEL - 8, H - 7).move(0, 4, 0), dark, smooth=0, parent=case)
    for sx in (-1, 1):
        for y in (-52, 62):
            K.add("cover screw", K.screw(3, "pan").at(K.look((sx, 0, 0), (sx * (W / 2 - .5), y, -H / 2 + 13))), blackz, smooth=30, parent=case)
    # ---- back: plate, aerial socket with its plug, supply leads
    K.add("back plate", K.plate([K.rect(W - 5, H - 5, 1.5)], 1.5).at(FRONT).move(0, D / 2 - 3, 0), steel, smooth=0, parent=case)
    K.add("speaker jack", K.lathe([(5.4, 0), (5.4, 1.6), (4.6, 2.2), (3.2, 2.2), (1.9, 1.2), (1.9, -4), (0, -4)], 28).at(K.look((0, 1, 0), (62, D / 2 - 2.4, 4))), blackz, smooth=35, parent=case)
    BACK = np.array(((-1., 0, 0, 0), (0, 0, 1., D / 2 - 2.2), (0, 1., 0, 0), (0, 0, 0, 1)))
    if K.LEVEL == 0:
        K.add("back print", K.join([K.letters(t, 2.2, .05, bold=.02).move(x, y, 0) for t, x, y in (("ANTENNA 50 OHM", -28, 15.5), ("EXT. SPEAKER", -62, 12.5), ("13.8 V DC", 42, 3.5))]).at(BACK), dark, smooth=0, parent=case)
        for x, z in ((-70, 19), (70, 19), (-70, -19), (70, -19)):
            K.add("back screw", K.screw(3, "pan").at(K.look((0, 1, 0), (x, D / 2 - 2.3, z))), blackz, smooth=30, parent=case)
    so = K.lathe([(9.2, 0), (9.2, 2), (7.9, 2.2)] + [(7.9 - (.45 if i % 2 else 0), 2.4 + i * .45) for i in range(18)] + [(7.6, 11), (5.6, 11), (5.6, 4), (0, 4)], 32)
    plug = K.lathe([(9.3, 6), (9.3, 6.6), (9.0, 7.)] + [(9.4 if i % 2 else 9.0, 7.6 + i * .7) for i in range(16)] + [(8.8, 19.4), (7.4, 20.2), (7.0, 21), (7., 30), (5.4, 31.5), (3, 31.8)], 36)
    back = K.look((0, 1, 0), (28, D / 2 - 2, 4))
    K.add("aerial socket", so.at(back), steel, smooth=35, parent=case)
    K.add("aerial plug", plug.at(back), steel, smooth=35, parent=case)
    K.add("aerial lead", K.tube(K.curve(np.array(((28, D / 2 + 28, 4), (28, D / 2 + 46, 3), (22, D / 2 + 70, -10), (6, D / 2 + 84, -26), (-30, D / 2 + 90, -34 - 0))), 60), 2.5, 14), soft, smooth=180, parent=case)
    red = L.plastic("red lead", (.36, .012, .012), rough=.4, depth=0)
    for i, m in enumerate((red, soft)):
        K.add("supply lead", K.tube(K.curve(np.array(((-44 + i * 3.4, D / 2 - 4, -6), (-44 + i * 3.6, D / 2 + 18, -7), (-50 + i * 4, D / 2 + 46, -18), (-62 + i * 3.2, D / 2 + 74, -34 + i))), 50), 1.55, 12), m, smooth=180, parent=case)
    K.add("grommet", K.lathe([(6.4, 0), (6.4, 2), (5, 3), (4, 3.2), (4, 0)], 28).at(K.look((0, 1, 0), (-42.3, D / 2 - 2.6, -6))), soft, smooth=40, parent=case)
    # ---- the moulded front
    mx, my, mw, mh = -46., 9.5, 40., 17.          # meter
    dx, dy, dw, dh = 3.5, 9.5, 31., 19.           # channel display
    sx_, sy_ = -63.5, -13.                        # microphone socket
    outline = K.rect(W, H, 4.5, K.level(9, 30, 90))
    holes = [K.rect(mw, mh, 1.6)[::-1], K.rect(dw, dh, 1.6)[::-1]]
    holes[0] = holes[0] + (mx, my)
    holes[1] = holes[1] + (dx, dy)
    # speaker slots at the right
    sl = [K.rect(20, 2.3, 1.1)[::-1] + (62.5, -16.5 + i * 4.7) for i in range(8)] if K.LEVEL < 2 else []
    g = K.plate([outline] + holes + sl, BEZEL, 1.6, 3)
    g.v[:, 2] -= g.v[:, 2].max()
    K.add("front", A(g), body, smooth=35, parent=case)
    K.add("speaker cloth", A(K.plate([K.rect(27, 42, 1)], .6), 62.5, 0, -4.4), dark, smooth=0, parent=case)
    # a fine raised line round the windows and the lower field
    line = K.loop(np.array(((-73.5, -22), (-73.5, -2.6), (46.5, -2.6), (46.5, -22))), 2.5, 15)
    line = K.even(np.vstack((line, line[:1])), 160, True)
    K.add("field line", A(K.tube(np.c_[line, np.zeros(160)], .32, 8, closed=True), 0, 0, 0), body, smooth=180, parent=case)
    # meter: lit card, scale, needle, clear window
    K.add("meter card", A(K.plate([K.rect(mw - .3, mh - .3, 1.4)], .5), mx, my, -5.), face, smooth=0, parent=case)
    if K.LEVEL < 2:
        piv = np.array((mx, my - 21.6))
        arc = lambda R, a0, a1, wd, n=40: K.plate([np.vstack((np.array([(math.sin(a) * R, math.cos(a) * R) for a in np.linspace(a0, a1, n)]), np.array([(math.sin(a) * (R + wd), math.cos(a) * (R + wd)) for a in np.linspace(a1, a0, n)])))[::-1]], .06)
        mk = lambda gg: gg.at(FRONT).move(piv[0], y0 + 4.6, piv[1])
        inkb = L.ink("scale print", (.02, .02, .02))
        a9, a30 = .16, .56
        prt = [arc(23.4, -.62, a9, .35)]
        redp = [arc(23.1, a9, a30, 1.1)]
        for i, t in enumerate(("1", "3", "5", "7", "9")):
            a = -.60 + i * (a9 + .60) / 4
            for m_ in ((0, 1.5),) if i == 4 else ((0, 1.5), ((a9 + .6) / 8, .9)):
                q = a + m_[0]
                prt.append(K.block(.28, m_[1], .06).turn("Z", -math.degrees(q)).move(math.sin(q) * (23.4 + m_[1] / 2 + .3), math.cos(q) * (23.4 + m_[1] / 2 + .3)))
            prt.append(K.letters(t, 2.1, .06, bold=.03).turn("Z", -math.degrees(a)).move(math.sin(a) * 27.3, math.cos(a) * 27.3))
        for t, a in (("+20", .33), ("+40", .52)):
            redp.append(K.letters(t, 1.8, .06, bold=.03).turn("Z", -math.degrees(a)).move(math.sin(a) * 27.0, math.cos(a) * 27.0))
        prt.append(K.letters("S", 2.2, .06, bold=.05).move(-17., 20.4))
        prt.append(K.letters("RF", 1.9, .06, bold=.03).move(-16.6, 16.4))
        for i in range(7):
            a = -.5 + i * .15
            prt.append(K.block(.22, .9, .06).turn("Z", -math.degrees(a)).move(math.sin(a) * 19.4, math.cos(a) * 19.4))
        prt.append(arc(18.6, -.52, .42, .22))
        K.add("scale", mk(K.join(prt)), inkb, smooth=0, parent=case)
        K.add("scale red", mk(K.join(redp)), redink, smooth=0, parent=case)
        a = -.34
        nd = K.block(.32, 15.5, .3).move(0, 18.2).turn("Z", -math.degrees(a))
        K.add("needle", nd.at(FRONT).move(piv[0], y0 + 3.9, piv[1]), redink, smooth=0, parent=case)
    K.add("meter window", A(K.plate([K.rect(mw - .1, mh - .1, 1.5)], 1.5, .25, 2), mx, my, -1.6), window, smooth=30, parent=case)
    # channel display
    K.add("display back", A(K.plate([K.rect(dw - .2, dh - .2, 1.4)], .6), dx, dy, -6.), dark, smooth=0, parent=case)
    K.add("figures lit", A(seven(NUMBER, 12.4), dx, dy, -5.), ledr, smooth=0, parent=case)
    if K.LEVEL == 0:
        K.add("figures dark", A(seven(NUMBER, 12.4, "off"), dx, dy, -5.1), off, smooth=0, parent=case)
    K.add("display window", A(K.plate([K.rect(dw - .1, dh - .1, 1.5)], 1.5, .25, 2), dx, dy, -1.6), smoke, smooth=30, parent=case)
    # two small lamps
    for x, m in ((24.2, green), (24.2, redink)):
        K.add("lamp", A(K.lathe([(1.5, 0), (1.5, .6), (1.1, 1.3), (0, 1.6)], 20), x, 15.5 if m is green else 7.5, -.4), m, smooth=60, parent=case)
        K.add("lamp ring", A(K.lathe([(1.6, -.3), (1.6, .5), (1.9, .8), (2.3, .6), (2.4, -.1)], 24), x, 15.5 if m is green else 7.5, 0), steel, smooth=60, parent=case)
    # knobs: off/volume, squelch, channel
    kn = [(-38., -14.3, 5.9, 13., 18, -150), (-14., -14.3, 5.9, 13., 18, 35), (34., 9.2, 9.6, 15., 30, 20), (10., -14.3, 5.9, 13., 18, 80)]
    for x, y, rr, h, fl, a in kn:
        K.add("knob", A(knob(rr, h, fl, skirt=1.5), x, y, .4), knobm, smooth=42, parent=case)
        K.add("knob cap", A(K.lathe([(rr * .75, h - .55), (rr * .74, h - .2), (rr * .70, h - .05), (0, h - .02)], 48), x, y, .4), alu, smooth=40, parent=case)
        c = K.block(.9, rr * .62, .35, .1, 1).move(0, rr * .46, h + .1).turn("Z", -a)
        K.add("knob mark", A(c, x, y, .4), white, smooth=0, parent=case)
        c = K.block(.9, .35, 8.5, .1, 1).move(0, rr * .985, h * .55).turn("Z", -a)
        K.add("knob mark", A(c, x, y, .4), white, smooth=0, parent=case)
    # push keys
    for i, x in enumerate((31., 41.)):
        K.add("key frame", A(K.plate([K.rect(8.6, 6.2, 1.2), K.rect(7.2, 4.8, .7)[::-1]], .9, .2, 2), x, -13.4, .3), body, smooth=35, parent=case)
        K.add("key", A(K.block(6.8, 4.4, 4.4, .7, 3), x, -13.4, .6 if i else 1.5), soft, smooth=40, parent=case)
    # print
    if K.LEVEL == 0:
        t = [("MIC", -63.5, -1.0 - .2, 1.6), ("OFF  VOLUME", -38, -4.35, 1.5), ("SQUELCH", -14, -4.35, 1.5), ("RF GAIN", 10, -4.35, 1.5), ("CH 9", 31, -8.4, 1.6), ("ANL", 41, -8.4, 1.6), ("CHANNEL", 34., -.9 + 22.6, 1.7), ("RX", 24.2, 12.2, 1.4), ("TX", 24.2, 4.2, 1.4),
             ("40 CHANNEL MOBILE TRANSCEIVER", -31.5, 21.2, 1.55)]
        t[0] = ("MIC", -50.6, -4.35, 1.5)
        g = [K.letters(a, s, .05, bold=.02, spacing=1.06).move(x, y, .02) for a, x, y, s in t]
        for x, y, rr, *_ in kn:
            if y < 0:
                for i in range(11):
                    a = math.radians(-150 + 30 * i)
                    g.append(K.block(.24, 1.0 if i % 5 == 0 else .6, .05).turn("Z", -math.degrees(a)).move(x + math.sin(a) * (rr + 2.8), y + math.cos(a) * (rr + 2.6), .02))
        K.add("print", A(K.join(g)), white, smooth=0, parent=case)
    # ---- microphone socket and plug
    sock = K.lathe([(9.2, -.2), (9.2, .7), (8.7, 1.), (8.1, 1.)] + [(8.1 - (.35 if i % 2 else 0), 1.2 + i * .4) for i in range(8)] + [(7.6, 4.5), (6.6, 4.5), (6.6, 1.2), (0, 1.2)], 40)
    K.add("mic socket", A(sock, sx_, sy_), steel, smooth=35, parent=case)
    nurl = K.level(48, 16, 8)
    a = np.arange(nurl * 2) * math.pi / nurl
    ring = np.c_[np.cos(a), np.sin(a)] * (9.3 + .28 * (np.arange(nurl * 2) % 2))[:, None]
    nut = K.sweep(np.array(((0, 0, 2.6), (0, 0, 3.2), (0, 0, 11.4), (0, 0, 12.))), ring, size=(.95, 1, 1, .95), up=(0, 1, 0))
    K.add("plug nut", A(nut, sx_, sy_), steel, smooth=25, parent=case)
    K.add("plug body", A(K.lathe([(8.2, 11), (8.2, 13.2), (7.4, 14), (7.2, 25), (6.4, 26.2), (4.6, 26.6)], 32), sx_, sy_), steel, smooth=35, parent=case)
    pr = [(4.6, 25)]
    for i in range(5):
        pr += [(4.5 - i * .3, 26.8 + i * 3.2), (4.5 - i * .3, 28.6 + i * 3.2), (3.6 - i * .22, 28.9 + i * 3.2), (3.6 - i * .22, 29.8 + i * 3.2)]
    pr += [(2.3, 43.)]
    K.add("plug strain relief", A(K.lathe(pr, 24), sx_, sy_), soft, smooth=45, parent=case)
    K.add("plug screw", K.screw(2.2, "pan", "slot").at(K.look((0, 0, 1), (sx_, y0 - 19.5, sy_ + 6.9))), blackz, smooth=30, parent=case)
    # ---- bracket and thumb screws
    bw = W / 2 + 2.2
    pr = K.fillet(np.array(((-bw, 0, cz + 11.), (-bw, 0, 1.), (bw, 0, 1.), (bw, 0, cz + 11.))), 3.2, K.level(15, 45, 90))
    n = len(pr)
    wide = np.where(pr[:, 2] > 4, BRACKET_D / 2, BRACKET_D / 2 + 3)
    v = np.vstack((pr - np.c_[np.zeros(n), wide, np.zeros(n)], pr + np.c_[np.zeros(n), wide, np.zeros(n)]))
    K.add("bracket", K.Geo(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), blackz, smooth=30, solid=(BRACKET_T, 0), bevel=(.35, 2, 50))
    for x in (-52, 0, 52):
        K.add("bracket screw", K.screw(5, "pan").move(x, 0, 2.1), steel, smooth=30)
    for s in (-1, 1):
        m = K.look((s, 0, 0), (s * (bw + BRACKET_T / 2), 0, cz))
        K.add("rubber washer", K.lathe([(8, -4.4), (8, -2.), (3, -2.)], 28).at(m), soft, smooth=40)
        K.add("washer", K.washer(8.2, 3, 1.).at(m), steel, smooth=30)
        n = K.level(28, 14, 8)
        a = np.arange(n * 6) * 2 * math.pi / (n * 6) if K.LEVEL == 0 else np.arange(n) * 2 * math.pi / n
        rr = 10.2 + (.55 * np.sin(a * n) if K.LEVEL == 0 else 0)
        rg = np.c_[np.cos(a), np.sin(a)] * np.asarray(rr).reshape(-1, 1)
        kb = K.sweep(np.array(((0, 0, 1.2), (0, 0, 1.9), (0, 0, 8.2), (0, 0, 9.0), (0, 0, 9.3))), rg, size=(.93, 1, 1, .95, .84), up=(0, 1, 0))
        K.add("thumb screw", kb.at(m), soft, smooth=40)
        K.add("thumb screw end", K.lathe([(4.2, 9.2), (4.2, 9.7), (3.2, 9.9), (0, 9.9)], 24).at(m), steel, smooth=40)
    # ---- the clip: 1.5 mm steel, bent, screwed to the bracket's side; its slot holds the stud's neck
    ct = math.radians(-tilt)
    c, s = math.cos(ct), math.sin(ct)

    def out(p):
        """From the case's own place to the ground's."""
        p = np.asarray(p, float)
        return np.stack((p[..., 0], p[..., 1] * c - p[..., 2] * s, p[..., 1] * s + p[..., 2] * c + cz), -1)
    if mic == "hung":
        cx, cy, czz = W / 2 + 50., -D / 2 + 6., cz + 12.
        t = 1.6
        o = K.loop(np.array(((-17, -21), (17, -21), (17, 21), (-17, 21))), 4, 15)
        # an open-topped slot: the neck slides down it to its round end
        slot = np.vstack(([(4.1, 24), (4.1, 0)], [(4.1 * math.cos(q), 4.1 * math.sin(q)) for q in np.linspace(0, -math.pi, 14)], [(-4.1, 0), (-4.1, 24)]))
        ob = K.add("clip", K.plate([o], t, .25, 2).at(FRONT).move(cx, cy, czz), blackz, smooth=30)
        K.cut(ob, K.plate([slot[::-1]], 8).at(FRONT).move(cx, cy, czz))
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=math.radians(30))
        # its arm: back along the bracket
        arm = K.fillet(np.array(((cx - 15, cy, 0), (bw + 12.5, cy, 0), (bw + 12.5, 8, 0))), 5, K.level(12, 30, 90)) + (0, 0, czz - 8)
        n = len(arm)
        v = np.vstack((arm - (0, 0, 9), arm + (0, 0, 9)))
        K.add("clip arm", K.Geo(v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]), blackz, smooth=30, solid=(t, 0), bevel=(.3, 2, 50))
        K.add("clip nut", K.lathe([(3.2, -11.), (6, -11), (6, 1.8), (2.5, 2.)], 24).at(K.look((1, 0, 0), (bw + 12.6, 0, czz - 8))), steel, smooth=30)
        m = K.pivot("microphone", (cx, 0, 0))
        # hung: the stud's neck rests in the slot's round end
        back = MIC[2] * .465
        mm = (cx, cy - t / 2 - .7 - back, czz - (4.1 - STUD_NECK) - 14.)
        m.location = [q * .001 for q in mm]
        m.rotation_euler = (math.radians(90), 0, math.radians(0))
        microphone((micm, soft, steel, white, dark), m)
        start = np.array((mm[0], mm[1] + 1., mm[2] - MIC[1] / 2 - 21))
        end = out((sx_, y0 - 43., sy_))
        ax = out((sx_, y0 - 60., sy_)) - end
        ax /= np.linalg.norm(ax)
        low = -92. - drop
        path = [start, start + (0, 0, -16), start + (-4, -3, -44), (start[0] - 26, start[1] - 8, low + 26), (start[0] - 70, start[1] - 14, low), (start[0] - 122, start[1] - 20, low + 22), (end[0] + 14, end[1] - 34, end[2] - 46), end + ax * 22 + (3, 0, -9), end + ax * 7, end]
        ends = (34, 42)
    else:
        m = K.pivot("microphone", (118, -128, MIC[2] * .465 + 1.2))
        m.location = (.128, -.118, (MIC[2] * .465 + 5.6) * .001)
        m.rotation_euler = (math.radians(3.5), 0, math.radians(-24))
        microphone((micm, soft, steel, white, dark), m)
        an = math.radians(-24)
        o_ = np.array((128., -118., 0.))
        dn = np.array((math.sin(an), -math.cos(an), 0.))
        g0 = COIL_R + CORD / 2 + .3
        start = o_ + dn * (MIC[1] / 2 + 21) + (0, 0, 14.5)
        end = out((sx_, y0 - 43., sy_))
        ax = out((sx_, y0 - 60., sy_)) - end
        ax /= np.linalg.norm(ax)
        path = [start, start + dn * 14 + (0, 0, -3.), start + dn * 34 + (-3, 0, g0 - start[2]), (72, -262, g0), (18, -276, g0), (-36, -250, g0), (-88, -252, g0), (-122, -218, g0), (-112, -178, g0), end + ax * 24 + (-9, 2, -13), end + ax * 7, end]
        ends = (38, 40)
    cord(path, ends, seed, pvc)
    return root
