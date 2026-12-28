"""Valves between flanges (task 0859e): gate, ball, butterfly. The first sealing face is z = 0, the pipe runs along +z, the stem
points towards +x.

**Sizes** (mm), 24 Dec 2026; flanges: EN 1092-1 PN 16 (``pipes.PN16``):
- face to face, EN 558: series 14 (gate; ball up to DN 100), series 27 (ball: DN 125 … 200 the long pattern, DN + 200, which
  goes on to DN 300), series 20 (butterfly): the tables of gtm-pv.com and duerholdt.de as a web search showed them.
- gate: height to the top of the wheel from DN 50: Oventrop, seen in a web search. Hand wheels from DN 50:
  ``EdgarJRobles/quetzal`` (LGPL: numbers only), ``Valve_Gate_150lbRF.csv`` – an American valve's, close to it.
- ball: height and length of the lever from DN 50: quetzal, ``Ball_Floating_150lbRF.csv``.
- butterfly: Ø of body and disc: ``oddtopus/dodo`` and quetzal. The heights are those of armature.si at DN 80, 100, 150 and
  200 (seen in a web search), in between and beyond by the same distance from the body.
Everything below those sizes, wall thicknesses, bonnets, the ball (1.32 x the bore) and the gearbox (40 : 1) are ours.
"""
from __future__ import annotations

import math

from . import Arrow, Field, Joint, Look, between, num, say
from .fasteners import HEX, WASHER, hexes, nut_on, stud, washer
from .fittings import tube
from .pipes import DnKind, End, FACE, Row
from .shapes import EYE, Copies, Plate, T, Turn, along, arc, bar, circle, line, poly, ring, sides_for

GATE_LONG = {15: 115, 20: 120, 25: 125, 32: 130, 40: 140, 50: 150, 65: 170, 80: 180, 100: 190, 125: 200, 150: 210, 200: 230, 250: 250, 300: 270}
BALL_LONG = {**{k: v for k, v in GATE_LONG.items() if k <= 100}, 125: 325, 150: 350, 200: 400, 250: 450, 300: 500}
WAFER_LONG = {40: 33, 50: 43, 65: 46, 80: 46, 100: 52, 125: 56, 150: 56, 200: 60, 250: 68, 300: 78}
GATE_HIGH = {15: 165, 20: 175, 25: 190, 32: 210, 40: 235, 50: 265, 80: 340, 100: 370, 125: 415, 150: 460, 200: 555, 250: 665, 300: 730}
WHEEL = {15: 90, 20: 100, 25: 115, 32: 130, 40: 150, 50: 200, 65: 200, 80: 250, 100: 250, 150: 350, 200: 400, 250: 450, 300: 560}
LEVER = {15: (85, 130), 25: (92, 150), 40: (108, 190), 50: (118, 230), 65: (144, 400), 80: (154, 400), 100: (174, 460), 150: (240, 550),
         200: (300, 1000), 250: (355, 1000), 300: (480, 1000)}           # middle to its top, middle to its end
WAFER = {40: (88, 40), 50: (102, 50), 65: (122, 65), 80: (138, 80), 100: (158, 100), 125: (188, 125), 150: (212, 150), 200: (268, 200),
         250: (320, 250), 300: (378, 300)}                               # body, disc
ABOVE = {40: 88, 80: 93, 100: 99, 150: 99, 200: 103, 300: 125}           # from the body's edge to the top plate
BELOW = {40: 16, 80: 20, 100: 23, 150: 32, 200: 34, 300: 45}
GEAR = 40

BLACK = {"wheel": Look("Hand wheels", "paint_satin", "RAL 9005", 0.05)}


def one(table, dn) -> float:
    return between({k: (v,) for k, v in table.items()}, dn)[0]


