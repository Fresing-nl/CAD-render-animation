"""Controls and handling (task 0859g): control cabinet, button box, signal lamp, hand wheel, handle, knob, clamping lever,
castor, pressure gauge, sensor, light fitting. No maker's name, logo or colours.

**Sizes** (mm). ``tasks/0859/g/SOURCES.md`` says row by row what was read, what was only seen and what has no source.
Read at the source on 24 Dec 2026 (the sheets at elesa.com and docs.rs-online.com): hand wheels 80 … 250 (DIN 950), star
knobs (DIN 6335), clamping levers (Ganter GN 300), U handles (GN 565), the 100 mm castor (RS). Seen only in the text of a
web search that day: ball knobs (DIN 319), the other castors (Blickle, Flowtech, Tente), button boxes (Rockwell 598),
signal towers (AUER, Banner), gauge sizes and threads (WIKA, Afriso), sensor bodies (Schneider), cabinets (nVent, RS).
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import Arrow, Field, Joint, Kind, Look, Typed, between, nearest, num, say
from .shapes import Copies, Plate, R, T, Turn, arc, bar, circle, hexagon, line, poly

SATIN = "paint_satin"
GLOSS = "plastic_gloss"

# the colour words a user may type, and the RAL each is
COLOURS = {"red": "RAL 3000", "amber": "RAL 2000", "yellow": "RAL 1023", "green": "RAL 6024", "blue": "RAL 5010",
           "white": "RAL 9010", "black": "RAL 9005"}
ALSO = {"rood": "red", "rot": "red", "orange": "amber", "oranje": "amber", "geel": "yellow", "gelb": "yellow",
        "groen": "green", "grün": "green", "gruen": "green", "blauw": "blue", "blau": "blue", "wit": "white", "weiß": "white",
        "weiss": "white", "zwart": "black", "schwarz": "black"}

# one group per colour: a group has one material, so two colours in one group would both show one of them
LOOKS_C = {**{c: Look(f"Plastic, {c}", GLOSS, ral) for c, ral in COLOURS.items()},
           "enclosure": Look("Cabinets and boxes", SATIN, "RAL 7035", 0.05),
           "plinth": Look("Cabinets and boxes", SATIN, "RAL 7022", 0.05),
           "body": Look("Black plastic", "plastic_matte", "RAL 9005"),
           "chrome": Look("Machined steel", "steel_machined", "", 0.0),
           "plate": Look("Zinc-plated bolts", "zinc_plated"),
           "tread": Look("Rubber", "rubber_black"),
           "dial": Look("White faces", "plastic_matte", "RAL 9010"),
           "lit": Look("Lamps", "emission_light", "RAL 9010")}


def box(x0, y0, z0, x1, y1, z1, r=0.0):
    """A block between two corners; ``r`` rounds its upright edges."""
    return Plate(poly((x0, y0, r), (x1, y0, r), (x1, y1, r), (x0, y1, r)), z0, z1)


def tube(r0, r1, z0, z1, sides=None, m=None):
    """A ring (or a disc when ``r0`` is 0) from ``z0`` to ``z1``."""
    out = poly((r0, z0), (r1, z0), (r1, z1), (r0, z1))
    return Turn(out, sides=sides) if m is None else Turn(out, sides=sides, m=m)


def words_of(text) -> list:
    """The colour words (and "stop" / "estop") in a typed text, in order."""
    out = []
    for w in re.findall(r"[^\W\d_]+", str(text).lower()):
        w = ALSO.get(w, w)
        if w in COLOURS:
            out.append(w)
        elif w in ("stop", "estop", "emergency", "noodstop", "notaus"):
            out.append("stop")
    return out


# ---- control cabinet ---------------------------------------------------------------------------------------------------

class Cabinet(Kind):
    id, label, set = "cabinet", "Control cabinet", "Controls"
    words = ("enclosure", "switch cabinet", "schakelkast", "besturingskast", "Schaltschrank")
    start = {"width": 800, "height": 2000, "depth": 500, "plinth": 100, "doors": "1"}
    fields = (Field("width", "Width", 400, 1600, table=(600, 800, 1000, 1200)),
              Field("height", "Height", 1000, 2400, table=(1800, 2000, 2200)),
              Field("depth", "Depth", 250, 800, table=(400, 500, 600)),
              Field("plinth", "Plinth", 0, 300, table=(0, 100, 200)),
              Field("doors", "Doors", choices=(("1", "One door"), ("2", "Two doors"))))
    looks = LOOKS_C
    tries = ("800 x 2000 x 500", "1200 x 2200 x 600")

    def parts(self, s):
        W, H, D, P = s["width"], s["height"], s["depth"], s["plinth"]
        t = 2.0                                                          # sheet
        z0, z1 = P, P + H
        x, y = W / 2, D / 2
        body = [box(-x, y - t, z0, x, y, z1),                            # back
                box(-x, -y, z0, -x + t, y - t, z1), box(x - t, -y, z0, x, y - t, z1),
                box(-x + t, -y, z0, x - t, y - t, z0 + t), box(-x + t, -y, z1 - t, x - t, y - t, z1),
                box(-x + 40, y - 30, z0 + 60, x - 40, y - 27, z1 - 60)]  # mounting plate
        out = {"": {"Body": ("enclosure", body)}}
        if P:
            out[""]["Plinth"] = ("plinth", [box(-x + 10, -y + 20, 0, x - 10, y - 10, P)])
        n = int(s["doors"])
        dw = (W - 2 * 4) / n
        for i, name in enumerate(("Door",) if n == 1 else ("Door left", "Door right")):
            a = -x + 4 + i * dw + (1 if i else 0)
            b = a + dw - (1 if n == 2 else 0)
            leaf = [box(a, -y - 18, z0 + 4, b, -y - 1, z1 - 4, 1.5)]
            hx = b - 45 if i == 0 else a + 45                            # the handle, away from the hinge
            mid = z0 + H / 2
            lock = [box(hx - 14, -y - 24, mid - 70, hx + 14, -y - 17, mid + 70, 2),
                    box(hx - 9, -y - 40, mid - 55, hx + 9, -y - 23, mid + 55, 4)]
            out[name] = {"Door leaf": ("enclosure", leaf), "Door handle": ("body", lock)}
        return out

    def joints(self, s):
        # no limits yet: ``blender/parts.py`` cannot set them on a turning joint (tasks/0859g report); a door opens 0 … 120
        W, D = s["width"], s["depth"]
        hinge = -D / 2 - 18
        if s["doors"] == "1":
            return [Joint("Door", "Door", (-W / 2 + 4, hinge, 0), (0, 0, -1))]
        return [Joint("Door left", "Door left", (-W / 2 + 4, hinge, 0), (0, 0, -1)),
                Joint("Door right", "Door right", (W / 2 - 4, hinge, 0), (0, 0, 1))]

    def arrows(self, s):
        W, H, D, P = s["width"], s["height"], s["depth"], s["plinth"]
        return [Arrow("width", (W / 2, 0, P + H / 2), (1, 0, 0), W, 2.0, "Width"),
                Arrow("height", (0, 0, P + H), (0, 0, 1), H, 1.0, "Height"),
                Arrow("depth", (0, D / 2, P + H / 2), (0, 1, 0), D, 2.0, "Depth")]


# ---- button box ----------------------------------------------------------------------------------------------------------

BOXES = {1: (1, 1, 110, 80, 85), 2: (1, 2, 130, 80, 85), 3: (1, 3, 180, 80, 85), 4: (1, 4, 250, 80, 85),
         6: (2, 3, 180, 150, 85)}                                        # holes: (columns, rows, long, wide, deep)


class ButtonBox(Kind):
    id, label, set = "button_box", "Button box", "Controls"
    words = ("push button", "control station", "emergency stop", "drukknop", "noodstop", "Taster", "Not-Aus")
    start = {"holes": 3, "buttons": "stop green red"}
    fields = (Field("holes", "Buttons", 1, 6, unit="", whole=True, table=tuple(BOXES)),
              Field("buttons", "Colours"))
    looks = LOOKS_C
    tries = ("3 stop green red", "1 emergency stop", "2 green black")

    def fix(self, s):
        got = words_of(s["buttons"])
        n = s["holes"]
        rest = ["green", "red", "black", "white", "yellow", "blue"]
        while len(got) < n:
            got.append(rest[len(got) % len(rest)])
        t = " ".join(got[:n])
        return Typed({**s, "buttons": t}, "" if t == s["buttons"] else f"Buttons: {t}")

    def read(self, text, s):
        got = words_of(text)
        nums = [int(float(m)) for m in re.findall(r"(?<![\d.,])\d{1,3}(?![\d.,])", str(text))]
        if not got and not nums:
            return Typed(s, self.hint())
        typed = {"holes": nums[0]} if nums else {"holes": len(got)}
        if got:
            typed["buttons"] = " ".join(got)
        t = self.with_(s, **typed)
        return Typed(t.s, t.note, t.anyway)

    def with_(self, s, **typed):
        txt = typed.pop("buttons", None)
        if txt is not None:
            s = {**s, "buttons": txt}
        return super().with_(s, **typed)

    def text(self, s):
        return f"{s['holes']} {s['buttons']}"

    def parts(self, s):
        cols, rows, long, wide, deep = between(BOXES, s["holes"])
        cols, rows = int(cols), int(rows)
        names = words_of(s["buttons"])
        lid = 30.0
        base = [box(-wide / 2, -long / 2, 0, wide / 2, long / 2, deep - lid, 6)]
        top = [box(-wide / 2 + 0.6, -long / 2 + 0.6, deep - lid, wide / 2 - 0.6, long / 2 - 0.6, deep, 6)]
        out = {"": {"Box": ("enclosure", base), "Lid": ("enclosure", top)}}
        k = 0
        for c in range(cols):
            for r in range(rows):
                x = (c - (cols - 1) / 2) * 65.0
                y = ((rows - 1) / 2 - r) * ((long - 40) / rows)
                colour = names[k] if k < len(names) else "black"
                k += 1
                if colour == "stop":                                     # red mushroom on a yellow ring
                    out[""][f"Surround {k}"] = ("yellow", [tube(11, min(30, wide / 2 - 4), deep, deep + 1.5, m=T(x, y, 0))])
                    out[""][f"Button {k}"] = ("red", [Turn(poly((0, deep), (11, deep), (11, deep + 14), (20, deep + 14),
                                                                (20, deep + 22, 6), (0, deep + 24)), m=T(x, y, 0))])
                else:
                    out[""][f"Ring {k}"] = ("chrome", [tube(12, 15, deep, deep + 5, m=T(x, y, 0))])
                    out[""][f"Button {k}"] = (colour, [Turn(poly((0, deep), (11.4, deep), (11.4, deep + 10, 2),
                                                                 (0, deep + 10)), m=T(x, y, 0))])
        return out


# ---- signal lamp -------------------------------------------------------------------------------------------------------

MODULE = {40: (46.0,), 60: (59.0,), 70: (74.0,)}                                  # diameter: height of one lamp


class SignalLamp(Kind):
    id, label, set = "signal_lamp", "Signal lamp", "Controls"
    words = ("stack light", "beacon", "signal tower", "signaallamp", "Signalsäule", "Warnleuchte")
    start = {"d": 60, "pole": 250, "colours": "red amber green"}
    fields = (Field("d", "Diameter", 30, 100, table=tuple(MODULE)),
              Field("pole", "Pole", 0, 1000, table=(0, 100, 250, 400)),
              Field("colours", "Colours"))
    looks = LOOKS_C
    tries = ("70 250 red amber green", "60 100 red green", "40 0 red")

    def fix(self, s):
        got = [w for w in words_of(s["colours"]) if w != "stop"][:5] or ["red"]
        t = " ".join(got)
        return Typed({**s, "colours": t}, "" if t == s["colours"] else f"Lamps from the top: {t}")

    def read(self, text, s):
        got = words_of(text)
        nums = [float(m) for m in re.findall(r"(?<![\d.,])\d+(?![\d.,])", str(text))]
        if not got and not nums:
            return Typed(s, self.hint())
        typed = dict(zip(("d", "pole"), nums))
        if got:
            s = {**s, "colours": " ".join(got)}
        t = self.with_(s, **typed)
        return t

    def text(self, s):
        return f"{num(s['d'])} {num(s['pole'])} {s['colours']}"

    def parts(self, s):
        d, pole = s["d"], s["pole"]
        h = between(MODULE, d)[0]
        r = d / 2
        out = {"": {}}
        z = 0.0
        if pole:
            out[""]["Foot"] = ("body", [tube(0, r * 0.85, 0, 12)])
            out[""]["Pole"] = ("chrome", [tube(10, 12.5, 8, pole + 8)])
            z = pole
        out[""]["Base"] = ("body", [tube(0, r, z, z + 0.45 * d)])
        z += 0.45 * d
        names = words_of(s["colours"])
        for i, colour in enumerate(reversed(names)):                     # the first word is the top lamp
            n = len(names) - i
            out[""][f"Lamp {n}"] = (colour, [tube(0, r * 0.96, z + 2, z + h - 2)])
            out[""][f"Joint ring {n}"] = ("body", [tube(0, r, z, z + 2.0), tube(0, r, z + h - 2, z + h)])
            z += h
        out[""]["Cap"] = ("body", [Turn(poly((0, z), (r, z), (r, z + 0.12 * d, 0.1 * d), (0, z + 0.14 * d)))])
        return out

    def arrows(self, s):
        return [Arrow("d", (s["d"] / 2, 0, max(s["pole"], 0) + 40), (1, 0, 0), s["d"], 2.0, "Diameter")]


# ---- hand wheel ----------------------------------------------------------------------------------------------------------

# outside Ø: (bore, hub Ø, rim height, hub length, height in all, handle's radius, handle's length); DIN 950 up to 250,
WHEELS = {80: (10, 24, 14, 16, 29, 27, 53), 100: (10, 26, 15, 17, 33, 36, 53), 125: (12, 28, 16, 18, 36, 47, 65),
          140: (14, 30, 17, 19, 39, 52, 65), 160: (14, 33, 18, 20, 40, 62, 80), 200: (18, 38, 22, 24, 45, 80, 80),
          250: (22, 45, 26, 28, 50, 101, 102), 315: (26, 53, 28, 33, 56, 127, 102), 400: (30, 65, 32, 38, 65, 163, 102),
          500: (34, 75, 36, 44, 72, 205, 102)}                                    # 315 … 500: no source, the trend


class Handwheel(Kind):
    id, label, set = "handwheel", "Hand wheel", "Controls"
    words = ("handwiel", "Handrad", "wheel with spokes")
    start = {"d": 200, "bore": 18, "spokes": 3, "grip": "yes"}
    fields = (Field("d", "Diameter", 60, 800, table=tuple(WHEELS)),
              Field("bore", "Bore", 4, 80),
              Field("spokes", "Spokes", 2, 8, unit="", whole=True),
              Field("grip", "Handle", choices=(("yes", "With a turning handle"), ("no", "Without"))))
    looks = LOOKS_C
    places = ("face", "round")
    tries = ("200", "250 x 20", "160 x 14 x 3")

    def _row(self, d):
        return between(WHEELS, d)

    def fix(self, s):
        hub = self._row(s["d"])[1]
        if s["bore"] > 0.7 * hub + 1e-6:
            b = math.floor(7.0 * hub) / 10.0
            return Typed({**s, "bore": b}, f"Bore {num(b)} mm is the most for this hub")
        return Typed(s)

    def fit(self, s, dia):
        if not (isinstance(dia, (int, float)) and math.isfinite(dia)) or dia <= 0:
            return Typed(s)
        # the smallest wheel whose hub takes the shaft, at least as big as the one there is
        ok = [d for d, row in WHEELS.items() if 0.7 * row[1] >= dia]
        d = s["d"] if 0.7 * self._row(s["d"])[1] >= dia else (min(ok) if ok else max(WHEELS))
        return self.with_(s, d=d, bore=dia)

    def parts(self, s):
        D, bore = s["d"], s["bore"]
        _b, hub, thick, boss, length, grip_r, grip_long = self._row(D)
        n = int(s["spokes"])
        t = thick / 2
        rc = D / 2 - t                                                   # the rim's middle line
        zr = length - t                                                  # the rim sits high above the hub
        wheel = [Turn(circle(t, (rc, zr)))]
        rim = {"Rim": ("body", wheel)}
        sr = max(3.0, 0.32 * thick)
        low = boss - sr                                                  # where a spoke leaves the hub
        way = [(hub / 2 - 1, 0, low), (hub / 2 + 0.3 * (rc - hub / 2), 0, low), (rc - 0.3 * (rc - hub / 2), 0, zr), (rc, 0, zr)]
        spoke = bar(way, sr, bend=0.2 * (rc - hub / 2))
        rim["Spokes"] = ("body", [Copies(spoke, [R("z", 360.0 * i / n) for i in range(n)])])
        rim["Hub"] = ("body", [tube(bore / 2, hub / 2, 0, boss)])
        out = {"Wheel": rim}
        if s["grip"] == "yes":
            gr, gl = max(7.0, 0.06 * D + 2), grip_long
            x, z = grip_r, length
            pin = max(3.0, gr * 0.35)
            foot = float(np.interp(grip_r, [w[0] for w in way], [w[2] for w in way]))    # on the first spoke
            out["Grip"] = {"Grip": ("body", [Turn(poly((pin + 0.3, z + 1), (gr * 0.7, z + 1), (gr, z + 0.55 * gl, gr),
                                                       (gr * 0.75, z + gl, 3), (pin + 0.3, z + gl)), m=T(x, 0, 0))])}
            out["Wheel"]["Grip pin"] = ("chrome", [tube(0, pin, foot, z + gl + 0.6, m=T(x, 0, 0))])
        return out

    def joints(self, s):
        out = [Joint("Wheel", "Wheel", (0, 0, 0), (0, 0, 1))]
        if s["grip"] == "yes":
            out.append(Joint("Handle", "Grip", (self._row(s["d"])[5], 0, 0), (0, 0, 1), on="Wheel"))
        return out

    def arrows(self, s):
        row = self._row(s["d"])
        return [Arrow("d", (-s["d"] / 2, 0, row[4] - row[2] / 2), (-1, 0, 0), s["d"], 2.0, "Diameter")]


# ---- U handle ------------------------------------------------------------------------------------------------------------

# hole distance: (height at width 20, at width 26)
GRIPS = {112: (49, 55), 117: (49, 55), 120: (49, 55), 128: (51, 55), 160: (51, 57), 180: (51, 57), 200: (51, 57),
         235: (51, 57)}
SECTIONS = {20: (13, 6), 26: (17, 8)}                                    # grip width: (bar Ø, thread)


class Handle(Kind):
    id, label, set = "u_handle", "Handle", "Controls"
    words = ("grip", "U handle", "handgreep", "beugelgreep", "Bügelgriff")
    start = {"pitch": 128, "size": 20}
    fields = (Field("pitch", "Hole distance", 60, 500, table=tuple(GRIPS)),
              Field("size", "Width", 20, 26, table=tuple(SECTIONS)))
    looks = LOOKS_C
    tries = ("128", "180 x 26")

    def parts(self, s):
        p, w = s["pitch"] / 2, s["size"]
        low, high = between(GRIPS, s["pitch"])
        h = low + (high - low) * (w - 20) / 6
        d, thread = between(SECTIONS, w)
        grip = bar([(-p, 0, 3), (-p, 0, h - d / 2), (p, 0, h - d / 2), (p, 0, 3)], d / 2, bend=w * 0.65)
        feet = [tube(thread / 2 * 0.85, w / 2, 0, 8, m=T(x, 0, 0)) for x in (-p, p)]
        return {"": {"Handle": ("chrome", grip), "Feet": ("body", feet)}}

    def arrows(self, s):
        return [Arrow("pitch", (s["pitch"] / 2 + s["size"] / 2, 0, 30), (1, 0, 0), s["pitch"], 2.0, "Hole distance")]


# ---- knobs ---------------------------------------------------------------------------------------------------------------

BALL = {16: (4, 15), 20: (5, 18), 25: (6, 22.5), 32: (8, 29), 40: (10, 37), 50: (12, 46)}    # Ø: (thread, height)
# Ø: (thread, hub Ø, hub height, height in all)
STAR = {32: (6, 12, 9, 20), 40: (8, 14, 13, 25), 50: (10, 18, 18, 32), 63: (12, 20, 23, 40), 80: (16, 25, 28, 50),
        100: (20, 32, 36, 63)}


class Knob(Kind):
    id, label, set = "knob", "Knob", "Controls"
    words = ("ball knob", "star knob", "knop", "sterknop", "Kugelknopf", "Sterngriff")
    start = {"style": "star", "d": 40}
    fields = (Field("style", "Shape", choices=(("star", "Star knob"), ("ball", "Ball knob"))),
              Field("d", "Diameter", 12, 100))
    looks = LOOKS_C
    places = ("face", "round")
    tries = ("40", "M8", "ball 32")

    def table(self, key, s):
        if key == "d":
            return tuple(BALL if s.get("style") == "ball" else STAR)
        return super().table(key, s)

    def _row(self, s):
        t = BALL if s["style"] == "ball" else STAR
        return between(t, s["d"])

    def _for_thread(self, s, thread):
        t = BALL if s["style"] == "ball" else STAR
        return nearest(thread, [r[0] for r in t.values()]), t

    def read(self, text, s):
        low = str(text).lower()
        if "ball" in low or "kugel" in low:
            s = {**s, "style": "ball"}
        elif "star" in low or "ster" in low:
            s = {**s, "style": "star"}
        m = re.search(r"\bm\s*(\d+)", low)
        if m:
            thread, t = self._for_thread(s, float(m[1]))
            d = next(k for k, r in t.items() if r[0] == thread)
            note = "" if thread == float(m[1]) else f"M{num(float(m[1]))} does not exist: M{num(thread)} is the nearest"
            got = self.with_(s, d=d)
            return Typed(got.s, say(note, got.note))
        nums = re.findall(r"(?<![\d.,])\d+(?:[.,]\d+)?", low)
        if not nums:
            return Typed(self.settle(s).s, "" if low and ("ball" in low or "star" in low) else self.hint())
        return self.with_(s, d=float(nums[0].replace(",", ".")))

    def text(self, s):
        return f"{s['style']} {num(s['d'])}"

    def fit(self, s, dia):
        if not (isinstance(dia, (int, float)) and math.isfinite(dia)) or dia <= 0:
            return Typed(s)
        thread, t = self._for_thread(s, dia)
        return self.with_(s, d=next(k for k, r in t.items() if r[0] == thread))

    def parts(self, s):
        d = s["d"]
        if s["style"] == "ball":
            thread, h = self._row(s)
            r = d / 2
            neck = 0.55 * r
            cz = h - r                                                   # the ball's middle
            a = math.asin(min(1.0, neck / r))
            zc = cz - r * math.cos(a)
            segs = [line((0, 0), (neck, 0)), line((neck, 0), (neck, zc)),
                    arc((0, cz), r, -90 + math.degrees(a), 0), arc((0, cz), r, 0, 90), line((0, cz + r), (0, 0))]
            return {"": {"Knob": ("body", [Turn(segs)])}}
        thread, hub, hh, high = self._row(s)
        lobes = 4
        star = []
        for i in range(lobes * 2):
            a = math.pi * i / lobes
            rr = d / 2 if i % 2 == 0 else d / 2 * 0.55
            star.append((rr * math.cos(a), rr * math.sin(a), d * (0.11 if i % 2 == 0 else 0.12)))
        # The first rounded lobe points along +X. Scale the whole profile, fillets included, to its finished radius.
        _, centre, radius, _, _ = poly(*star)[0]
        scale = (d / 2) / (centre[0] + radius)
        outline = poly(*[(x * scale, y * scale, r * scale) for x, y, r in star])
        return {"": {"Head": ("body", [Plate(outline, hh, high)]),
                     "Hub": ("chrome", [tube(thread / 2, hub / 2, 0, hh + 1)])}}

    def arrows(self, s):
        return [Arrow("d", (s["d"] / 2, 0, self._row(s)[2 if s["style"] == "star" else 1] * 0.7), (1, 0, 0), s["d"], 2.0,
                      "Diameter")]


# ---- clamping lever ------------------------------------------------------------------------------------------------------

LEVERS = {63: (6, 13.5, 17.5, 31, 45), 78: (8, 16, 21, 36, 55), 92: (10, 19, 24, 43, 65), 108: (12, 23, 30, 50.5, 76)}
#          length: (thread, hub Ø, boss Ø, h1, h3)


class Lever(Kind):
    id, label, set = "lever", "Clamping lever", "Controls"
    words = ("handle lever", "hendel", "klemhendel", "Klemmhebel")
    start = {"length": 78, "angle": 0}
    fields = (Field("length", "Length", 50, 140, table=tuple(LEVERS)),
              Field("angle", "Angle", -180, 180, unit="deg", step=5))
    looks = LOOKS_C
    places = ("face", "round")
    tries = ("78", "M10", "108 x 45")

    def read(self, text, s):
        m = re.search(r"\bm\s*(\d+)", str(text).lower())
        if m:
            thread = nearest(float(m[1]), [r[0] for r in LEVERS.values()])
            got = self.with_(s, length=next(k for k, r in LEVERS.items() if r[0] == thread))
            note = "" if thread == float(m[1]) else f"M{m[1]} does not exist: M{num(thread)} is the nearest"
            return Typed(got.s, say(note, got.note))
        return super().read(text, s)

    def fit(self, s, dia):
        if not (isinstance(dia, (int, float)) and math.isfinite(dia)) or dia <= 0:
            return Typed(s)
        thread = nearest(dia, [r[0] for r in LEVERS.values()])
        return self.with_(s, length=next(k for k, r in LEVERS.items() if r[0] == thread))

    def parts(self, s):
        L = s["length"]
        thread, hub, boss, h1, h3 = between(LEVERS, L)
        turn = R("z", s["angle"])
        boss_part = [Turn(poly((0, 0), (boss / 2, 0), (boss / 2, h1 * 0.55), (hub / 2, h1 * 0.55), (hub / 2, h1),
                               (0, h1)), m=turn)]
        end = L - hub / 3                         # length runs to the outside of the round tip
        arm = bar([(0, 0, h1 - hub / 4), (0.25 * L, 0, h1 - hub / 4), (end, 0, h3 - hub / 4)], hub / 4, bend=hub)
        tip = [Turn(poly((0, 0), (hub / 3, 0), (hub / 3, hub / 2, hub / 4), (0, hub / 2)), m=turn @ T(end, 0, h3 - hub / 2))]
        return {"Lever": {"Boss": ("body", boss_part), "Arm": ("body", [Copies(arm, [turn])]), "End": ("body", tip)},
                "": {"Thread": ("plate", [tube(0, thread / 2, -1.6 * thread, 0.0)])}}

    def joints(self, s):
        return [Joint("Lever", "Lever", (0, 0, 0), (0, 0, 1))]


# ---- castor ------------------------------------------------------------------------------------------------------------

# wheel Ø: (width, height in all, offset, plate long, plate wide, holes long, holes wide, hole Ø)
CASTORS = {75: (32, 108, 40, 100, 85, 80, 60, 9), 80: (37, 110, 40, 100, 85, 80, 60, 9), 100: (30, 128, 37, 100, 85, 80, 60, 9),
           125: (37, 155, 40, 105, 80, 80, 60, 9), 160: (40, 195, 55, 135, 110, 105, 80, 11),
           200: (50, 235, 60, 135, 110, 105, 80, 11)}


class Castor(Kind):
    id, label, set = "castor", "Castor", "Handling"
    words = ("caster", "swivel wheel", "zwenkwiel", "bokwiel", "Lenkrolle", "Bockrolle")
    start = {"d": 125, "type": "swivel"}
    fields = (Field("d", "Wheel diameter", 50, 250, table=tuple(CASTORS)),
              Field("type", "Type", choices=(("swivel", "Swivel"), ("fixed", "Fixed"))))
    looks = LOOKS_C
    places = ("face",)
    tries = ("125", "160 fixed", "100")

    def read(self, text, s):
        low = str(text).lower()
        if "fix" in low or "bok" in low:
            s = {**s, "type": "fixed"}
        elif "swivel" in low or "zwenk" in low:
            s = {**s, "type": "swivel"}
        if not re.search(r"\d", low):
            return Typed(self.settle(s).s, "" if s["type"] in low else self.hint())
        return super().read(text, s)

    def text(self, s):
        return f"{num(s['d'])} {s['type']}"

    def _row(self, d):
        return between(CASTORS, d)

    def parts(self, s):
        D = s["d"]
        w, H, off, pl, pw, hl, hw, hole = self._row(D)
        t = 4.0
        if s["type"] == "fixed":
            off = 0.0
        holes = [(x, y, hole / 2) for x in (-hl / 2, hl / 2) for y in (-hw / 2, hw / 2)]
        top = [Plate(poly((-pl / 2, -pw / 2, 6), (pl / 2, -pw / 2, 6), (pl / 2, pw / 2, 6), (-pl / 2, pw / 2, 6)), 0, t,
                     holes=holes)]
        neck = min(pw, pl) * 0.36
        zw = H - D / 2                                                   # the wheel's middle
        out = {"": {"Top plate": ("plate", top)}}
        if s["type"] == "swivel":
            out[""]["Bearing ring"] = ("plate", [tube(0, neck, t, t + 8)])
        crown_z = t + 8
        side = w / 2 + 3
        ay = max(10.0, D * 0.07)
        cheek = [(-0.62 * neck - 6, crown_z + 0.5), (0.62 * neck + 6, crown_z + 0.5), (off + ay * 1.3, zw), (off + ay * 0.7, zw + ay),
                 (off - ay * 0.7, zw + ay), (off - ay * 1.3, zw)]
        # the cheeks: (x, z) outlines, stood up in the x-z plane
        up = T(0, 0, 0)
        up[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]                  # outline y -> part z, plate z -> part -y
        cheeks = [Plate(poly(*cheek), -(side + 3), -side, m=up), Plate(poly(*cheek), side, side + 3, m=up)]
        crown = box(-neck * 0.62 - 5.5, -side - 1, crown_z, neck * 0.62 + 5.5, side + 1, crown_z + 5)    # no face in a cheek's plane
        out["Fork"] = {"Fork": ("plate", [crown, *cheeks]),
                       "Axle": ("chrome", [tube(0, max(4.0, D * 0.035), -(side + 6), side + 6,
                                                m=T(off, 0, zw) @ R("x", -90))])}
        axle = T(off, 0, zw) @ R("x", -90)
        bore = max(4.0, D * 0.035) + 0.3                                 # the wheel runs free on its axle
        rim_r = 0.62 * D / 2
        out["Wheel"] = {"Tyre": ("tread", [Turn(poly((rim_r, -w / 2 + 2), (D / 2, -w / 2 + 2, w * 0.2),
                                                     (D / 2, w / 2 - 2, w * 0.2), (rim_r, w / 2 - 2)), m=axle)]),
                        "Rim": ("enclosure", [Turn(poly((bore, -w / 2), (rim_r + 0.5, -w / 2), (rim_r + 0.5, w / 2), (bore, w / 2)),
                                                   m=axle)])}
        return out

    def joints(self, s):
        D = s["d"]
        _w, H, off, *_ = self._row(D)
        if s["type"] == "fixed":
            return [Joint("Wheel", "Wheel", (0, 0, H - D / 2), (0, 1, 0))]
        return [Joint("Swivel", "Fork", (0, 0, 0), (0, 0, 1)),
                Joint("Wheel", "Wheel", (off, 0, H - D / 2), (0, 1, 0), on="Swivel")]

    def arrows(self, s):
        D = s["d"]
        _w, H, off, *_ = self._row(D)
        off = 0 if s["type"] == "fixed" else off
        return [Arrow("d", (off + D / 2, 0, H - D / 2), (1, 0, 0), D, 2.0, "Wheel diameter")]


# ---- pressure gauge ------------------------------------------------------------------------------------------------------

# nominal size: (thread outside Ø, across flats, case depth)
GAUGES = {40: (9.7, 14, 26), 50: (13.2, 14, 28), 63: (13.2, 14, 32), 80: (21, 22, 34), 100: (21, 22, 39), 160: (21, 22, 49)}


class Gauge(Kind):
    id, label, set = "gauge", "Pressure gauge", "Controls"
    words = ("manometer", "Manometer", "meter")
    start = {"size": 63, "mount": "bottom"}
    fields = (Field("size", "Size", 30, 200, table=tuple(GAUGES)),
              Field("mount", "Connection", choices=(("bottom", "Below"), ("back", "At the back"))))
    looks = LOOKS_C
    places = ("face", "round")
    tries = ("63", "100 back")

    def read(self, text, s):
        low = str(text).lower()
        if "back" in low or "achter" in low:
            s = {**s, "mount": "back"}
        elif "bottom" in low or "onder" in low or "below" in low:
            s = {**s, "mount": "bottom"}
        if not re.search(r"\d", low):
            return Typed(self.settle(s).s, "" if "back" in low or "bottom" in low else self.hint())
        return super().read(text, s)

    def text(self, s):
        return f"{num(s['size'])} {'back' if s['mount'] == 'back' else 'bottom'}"

    def _row(self, s):
        return between(GAUGES, s["size"])

    def fit(self, s, dia):
        if not (isinstance(dia, (int, float)) and math.isfinite(dia)) or dia <= 0:
            return Typed(s)
        th = nearest(dia, [r[0] for r in GAUGES.values()])
        return self.with_(s, size=min(k for k, r in GAUGES.items() if r[0] == th and k >= (50 if th > 10 else 40)))

    def parts(self, s):
        D = s["size"]
        th, flats, deep = self._row(s)
        r = D / 2
        low = 0.0 if s["mount"] == "back" else 1.9 * th
        stem = [tube(0, th / 2, -1.2 * th, 0.5), Plate(hexagon(flats), 0, 0.55 * th)]
        if s["mount"] == "bottom":
            zc = low + r
            stem.append(tube(0, th * 0.45, 0.5 * th, low + 2))
            front = T(0, 0, zc) @ R("x", 90)                             # the dial looks along -y
            case_back = -deep / 2
        else:
            zc = 0.0
            front = T(0, 0, deep + 0.5 * th)
            case_back = -deep
        case = [Turn(poly((0, case_back), (r, case_back, 2), (r, case_back + deep - 2), (r - 2, case_back + deep),
                          (r - 5, case_back + deep), (r - 5, case_back + deep - 6), (0, case_back + deep - 6)), m=front)]
        fz = case_back + deep
        dial = [tube(0, r - 5, fz - 6, fz - 5, m=front)]
        ticks = []
        for i in range(11):
            a = -135 + 27 * i
            ticks.append(Plate(poly((-r * 0.012, r * 0.62), (r * 0.012, r * 0.62), (r * 0.012, r * 0.78), (-r * 0.012, r * 0.78)),
                               fz - 5.2, fz - 4.6, m=front @ R("z", -a)))
        needle = [Plate(poly((-r * 0.04, -r * 0.14), (r * 0.04, -r * 0.14), (r * 0.006, r * 0.7), (-r * 0.006, r * 0.7)),
                        fz - 4.4, fz - 3.8, m=front @ R("z", 135)),
                  tube(0, r * 0.08, fz - 4.8, fz - 3.4, m=front)]
        return {"": {"Connection": ("plate", stem), "Case": ("chrome", case), "Dial": ("dial", dial), "Scale": ("body", ticks)},
                "Needle": {"Needle": ("red", needle)}}

    def joints(self, s):
        _th, _f, deep = self._row(s)
        th = self._row(s)[0]
        if s["mount"] == "bottom":
            return [Joint("Needle", "Needle", (0, 0, 1.9 * th + s["size"] / 2), (0, -1, 0))]
        return [Joint("Needle", "Needle", (0, 0, deep + 0.5 * th), (0, 0, 1))]

    def arrows(self, s):
        low = 0 if s["mount"] == "back" else 1.9 * self._row(s)[0] + s["size"] / 2
        return [Arrow("size", (s["size"] / 2, 0, low), (1, 0, 0), s["size"], 2.0, "Size")]


# ---- sensor ---------------------------------------------------------------------------------------------------------------

# thread: (pitch, body length, across flats, nut thickness)
SENSORS = {8: (1, 50, 13, 4), 12: (1, 50, 17, 4), 18: (1, 52.5, 24, 4), 30: (1.5, 50, 36, 5)}


class Sensor(Kind):
    id, label, set = "sensor", "Sensor", "Controls"
    words = ("proximity switch", "inductive sensor", "naderingsschakelaar", "Näherungsschalter")
    start = {"d": 18, "face": "flush"}
    fields = (Field("d", "Thread", 4, 40, table=tuple(SENSORS), unit=""),
              Field("face", "Face", choices=(("flush", "Flush"), ("out", "Standing out"))))
    looks = LOOKS_C
    places = ("face", "round")
    tries = ("M18", "M12", "M30 out")

    def called(self, key, v, s):
        return f"M{num(v)}" if key == "d" else super().called(key, v, s)

    def read(self, text, s):
        low = str(text).lower()
        if "out" in low:
            s = {**s, "face": "out"}
        elif "flush" in low:
            s = {**s, "face": "flush"}
        if not re.search(r"\d", low):
            return Typed(self.settle(s).s, "" if "out" in low or "flush" in low else self.hint())
        return super().read(text, s)

    def text(self, s):
        return f"M{num(s['d'])} {s['face']}"

    def fit(self, s, dia):
        if not (isinstance(dia, (int, float)) and math.isfinite(dia)) or dia <= 0:
            return Typed(s)
        return self.with_(s, d=nearest(dia, list(SENSORS)))

    def parts(self, s):
        d = s["d"]
        _p, L, af, m = between(SENSORS, d)
        r = d / 2 * 0.97
        nose = 0.3 * L
        out_by = 0.35 * d if s["face"] == "out" else 1.0
        body = [tube(0, r, -L + nose, nose - out_by)]
        front = [tube(0, r * 0.92, nose - out_by - 0.5, nose)]
        nuts = [Plate(hexagon(af), 0, m, holes=[(0, 0, r)]), Plate(hexagon(af), -m - 3, -3, holes=[(0, 0, r)])]
        tail = [tube(0, r * 0.62, -L + nose - 8, -L + nose + 0.5), tube(0, max(1.8, d * 0.14), -L + nose - 34, -L + nose - 7)]
        return {"": {"Body": ("chrome", body), "Sensing face": ("blue", front), "Nuts": ("chrome", nuts),
                     "Cable": ("body", tail)}}


# ---- light fitting ----------------------------------------------------------------------------------------------------------

LIGHTS = {600: (80, 70), 1200: (80, 70), 1500: (80, 70)}                 # length: (width, height)


class LightFitting(Kind):
    id, label, set = "light_fitting", "Light fitting", "Controls"
    words = ("lamp", "luminaire", "LED lamp", "tl", "armatuur", "Leuchte")
    start = {"length": 1200}
    fields = (Field("length", "Length", 300, 3000, table=tuple(LIGHTS)),)
    looks = LOOKS_C
    tries = ("1200", "600", "1500")

    def parts(self, s):
        L = s["length"]
        w, h = between(LIGHTS, L) if L <= 1500 else (80, 70)
        x = L / 2
        base = [box(-x + 8, -w / 2, 0, x - 8, w / 2, h * 0.45)]
        caps = [box(-x, -w / 2 - 1, 0, -x + 8.5, w / 2 + 1, h * 0.92, 2), box(x - 8.5, -w / 2 - 1, 0, x, w / 2 + 1, h * 0.92, 2)]
        diffuser = [box(-x + 8.5, -w * 0.45, h * 0.45 - 0.5, x - 8.5, w * 0.45, h * 0.9, w * 0.1)]
        return {"": {"Housing": ("enclosure", base), "End caps": ("plinth", caps), "Diffuser": ("lit", diffuser)}}

    def arrows(self, s):
        return [Arrow("length", (s["length"] / 2, 0, 20), (1, 0, 0), s["length"], 2.0, "Length")]


KINDS = (Cabinet(), ButtonBox(), SignalLamp(), Handwheel(), Handle(), Knob(), Lever(), Castor(), Gauge(), Sensor(),
         LightFitting())