def hand_wheel(dia, bore, m=EYE) -> list:
    """The rim's middle in z = 0, its hub from −0.05 to +0.09 x its Ø."""
    r = max(4.0, 0.042 * dia)
    hub, n = max(1.7 * bore, 0.09 * dia), 4 if dia < 220 else 5
    R0 = dia / 2 - 1.06 * r
    spoke = Copies(bar([(0.6 * hub, 0, 0.035 * dia), (R0 + 0.12 * r, 0, 0)], 0.62 * r), ring(n, 0, 0, 180.0 / n + 7))
    f = 0.06 * r                                                         # (not quite round: joined to a spoke, OpenCascade turns a true ring inside out)
    rim = Turn([arc((R0 + f, 0), r, -90, 90), line((R0 + f, r), (R0 - f, r)), arc((R0 - f, 0), r, 90, 270), line((R0 - f, -r), (R0 + f, -r))])
    core = Turn(poly((bore, -0.05 * dia), (hub, -0.05 * dia, 0.2 * hub), (hub, 0.09 * dia, 0.2 * hub), (bore, 0.09 * dia)))
    return [Copies([rim, core, spoke], [m])]


def flanges(p: Row, long, inner) -> list:
    """The two discs with their holes, round a body of radius ``inner`` that brings its own raised faces."""
    holes = [(p.circle / 2 * math.cos(a), p.circle / 2 * math.sin(a), p.hole / 2) for a in (2 * math.pi * (k + 0.5) / p.holes for k in range(p.holes))]
    disc = lambda a, b: Plate(circle(p.flange / 2), a, b, inner=[circle(inner)], holes=holes)
    return [disc(FACE, p.thick), disc(long - p.thick, long - FACE)]


def upright(x, c):
    """The frame of what stands on the stem: its z along the stem, its x along the pipe."""
    return along((x, 0, c), (1, 0, 0), (0, 0, 1))


class Valve(DnKind):
    long: dict = {}
    looks = BLACK

    def notes(self, s):
        return say(super().notes(s), f"{num(round(self.length(s), 1))} mm face to face, flanges PN 16")

    def length(self, s) -> float:
        return one(self.long, s["dn"])

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("dn", (0, p.flange / 2, 0), (0, 1, 0), p.flange, 2.0, "Size")]

    def ends(self, s):
        return [End("first", (0, 0, 0), (0, 0, -1), s["dn"], True), End("last", (0, 0, self.length(s)), (0, 0, 1), s["dn"], True)]

    def shell(self, s) -> float:
        return max(5.0, 0.9 * Row(s["dn"]).wall + 0.012 * Row(s["dn"]).od + 1)


def dn_field(table):
    return Field("dn", "Size DN", min(table), max(table), "", whole=True, table=tuple(table), tip="DN 200 = a pipe of 219.1 mm outside")


class Gate(Valve):
    """Drawn open: its wedge is up in the bonnet and not drawn. The hand wheel turns about the stem."""
    id, label = "valve_gate", "Gate valve"
    words = ("hand wheel", "shut-off", "slide valve", "schuifafsluiter", "afsluiter", "klep", "Schieber", "Absperrschieber", "Keilschieber", "EN 558")
    start, long = {"dn": 100}, GATE_LONG
    fields = (dn_field(GATE_LONG),)
    tries = ("DN 100", "DN 200", '2"')

    def joints(self, s):
        return [Joint("hand wheel", "Hand wheel", (0, 0, self.length(s) / 2), (1, 0, 0))]

    def parts(self, s):
        p, L, w = Row(s["dn"]), self.length(s), self.shell(s)
        c, H, D = L / 2, one(GATE_HIGH, s["dn"]), one(WHEEL, s["dn"])
        r, R = p.ri + w, p.ri + 2.1 * w                                  # the barrel, the chest round the wedge
        hz = 0.5 * (L - 2 * p.thick) * (0.62 if s["dn"] >= 50 else 0.5)
        f = 0.25 * hz
        body = [Turn(poly((p.ri, 0), (p.face / 2, 0), (p.face / 2, FACE + 0.1), (r, FACE + 0.1), (r, L - FACE - 0.1),
                          (p.face / 2, L - FACE - 0.1), (p.face / 2, L), (p.ri, L))),
                Turn(poly((r - 0.4 * w, c - hz), (R, c - hz, f), (R, c + hz, f), (r - 0.4 * w, c + hz)))]
        # the chest goes on up to the bonnet: an outline across the pipe with the pipe's own round cut out of it
        xb = R + 0.18 * (H - R)                                          # where body and bonnet meet
        m, half = r - 0.5 * w, R - 0.6
        body.append(Plate([line((0, m), (0, half)), line((0, half), (xb, half)), line((xb, half), (xb, -half)), line((xb, -half), (0, -half)),
                           line((0, -half), (0, -m)), arc((0, 0), m, -90, 90)], c - hz + 0.7, c + hz - 0.7))
        d = min(HEX, key=lambda k: abs(k - max(8, 0.045 * p.flange)))
        ear, t = between(WASHER, d)[1] + 2, max(6.0, 0.9 * d)
        oy, oz = R + ear + 2, hz + 0.35 * ear                            # the oval flange of the two
        oval = lambda y, z, a, b, k: Plate(poly((-z, -y, k), (z, -y, k), (z, y, k), (-z, y, k)), a, b, m=upright(0, c), holes=bolts)
        # (bolts at its corners, beside the chest)
        bolts = [(sz * (oz - 0.62 * ear), sy * (oy - 0.62 * ear), 0.56 * d) for sz in (1, -1) for sy in (1, -1)]
        rad = 0.55 * ear + 1
        body.append(oval(oy, oz, xb - t, xb, rad))
        top = H - 0.14 * D                                               # the wheel's rim
        yoke = xb + t + 0.52 * (top - xb - t)
        neck = max(0.14 * p.flange * 0.5, 12.0)
        dome = min(hz * 0.92, 0.9 * R)
        bonnet = [oval(oy, oz, xb + 0.8, xb + 0.8 + t, rad),
                  Turn(poly((0, xb + t - 1), (dome, xb + t - 1), (dome, xb + t + 0.35 * (yoke - xb - t), 0.6 * dome), (neck, yoke - 0.2 * (yoke - xb - t), 0.5 * neck),
                            (neck, yoke), (0, yoke)), m=upright(0, c)),
                  Turn(poly((0, yoke - 1), (1.45 * neck, yoke - 1, 1), (1.45 * neck, yoke + 0.6 * neck, 1), (0, yoke + 0.6 * neck)), m=upright(0, c))]
        # ribs carry the dome out over the chest's width
        rib = R * 0.86
        if rib > dome * 1.1:
            bonnet.append(Plate(poly((-rib, xb + t), (rib, xb + t), (0.9 * neck, yoke - 2), (-0.9 * neck, yoke - 2)), -0.35 * dome, 0.35 * dome,
                                m=along((0, 0, c), (0, 0, 1), (0, 1, 0)) @ along((0, 0, 0), (0, 0, -1), (1, 0, 0))))
        stem = max(6.0, 0.045 * D)
        screws = Copies([hexes(d, -t - 0.65 * d, -t), *nut_on(d, t + 0.8, 0.3 * d, t + 0.8 + t)], [upright(xb, c) @ T(z, y, 0) for z, y, _r in bolts])
        wheel = [*hand_wheel(D, stem, upright(top, c)), Turn(poly((0, yoke + 0.6 * neck + 0.5), (stem, yoke + 0.6 * neck + 0.5), (stem, H - 0.6 * stem), (0, H - 0.6 * stem)), m=upright(0, c)),
                 Plate(circle(1.6 * stem), top + 0.09 * D, H - 0.2 * stem, m=upright(0, c)) if H - 0.2 * stem > top + 0.09 * D + 1 else tube(0, 1.5 * stem, top, H, upright(0, c))]
        return {"": {"Body": ("cast", [*body, *flanges(p, L, r - 0.5 * w)]), "Gasket": ("rubber", [oval(oy - 0.4, oz - 0.4, xb, xb + 0.8, rad)]),
                     "Bonnet": ("cast", bonnet), "Bolts": ("bolts", [screws])},
                "Hand wheel": {"Hand wheel": ("wheel", wheel[:1]), "Stem": ("machined", wheel[1:])}}


class Ball(Valve):
    """Drawn open, its lever along the pipe; a quarter turn shuts it, and the ball turns with the lever."""
    id, label = "valve_ball", "Ball valve"
    words = ("lever", "shut-off", "quarter turn", "kogelkraan", "kogelafsluiter", "afsluiter", "Kugelhahn", "Hebel", "EN 558")
    start, long = {"dn": 50}, BALL_LONG
    fields = (dn_field(BALL_LONG),)
    tries = ("DN 50", "DN 100", '1"')

    def joints(self, s):
        c = self.length(s) / 2
        return [Joint("lever", "Lever", (0, 0, c), (1, 0, 0), low=0, high=90), Joint("ball", "Ball", (0, 0, c), (1, 0, 0), follows="lever", ratio=1.0, low=0, high=90)]

    def parts(self, s):
        p, L, w = Row(s["dn"]), self.length(s), self.shell(s)
        c, (high, reach) = L / 2, between(LEVER, s["dn"])
        rb = min(1.32 * p.ri, 0.9 * (c - FACE - 2))
        rc, r = rb + 0.8, p.ri + w                                       # the hollow for the ball, the barrel
        h, hc = math.sqrt(rb * rb - p.ri ** 2), math.sqrt(rc * rc - p.ri ** 2)
        a, R = math.degrees(math.atan2(hc, p.ri)), rc + w                # the round body over it
        zo = math.sqrt(R * R - r * r)
        ao = math.degrees(math.atan2(zo, r))
        F = FACE + 0.1
        g = min(zo, c - p.thick * 0.5)                                   # (a short valve: the round runs into its flanges)
        rg = math.sqrt(R * R - g * g)
        ao = math.degrees(math.atan2(g, rg))
        fr = p.face / 2
        outline = [line((p.ri, 0), (fr, 0)), line((fr, 0), (fr, F)), line((fr, F), (r, F)), line((r, F), (r, c - g))]
        if rg > r + 1e-6:
            outline.append(line((r, c - g), (rg, c - g)))
        outline.append(arc((0, c), R, -ao, ao))
        if rg > r + 1e-6:
            outline.append(line((rg, c + g), (r, c + g)))
        outline += [line((r, c + g), (r, L - F)), line((r, L - F), (fr, L - F)), line((fr, L - F), (fr, L)), line((fr, L), (p.ri, L)),
                    line((p.ri, L), (p.ri, c + hc)), arc((0, c), rc, a, -a), line((p.ri, c - hc), (p.ri, 0))]
        up = upright(0, c)
        st = max(5.0, 0.11 * p.ri + 3)                                   # the stem
        top = max(high, p.flange / 2 + 25, R + 3.2 * st)
        t = max(5.0, 0.35 * st)                                          # the lever's plate
        pad = top - t - 1.1 * st
        body = [Turn(outline), *flanges(p, L, r - 0.5 * w),
                Turn(poly((0, R - 0.5 * w), (2.1 * st, R - 0.5 * w), (2.1 * st, pad, 1), (0, pad)), m=up),
                Turn(poly((0, pad - 1.2 * t), (3.1 * st, pad - 1.2 * t, 1), (3.1 * st, pad - 0.2, 1), (0, pad - 0.2)), m=up)]
        ball = Turn([line((p.ri, h), (p.ri, -h)), arc((0, 0), rb, -math.degrees(math.atan2(h, p.ri)), math.degrees(math.atan2(h, p.ri)))], m=T(0, 0, c))
        wide, end = 1.5 * st, max(reach, 5 * st)
        lift = pad + 1.1 * st - t                                        # (under side of the lever)
        grip = min(0.45 * end, 160.0)
        lever = [Plate([line((0, -wide), (end, -0.62 * wide)), arc((end, 0), 0.62 * wide, -90, 90), line((end, 0.62 * wide), (0, wide)), arc((0, 0), wide, 90, 270)],
                       lift, lift + t, m=up),
                 Turn(poly((0, pad + 0.3), (st, pad + 0.3), (st, lift + t + 0.7 * st), (0, lift + t + 0.7 * st)), m=up),
                 Turn(poly((0, lift + t), (1.55 * st, lift + t), (1.55 * st, lift + t + 0.25 * st), (0, lift + t + 0.25 * st)), m=up)]
        k = 0.62 * wide + 1.6
        sleeve = Plate([line((end - grip, -k), (end, -k)), arc((end, 0), k, -90, 90), line((end, k), (end - grip, k)), line((end - grip, k), (end - grip, -k))],
                       lift - 2, lift + t + 2, m=up)
        # (its lever gets narrower towards the end: the sleeve is as wide as the lever where it begins)
        k2 = wide - 0.38 * wide * (end - grip) / end + 1.6
        sleeve = Plate([line((end - grip, -k2), (end, -k)), arc((end, 0), k, -90, 90), line((end, k), (end - grip, k2)), line((end - grip, k2), (end - grip, -k2))],
                       lift - 2, lift + t + 2, m=up)
        return {"": {"Body": ("cast", body)}, "Lever": {"Lever": ("machined", lever), "Grip": ("rubber", [sleeve])}, "Ball": {"Ball": ("machined", [ball])}}


class Butterfly(Valve):
    """Stands between two flanges, drawn shut. With a lever: a quarter turn opens it. With a gearbox: ten turns of the hand wheel."""
    id, label = "valve_butterfly", "Butterfly valve"
    words = ("wafer", "lug", "lever", "gearbox", "vlinderklep", "smoorklep", "afsluiter", "Absperrklappe", "Klappe", "EN 558")
    start, long = {"dn": 150, "drive": "lever", "form": "wafer"}, WAFER_LONG
    fields = (dn_field(WAFER_LONG), Field("drive", "Moved by", unit="", choices=(("lever", "Lever"), ("gear", "Gearbox with hand wheel"))),
              Field("form", "Form", unit="", choices=(("wafer", "Wafer"), ("lug", "Lug, with threaded eyes"))))
    tries = ("DN 150", "DN 200 gearbox", "DN 100 lug")

    def read(self, text, s):
        low, o = str(text).lower(), dict(s)
        o["drive"] = "gear" if any(w in low for w in ("gear", "wheel", "getriebe", "handwiel")) else "lever" if "lever" in low or "hebel" in low else s["drive"]
        o["form"] = "lug" if "lug" in low else "wafer" if "wafer" in low else s["form"]
        t = super().read(text, o)
        return t._replace(note="") if t.note == self.hint() and o != s else t

    def text(self, s):
        return f"DN {s['dn']} {'gearbox' if s['drive'] == 'gear' else 'lever'} {s['form']}"

    def joints(self, s):
        c, about = self.length(s) / 2, (1, 0, 0)
        if s["drive"] == "lever":
            return [Joint("lever", "Lever", (0, 0, c), about, low=0, high=90), Joint("disc", "Disc", (0, 0, c), about, follows="lever", ratio=1.0, low=0, high=90)]
        x, y, z = self.gear(s)
        return [Joint("hand wheel", "Hand wheel", (x, y, z), (0, 1, 0), low=0, high=90 * GEAR),
                Joint("disc", "Disc", (0, 0, c), about, follows="hand wheel", ratio=1 / GEAR, low=0, high=90)]

    def sizes(self, s):
        """(body radius, disc radius, stem radius, height of the top plate, its thickness)"""
        body, disc = between(WAFER, s["dn"])
        st = max(7.0, 0.045 * disc + 3)
        return body / 2, disc / 2, st, body / 2 + one(ABOVE, s["dn"]), max(6.0, 0.8 * st)

    def gear(self, s) -> tuple:
        """Where the hand wheel's hub is."""
        rb, _rd, st, H, _t = self.sizes(s)
        return H + 3.0 * st, max(Row(s["dn"]).flange / 2 + 25, 7.5 * st), self.length(s) / 2 + 3.6 * st

    def parts(self, s):
        p, L = Row(s["dn"]), self.length(s)
        rb, rd, st, H, t = self.sizes(s)
        c, up = L / 2, upright(0, L / 2)
        line_ = max(2.5, 0.025 * rd + 2)                                 # the rubber
        f = min(3.0, 0.08 * L)
        body = [Turn(poly((rd + 0.4 + line_, 1.0), (rb, 1.0, f), (rb, L - 1.0, f), (rd + 0.4 + line_, L - 1.0)), sides=sides_for(rb))]
        lip = min(0.55 * (rb - rd), 0.12 * rd + 6)
        k = rd + 0.4
        liner = Turn(poly((k, 0), (k + line_ + lip, 0), (k + line_ + lip, 1.0), (k + line_, 1.0), (k + line_, L - 1.0), (k + line_ + lip, L - 1.0), (k + line_ + lip, L), (k, L)), sides=sides_for(rb))
        ro = min(0.42 * L, 2.0 * st)                                     # the neck
        body += [Turn(poly((0, rb - 0.35 * (rb - k - line_)), (ro, rb - 0.35 * (rb - k - line_)), (ro, H - t + 1), (0, H - t + 1)), m=up),
                 Turn(poly((0, rb - 0.35 * (rb - k - line_)), (ro, rb - 0.35 * (rb - k - line_)), (ro, rb + one(BELOW, s["dn"]), 2), (0, rb + one(BELOW, s["dn"]))),
                      m=along((0, 0, c), (-1, 0, 0), (0, 0, 1)))]
        q = 3.1 * st                                                     # the top plate, four bolts
        d = min(HEX, key=lambda v: abs(v - 0.8 * st))
        at = [(x, y, 0.56 * d) for x in (-0.72 * q, 0.72 * q) for y in (-0.72 * q, 0.72 * q)]
        body.append(Plate(poly((-q, -q, 0.35 * q), (q, -q, 0.35 * q), (q, q, 0.35 * q), (-q, q, 0.35 * q)), H - t, H, holes=at, m=up))
        if s["form"] == "lug":
            e = 0.95 * p.hole
            low = max(p.circle / 2 - (rb - 0.1 * (rb - k - line_)), 0.8 * e)  # down into the body
            lug = Plate([line((-e, -low), (e, -low)), line((e, -low), (e, 0)), arc((0, 0), e, 0, 180), line((-e, 0), (-e, -low))], 1.6, L - 1.6,
                        holes=[(0, 0, 0.45 * p.hole)])
            body.append(Copies([lug], ring(p.holes, p.circle / 2, 0, 180.0 / p.holes) @ along((0, 0, 0), (0, 0, 1), (0, -1, 0))))
        # the disc: a lens with a boss for the stem
        g, b = 0.045 * rd + 1.5, min(0.42 * L, 0.11 * rd + 3)
        disc = [Turn(poly((0, -b), (0.35 * rd, -b), (0.94 * rd, -0.55 * g), (rd, -0.4 * g), (rd, 0.4 * g), (0.94 * rd, 0.55 * g), (0.35 * rd, b), (0, b)), m=T(0, 0, c)),
                Turn(poly((0, -0.93 * rd), (min(1.25 * st, 0.44 * L), -0.93 * rd), (min(1.25 * st, 0.44 * L), 0.93 * rd), (0, 0.93 * rd)), m=up)]
        out = {"": {"Body": ("cast", body), "Liner": ("rubber", [liner])}, "Disc": {"Disc": ("machined", disc)}}
        if s["drive"] == "lever":
            return {**out, "Lever": self.lever(s, up, st, H, t)}
        return self.box(s, out, up, st, H, t, d, at)

    def lever(self, s, up, st, H, t):
        end, wide = one({k: 1.0 * v for k, v in {40: 170, 80: 230, 150: 290, 300: 400}.items()}, s["dn"]), 1.35 * st
        lt = max(4.0, 0.4 * st)
        a = H + 0.5 * st                                                 # (across the pipe: shut)
        across = up @ along((0, 0, 0), (0, 0, 1), (0, -1, 0))
        arm = Plate([line((0, -wide), (end, -0.8 * wide)), arc((end, 0), 0.8 * wide, -90, 90), line((end, 0.8 * wide), (0, wide)), arc((0, 0), wide, 90, 270)], a, a + lt, m=across)
        pin = Turn(poly((0, H + 0.4), (st, H + 0.4), (st, a + lt + 0.6 * st), (0, a + lt + 0.6 * st)), m=up)
        cap = [washer(min(HEX, key=lambda v: abs(v - st)), a + lt)]
        grip, k = 0.42 * end, 0.8 * wide + 1.5
        k2 = wide - 0.2 * wide * (end - grip) / end + 1.5
        sleeve = Plate([line((end - grip, -k2), (end, -k)), arc((end, 0), k, -90, 90), line((end, k), (end - grip, k2)), line((end - grip, k2), (end - grip, -k2))],
                       a - 2, a + lt + 2, m=across)
        return {"Lever": ("machined", [arm, pin, *([Copies(cap, [up])] if between(WASHER, min(HEX, key=lambda v: abs(v - st)))[1] < 1.9 * wide else [])]), "Grip": ("rubber", [sleeve])}

    def box(self, s, out, up, st, H, t, d, at):
        x, y, z = self.gear(s)
        c, q = self.length(s) / 2, 3.1 * st
        deep = 4.7 * st
        house = [Plate(poly((-q, -q, 0.35 * q), (q, -q, 0.35 * q), (q, q, 0.35 * q), (-q, q, 0.35 * q)), H + 0.4, H + 0.4 + t, holes=at, m=up),
                 Turn(poly((0, H + t - 0.5), (2.35 * st, H + t - 0.5), (2.35 * st, H + deep, 0.5 * st), (0, H + deep)), m=up),
                 Turn(poly((0, H + deep - 1), (1.6 * st, H + deep - 1), (1.6 * st, H + deep + 0.5 * st, 0.2 * st), (0, H + deep + 0.5 * st)), m=up)]
        side = along((x, 0, z), (0, 1, 0), (1, 0, 0))                    # along the worm
        house += [Turn(poly((0, -3.6 * st), (1.5 * st, -3.6 * st, 0.3 * st), (1.5 * st, 3.6 * st, 0.3 * st), (0, 3.6 * st)), m=side),
                  Plate(poly((0.2 * st, -1.4 * st), (z - c, -1.4 * st), (z - c, 1.4 * st), (0.2 * st, 1.4 * st)), H + 1.7 * st, H + 4.3 * st, m=up)]
        dia = max(100.0, min(300.0, 0.9 * s["dn"] + 40))
        r = 0.55 * st
        shaft = Turn(poly((0, 3.6 * st + 0.3), (r, 3.6 * st + 0.3), (r, y + 0.14 * dia), (0, y + 0.14 * dia)), m=side)
        screws = Copies([hexes(d, -t - 0.65 * d, -t), stud(d, -t, 0.4 + t + 0.75 * d), hexes(d, 0.4 + t, 0.4 + t + 0.6 * d)], [up @ T(a, b, H) for a, b, _r in at])
        return {"": {**out[""], "Gearbox": ("cast", house), "Bolts": ("bolts", [screws])}, "Disc": out["Disc"],
                "Hand wheel": {"Hand wheel": ("wheel", hand_wheel(dia, r, along((x, y, z), (0, 1, 0), (1, 0, 0)))), "Shaft": ("machined", [shaft])}}


KINDS = (Gate(), Ball(), Butterfly())
