"""Private access and the ground at buildings (1035f, tasks/1035/f-API.md).

Work in a frontage frame. Cut top surfaces against one another in plan
before triangulation. A single eased profile serves *all* the joints.
"""

from __future__ import annotations

import itertools
import math
import random
from functools import lru_cache

from manifold3d import CrossSection as Region
from manifold3d import triangulate

from . import garden_life as garden
from . import place_region

# sRGB, roughness, grain size (m). The three clays share the same bedding.
FINISH = {
    "clinker": ("a56446", 0.78, 0.008),
    "burnt": ("814536", 0.8, 0.009),
    "fired": ("b17556", 0.77, 0.008),
    "joint": ("64574c", 0.94, 0.012),
    "asphalt": ("555353", 0.84, 0.011),
    "sand": ("c6ac7d", 0.94, 0.005),
    "grass": ("768244", 0.91, 0.03),
    "slabs": ("afa99b", 0.82, 0.02),
    "printed": ("b69279", 0.82, 0.016),
    "grass_stones": ("91917d", .87, .018),
    "strips": ("aaa596", 0.82, 0.014),
    "gravel": ("a59886", 0.9, 0.038),
    "concrete": ("aca99e", 0.8, 0.02),
    "steel": ("767f82", 0.34, 0.002),
    "rubber": ("363432", 0.94, 0.004),
    "channel": ("282c30", 0.88, 0.01),
    "leaf": ("506736", 0.72, 0.07),
    "bin": ("354d41", 0.58, 0.007),
    "paint": ("ece8d6", 0.74, 0.005),
    "yellow": ("dfab46", 0.71, 0.006),
    "granite": ("878381", 0.86, 0.007),
}
_PAVING = {
    "brick": "clinker",
    "paving_stones": "clinker",
    "sett": "clinker",
    "concrete_blocks": "clinker",
    "concrete:plates": "slabs",
    "concrete_flags": "slabs",
    "grass_paver": "grass_stones", "grass_pavers": "grass_stones",
    "tactile_tile": "slabs",
    "fine_gravel": "gravel",
    "unpaved": "gravel",
    "compacted": "gravel",
    "concrete:lanes": "strips",
    "paved": "asphalt",
}
# Finish, clear width and the order in which a small plot spends its space.
# Scenery estimates. The road and building already own their thresholds.
FRONTAGES = {
    "NL": ("clinker", 2.9, "letterbox bike bins garden"),
    "BE": ("grass_stones", 3.1, "letterbox gate lamp garden"),
    "DE": ("grass_stones", 3., "letterbox bins carport bike"),
    "DK": ("strips", 3., "letterbox carport bike garden bins"),
    "NO": ("gravel", 3.4, "letterbox lamp carport bins"),
    "GB": ("gravel", 2.8, "letterbox gate garden bins"),
    "FR": ("gravel", 3.2, "letterbox gate lamp garden"),
    "IT": ("slabs", 3., "letterbox gate lamp"),
    "ES": ("slabs", 3.25, "letterbox lamp gate garden"),
    "PL": ("clinker", 3.2, "letterbox gate bins bike"),
    "US": ("asphalt", 3.5, "letterbox lamp garden"),
    "JP": ("concrete", 2.7, "letterbox carport bike lamp"),
}
_YARDS = {
    "hall": "apron",
    "shop": "delivery",
    "school": "playground",
    "church": "square",
    "office": "forecourt",
    "hospital": "drop_off",
    "fuel": "filling",
    "farm": "farmyard",
}
_KINDS = {
    "apartments": "flats",
    "warehouse": "hall",
    "industrial": "hall",
    "retail": "shop",
    "commercial": "office",
    "farmyard": "farm",
    "farm_auxiliary": "farm",
    "place_of_worship": "church",
    "petrol": "fuel",
    "mansion": "villa",
}


def _surface(name):
    return _PAVING.get(name, name)


def _rect(x, y, w, d):
    return Region.square((w, d), True).translate((x, y))


def _stroke(line, w):
    parts = [
        garden._box(garden._mid(a, b), garden._angle(a, b), math.dist(a, b), w)
        for a, b in itertools.pairwise(line)
        if a != b
    ]
    if len(line) > 2:
        cap = Region.circle(w / 2, 24)
        parts.extend(cap.translate(p) for p in line[1:-1])
    return garden._union(parts)


def _xy(p):
    x, y = map(float, p)
    if not (abs(x) < 1e6 and abs(y) < 1e6):
        raise ValueError("Invalid local point")
    return x, y


def _rings(shape):
    return [ring.tolist() for ring in shape.to_polygons()]


@lru_cache(maxsize=256)
def _local(country, year):
    return place_region.for_country(country, year)


class _Site:
    def __init__(self, row, country, seed, detail, edits, out):
        self.row, self.detail, self.edits, self.out = row, detail, edits, out
        self.key = str(row["id"]) + "/"
        self.seed = str(seed) + self.key
        self.local = _local(country, row.get("year"))
        a, b = map(_xy, row["street"])
        self.length = math.dist(a, b)
        if self.length < 0.1:
            raise ValueError("No street edge")
        self.c, self.s = (b[0] - a[0]) / self.length, (b[1] - a[1]) / self.length
        self.origin = a
        if sum(self.point(p)[1] for p in row["building"]) < 0:
            self.origin = b
            self.c, self.s = -self.c, -self.s
        self.house = self.region(row["building"])
        self.plot = self.region(row["plot"])
        if self.house.area() < 0.1 or self.plot.area() < 1:
            raise ValueError("Missing or broken outline")
        self.space = self.plot - self.house
        for ring in row.get("blocked", ()):
            self.space -= self.region(ring)
        self.x0, self.front, self.x1, self.back = self.house.bounds()
        self.left, _, self.right, self.end = self.plot.bounds()
        for key in ("shared", "dock"):
            ids = row.get(key + "_ids")
            if ids is not None and (
                len(ids) != len(row.get("shared" if key == "shared" else "docks", ()))
                or len(set(map(str, ids))) != len(ids)
            ):
                raise ValueError("Give each threshold one unique id")
        if self.right - self.left > 500 or self.end > 500 or self.length > 500:
            raise ValueError("Split large sites at 500 m")
        if self.end <= 0 or self.front < -0.001:
            raise ValueError("Building crosses street edge")
        self.space ^= _rect((self.left + self.right) / 2, self.end / 2, self.right - self.left + 1, self.end)
        self.z = float(row.get("street_z", 0))
        self.rise = float(row.get("level", self.z)) - self.z
        if not math.isfinite(self.z + self.rise):
            raise ValueError("Invalid fitted level")
        # Ramp up and down over 2.4 m. Four chords per transition.
        d = max(0.001, self.front)
        self.ease = min(d / 2, 2.4)
        self.grade = self.rise / (d - self.ease)
        self.cuts = (
            sorted({y for i in range(5) for y in (self.ease * i / 4, d - self.ease * i / 4)}) if self.rise else []
        )
        self.steep = abs(self.grade) > 0.15000001 or abs(self.grade) / self.ease > 0.08
        tags = row.get("tags", {})
        name = (
            row.get("kind")
            or tags.get("amenity")
            or ("shop" if tags.get("shop") else tags.get("building", "house"))
        )
        self.kind = "hall" if row.get("docks") and name not in _YARDS else _KINDS.get(name, name)
        self.paving = _surface(self.local["paving"])
        self.specified = row.get("surface") or tags.get("surface")
        code = str(country).upper()
        self.regional = FRONTAGES.get("GB" if code == "UK" else code)
        finish, self.drive_width, _ = self.regional or (self.paving, 2.9, "")
        self.material = self.specified or ("gravel" if self.kind == "farm" else finish)
        self.layout = row.get("layout") or self.choose()
        self.door = self.point(row["door"]) if row.get("door") is not None else self.facing()
        self.paved = Region()
        self.keep = Region()
        self.fittings = Region()
        self.contacts = []
        self.routes = []
        self.inferred = {}
        self.ids = set()
        self.yard = Region()

    def point(self, p):
        x, y = _xy(p)
        x -= self.origin[0]
        y -= self.origin[1]
        return self.c * x + self.s * y, self.c * y - self.s * x

    def delta(self, p):
        x, y = _xy(p)
        return self.c * x + self.s * y, self.c * y - self.s * x

    def world(self, x, y):
        return self.origin[0] + self.c * x - self.s * y, self.origin[1] + self.s * x + self.c * y

    def region(self, ring):
        return garden._region([self.point(p) for p in ring])

    def height(self, y):
        if not self.rise or y <= 0:
            return self.z
        if y >= self.front:
            return self.z + self.rise
        a = self.ease
        if y < a:
            return self.z + self.grade * y * y / (2 * a)
        if y > self.front - a:
            return self.z + self.rise - self.grade * (self.front - y) ** 2 / (2 * a)
        return self.z + self.grade * (y - a / 2)

    def facing(self):
        edges = [e for ring in _rings(self.house) for e in garden._edges(ring)]
        return garden._mid(*min(edges, key=lambda e: garden._mid(*e)[1] - 0.1 * math.dist(*e)))

    def choose(self):
        if self.row.get("shared") or self.kind == "flats":
            return "shared"
        if self.kind == "villa" and self.front >= 12 and self.length >= 20:
            return "u"
        if self.kind == "farm":
            return "farm"
        if self.kind in _YARDS:
            return "walk"
        if self.front < 5 and "garage" not in self.row:
            return "walk"
        if self.local.get("house_style") == "nl_thirties" and "garage" not in self.row:
            return "walk"
        if self.local["profile"] in ("US", "AU") and self.length >= 17:
            return "double"
        if "garage" not in self.row and max(self.x0 - self.left, self.right - self.x1) > 3.4:
            return "side"
        return "single"

    def omit(self, name, why):
        self.out["left_out"].append({"id": self.key + name, "why": why})

    def edit(self, name):
        return self.edits.get(self.key + name, {})

    def add(self, name, kind, shape, finish, *, guess=True, line=(), width=0, base=False, **data):
        edit = self.edit(name)
        if edit.get("delete") or shape.area() < 1e-6:
            return
        if name in self.ids:
            raise ValueError("Duplicate piece id")
        if not line and "move" in edit:
            shape = shape.translate(self.delta(edit["move"]))
            outdoor = name in ("gate", "letterbox", "lamp", "carport", "garden") or (
                name in ("bins", "bike") and self.kind not in _YARDS)
            # A displaced canopy must still straddle the full driveway.
            if kind == "carport":
                a, b, c, d = shape.bounds()
                opening = _rect((a+c)/2, (b+d)/2, c-a-.57, d-b)
                if not garden._contains(self.paved, opening):
                    self.omit(name, "Keep the roof over the drive")
                    return
            fixture = outdoor or kind in ("island", "bins", "pump", "bike", "bay", "court", "cellar", "downpipe")
            if (
                not garden._contains(self.space, shape)
                or (shape ^ self.fittings).area() > 1e-6
                or (fixture and kind != "carport" and (shape ^ self.keep).area() > 1e-6)
                or (outdoor and kind != "carport" and (shape ^ self.paved).area() > 1e-6)
                or (base and (shape ^ self.paved).area() > 1e-6)
                or (not base and not outdoor and kind not in ("wing", "drain") and not garden._contains(self.paved, shape))
            ):
                self.omit(name, "Edit outside free ground")
                return
        self.ids.add(name)
        finish = _surface(edit.get("surface", finish))
        piece = dict(id=self.key + name, kind=kind, surface=finish, guess=guess, **data)
        if name in self.inferred:
            piece["guesses"] = self.inferred[name]
        if line:
            piece.update(line=[(*self.world(x, y), self.height(y)) for x, y in line], width=width)
        piece["rings"] = [[self.world(x, y) for x, y in ring] for ring in _rings(shape)]
        mesh = _Mesh(self)
        mesh.draw(kind, shape, finish, random.Random(self.seed + name), data)
        piece["mesh"] = {"verts": mesh.v, "faces": mesh.f, "materials": mesh.m}
        self.out["pieces"].append(piece)
        if base:
            self.paved += shape
        elif kind not in ("stripe", "bay"):
            self.fittings += shape
        return shape

    def mark(self, name, kind, line, width):
        edit = self.edit(name)
        if edit.get("delete"):
            return
        dx, dy = self.delta(edit.get("move", (0, 0)))
        points = [(x + dx, y + dy) for x, y in line]
        if not garden._contains(self.space, _stroke(points, width)):
            return
        self.out["marks"].append(
            {
                "id": self.key + name,
                "kind": kind,
                "guess": True,
                "width": width,
                "line": [(*self.world(x, y), self.height(y)) for x, y in points],
            }
        )

    def route(self, name, kind, points, width, material, mapped=False, quiet=False):
        edit = self.edit(name)
        if edit.get("delete"):
            return False
        threshold = points[-1] if points else None
        if "line" in edit:
            points = list(map(self.point, edit["line"]))
        dx, dy = self.delta(edit.get("move", (0, 0)))
        points = [(x + dx, y + dy) for x, y in points]
        line = []
        for p in points:
            if not line or math.dist(p, line[-1]) > 0.001:
                line.append(p)
        width = float(edit.get("width", width))

        def miss(why):
            if not quiet:
                self.omit(name, why)
            return False

        if len(line) < 2 or len(line) > 2048 or not 0.4 <= width <= 20:
            return miss("Bad width or short line")
        if abs(line[-1][1]) < abs(line[0][1]):
            line.reverse()
        if abs(line[0][1]) > 0.001 or not 0 <= line[0][0] <= self.length:
            return miss("No contact with this street")
        if kind != "walk" and self.steep:
            return miss("Grade or change of grade too steep for wheels")
        if kind == "truck":
            if width < 3.6:
                return miss("Too narrow for a truck")
            if len(line) != 2 or math.dist(line[-1], threshold) > 0.001 or abs(line[0][0] - line[-1][0]) > 0.001:
                return miss("A straight reverse must still reach the dock")
        # A diagonal mouth is cut *along* the kerb, not normal to the
        # centreline. Extend only the two end caps, never clip an obstacle.
        shape = _stroke(line, width)
        for start in [True, False]:
            a, b = (line[0], line[1]) if start else (line[-1], line[-2])
            if abs(a[1]) < 0.001:
                sine = (b[1] - a[1]) / math.dist(a, b)
                if sine < 0.2 or not width / (2 * sine) - 1e-6 <= a[0] <= self.length - width / (2 * sine) + 1e-6:
                    return miss("Skew mouth outside frontage")
                if sine < 0.999999:
                    shape += _stroke([(2 * a[0] - b[0], 2 * a[1] - b[1]), a], width)
                    shape ^= _rect((self.left + self.right) / 2, self.end / 2, self.right - self.left + 1, self.end)
        if mapped and abs(line[-1][1] - self.front) < 0.001:
            a, b = line[-1], line[-2]
            if abs(a[0] - b[0]) > 0.001 and b[1] < a[1]:
                shape += _stroke([a, (2 * a[0] - b[0], 2 * a[1] - b[1])], width)
                shape ^= _rect((self.left + self.right) / 2, self.front / 2, self.right - self.left + 1, self.front)
                if any(point[1] > self.front + 0.001 for point in line):
                    return miss("Approach crosses threshold")

        if shape.area() < 1e-6 or not garden._contains(self.space, shape):
            return miss("No clear full-width approach")
        material = _surface(edit.get("surface", material))
        self.routes.append((name, kind, line, width, material, shape, mapped))
        self.keep += shape
        for start in [True, False]:
            a, b = (line[0], line[1]) if start else (line[-1], line[-2])
            length = math.dist(a, b)
            u, v = self.world(*a), self.world(*b)
            self.out["ends"].append(
                {
                    "id": self.key + name,
                    "line": [(*v, self.height(b[1])), (*u, self.height(a[1]))],
                    "level": self.height(a[1]),
                    "width": width,
                    "cross_fall": 0.0,
                    "direction": ((u[0] - v[0]) / length, (u[1] - v[1]) / length),
                    "surface": material,
                }
            )
            if abs(a[1]) < 0.001:
                self.contacts.append((name + ("" if start else "/exit"), a[0], width * length / (b[1] - a[1])))
        return True

    def approach(self, name, p, w, kind="drive"):
        x, y = p
        if abs(y) < 0.001 and 0 <= x <= self.length:
            return
        if any(math.dist(p, r[2][-1]) < 0.05 and (kind == "walk" or r[1] != "walk") for r in self.routes):
            return
        material = self.paving if kind == "walk" else self.material
        opts = [[(x, 0), p]]
        if kind == "walk" and not garden._contains(self.space, _stroke(opts[0], w)):
            for offset in (0, -2, 2, -5, 5, -10, 10):
                gate = min(self.length - w / 2, max(w / 2, x + offset)), 0.0
                path = garden._walk(self.space, p, gate)
                if path:
                    opts.append(path[::-1])
        for option in opts:
            if self.route(name, kind, option, w, material, quiet=True):
                return
            if w == 5.6 and "layout" not in self.row and self.route(name, kind, option, 2.9, material, quiet=True):
                return
        if not self.edit(name).get("delete"):
            self.omit(name, "No safe approach within this plot")

    def access(self):
        row = self.row
        suppressed = set()
        known_drives = False
        for way in row.get("drives", ()):
            tags = way.get("tags", {})
            walk = tags.get("highway") in ("path", "footway", "steps")
            width = way.get("width", tags.get("width", 0.9 if walk else 2.9))
            try:
                width = float(str(width).removesuffix("m"))
            except ValueError:
                width = 0.9 if walk else 2.9
            name = "map/" + str(way["id"])
            self.inferred[name] = [
                k
                for k in ("width", "surface")
                if k not in tags and k not in self.edit(name) and not (k == "width" and k in way)
            ]
            known_drives |= not walk
            line = list(map(self.point, way["line"]))
            if self.edit(name) and line:
                # A moved or deleted map way owns its original contact too.
                for target in ("garage", "door", "shed"):
                    point = self.point(row[target]) if target in row else self.door if target == "door" else None
                    if point and min(math.dist(point, line[0]), math.dist(point, line[-1])) < 0.05:
                        suppressed.add(target)
            self.route(name, "walk" if walk else "drive", line, width, tags.get("surface", self.material), True)
        self.docks = []
        if self.kind == "hall" or row.get("docks"):
            docks = (
                list(map(self.point, row["docks"])) if "docks" in row else [((self.x0 + self.x1) / 2, self.front)]
            )
            for i, (x, y) in enumerate(docks):
                name = "dock/" + str(row["dock_ids"][i] if "dock_ids" in row else i)
                # Full swept envelope for a straight reverse and a turn on the apron.
                circle = Region.circle(12, 48).translate((x, y - 12.5))
                if self.edit(name).get("delete"):
                    continue
                if self.edit("yard").get("delete") or "move" in self.edit("yard"):
                    self.omit(name, "The edited apron cannot guarantee a turn")
                elif y < 24.5 or not garden._contains(self.space, circle):
                    self.omit(name, "No 24 m turning circle")
                elif self.route(name, "truck", [(x, 0), (x, y)], 4, "concrete"):
                    self.keep += circle
                    self.docks.append((name, x, y))
                    self.out["turns"].append(
                        {"id": self.key + name, "centre": self.world(x, y - 12.5), "radius": 12.0}
                    )
        layout = self.layout
        if not known_drives and layout != "walk" and not self.steep:
            w = {"double": 5.6, "farm": 5.0, "shared": 3.6}.get(layout, self.drive_width)
            x = (self.x0 + self.x1) / 2
            if layout == "u":
                r = min(self.front * 0.38, (self.length - 3.4) / 4)
                y = self.front - 2.0
                line = [(x - 2 * r, 0.0)]
                for centre, start in [(x - r, math.pi), (x + r, math.pi / 2)]:
                    for j in range(13):
                        angle = start - j * math.pi / 24
                        line.append((centre + r * math.cos(angle), y - r + r * math.sin(angle)))
                line.append((x + 2 * r, 0.0))
                if r < 4 or not self.route("loop", "drive", line, w, self.material, quiet=True):
                    self.omit("loop", "No room for both bends")
            elif layout == "side":
                offset = max(1.7, w / 2 + .2)
                x = self.x0 - offset if self.x0 - self.left > self.right - self.x1 else self.x1 + offset
                self.approach("side", (x, self.back), w)
            elif "garage" not in row:
                x = self.x1 - w / 2 if self.door[0] < (self.x0 + self.x1) / 2 else self.x0 + w / 2
                self.approach("drive", (x, self.front), w)
        if "garage" in row and "garage" not in suppressed:
            self.approach("garage", self.point(row["garage"]), {"double": 5.6, "shared": 3.6}.get(layout, self.drive_width))
        for i, p in enumerate(row.get("shared", ())):
            name = "shared/" + str(row["shared_ids"][i] if "shared_ids" in row else i)
            x, y = self.point(p)
            trunk = next((r for r in self.routes if r[1] == "drive"), None)
            if trunk and y >= 7:
                t = trunk[2][0][0]
                self.route(name, "drive", [(t, 0), (t, 2), (x, y - 2), (x, y)], 2.9, self.material)
            else:
                self.approach(name, (x, y), 2.9)
        if "shed" in row and "shed" not in suppressed:
            self.approach("shed", self.point(row["shed"]), 0.9, "walk")
        if "door" not in suppressed:
            self.approach("door", self.door, 0.9, "walk")

    def commercial(self):
        if self.kind not in _YARDS:
            return
        if self.steep and self.kind not in ("school", "church"):
            self.omit("yard", "Grade too steep for vehicles")
            return
        y = self.front
        lo, hi = self.left + 0.6, self.right - 0.6
        if self.kind == "church":
            x = self.door[0]
            lo, hi = x - 6, x + 6
        start = max(1.0, y - 10) if self.kind == "church" else 0.45
        if self.kind == "farm":
            start = min(4., .36 * y)
        if self.kind == "shop":
            start = self.back
            y = self.end - 0.6
        if y <= start or hi <= lo:
            return
        self.yard = self.space ^ _rect((lo + hi) / 2, (start + y) / 2, hi - lo, y - start)
        if self.kind == "shop" and not self.steep:
            for x in (self.x1 + 2.25, self.x0 - 2.25):
                # Keep the loading area beside the rear shutter clear of bays.
                sign = 1 if x > self.x1 else -1
                unloading = _rect(x - sign * 3, start + 3.5, 9.5, 7.0)
                if garden._contains(self.space, unloading) and self.route(
                    "service", "delivery", [(x, 0), (x, min(y, start + 5))], 4, "asphalt", quiet=True
                ):
                    self.keep += unloading
                    break
            else:
                self.omit("service", "No delivery lane to the rear")
                self.yard = Region()
        if self.kind in ("office", "school", "fuel", "hospital", "hall") and not self.steep:
            # One through lane parallel to the façade. Preserve both street mouths.
            side = 1 if self.local["driving_side"] == "right" else -1
            if self.kind in ("hospital", "fuel") and hi - lo > 19 and y >= 11:
                a, b = (lo + 2.6, hi - 2.6) if side == 1 else (hi - 2.6, lo + 2.6)
                line = [(a, 0)]
                for i in range(9):
                    t = i * math.pi / 16
                    line.append((a + side * 4 * (1 - math.cos(t)), y - 7 + 4 * math.sin(t)))
                for i in range(9):
                    t = i * math.pi / 16
                    line.append((b - side * 4 * (1 - math.sin(t)), y - 7 + 4 * math.cos(t)))
                self.route("loop", "drive", line + [(b, 0)], 4, "asphalt")
            for x in [lo + 2.1, hi - 2.1]:
                lane = _rect(x, y / 2, 3.8, y)
                if (lane ^ self.keep).area() < 0.001 and self.route(
                    "fire", "fire_lane", [(x, 0), (x, y)], 3.8, "asphalt", quiet=True
                ):
                    break
        # A detached scrap of pavement on the other side of a canal isn't a yard.
        self.yard = garden._union(s for s in self.yard.decompose() if (s ^ self.keep).area() > 0.02)

    def ground(self):
        for name, kind, line, w, material, shape, mapped in self.routes:
            garage = name.startswith("shared/") or (
                "garage" in self.row and math.dist(line[-1], self.point(self.row["garage"])) < 0.1
            )
            if self.detail != "far" and (kind == "truck" or (garage and kind != "walk")):
                x, y = line[-1]
                drain = (_rect(x, y - 0.42, w - 0.12, 0.36) ^ shape) - self.paved
                actual = self.add(name + "/drain", "drain", drain, "steel")
                if actual is not None:
                    self.paved += actual
            self.add(name, kind, shape - self.paved, material, guess=not mapped, line=line, width=w, base=True)
            if kind != "walk":
                if len(line) > 2:
                    for side in (-1, 1):
                        track = []
                        for i, (x, y) in enumerate(line):
                            a, b = line[max(0, i - 1)], line[min(i + 1, len(line) - 1)]
                            scale = side * min(0.79, w * 0.27) / max(0.001, math.dist(a, b))
                            track.append((x - (b[1] - a[1]) * scale, y + (b[0] - a[0]) * scale))
                        self.mark(f"{name}/scuff/{side}", "turn", track, 0.21)
                if len(line) == 2 and line[-1][1] > 5 and kind == "drive":
                    x, y = line[-1]
                    self.mark(name + "/oil", "oil", [(x - 0.12, y - 1.6), (x + 0.12, y - 1.6)], 0.36)
        if self.kind in _YARDS:
            kind = _YARDS[self.kind]
            finish = {"hall": "concrete", "fuel": "concrete", "church": self.paving, "farm": "gravel"}.get(
                self.kind, "asphalt"
            )
            for _, x, y in self.docks:
                self.yard += Region.circle(12, 48).translate((x, y - 12.5))
            actual = self.add("yard", kind, self.yard - self.paved, self.specified or finish, base=True)
            if actual is None:
                self.yard = Region()
            elif "move" in self.edit("yard"):
                self.yard = actual
            for name, x, y in self.docks:
                for side in (-1, 1):
                    curve = [(x + side * 0.9 - 5 * (1 - t / 20) ** 2, y - 14 + t * 0.58) for t in range(21)]
                    self.mark(f"{name}/wear/{side}", "turn", curve, 0.28)
        if self.detail == "far":
            return
        cuts = Region()
        for name, x, w in self.contacts:
            strip = _rect(x, 0.10, w, 0.20) ^ self.paved
            self.add(name + "/gutter", "gutter", strip - cuts, "granite")
            sill = _rect(x, 0.30, w, 0.20) ^ self.paved
            self.add(name + "/kerb", "kerb", sill - cuts, "concrete", style=self.local["kerb"])
            cuts += strip + sill
        for name, x, w in self.contacts:
            for side in (-1, 1):
                cheek = _rect(x + side * (w / 2 + 0.38), 0.30, 0.76, 0.20)
                if garden._contains(self.space - self.paved, cheek) and (cheek ^ self.fittings).is_empty():
                    self.add(name + "/wing/" + str(side), "wing", cheek, "concrete", side=side)
        for name, kind, line, w, _, shape, _ in self.routes:
            if kind == "fire_lane":
                x, y = line[-1]
                for i in (-1, 1):
                    self.add(
                        name + str(i), "stripe", _rect(x + i * (w / 2 - 0.15), y / 2, 0.10, y - 1) ^ shape, "yellow"
                    )
            if kind == "truck":
                x, y = line[-1]
                for i in (-1, 1):
                    self.add(
                        name + "/guide/" + str(i), "stripe", _rect(x + i * 1.6, y - 6, 0.11, 10) ^ shape, "paint"
                    )
        self.wall()
        if self.regional and self.kind in ("house", "detached", "villa", "flats", "terrace", "residential", "yes", "farm"):
            self.frontage()
        if self.kind in _YARDS:
            self.equipment()

    def frontage(self):
        drive = next((route for route in self.routes if route[1] == "drive"), None)
        if not drive or self.front < 2:
            return
        _, _, line, width, _, path, _ = drive
        x = line[0][0]
        options = self.regional[2].split()
        if self.kind == "flats":
            options = ["letterbox", "bike", "bins", "lamp"]
        elif self.kind == "farm":
            options = ["gate", "letterbox", "lamp"]
        for item in options:
            if self.detail == "far" and item not in ("carport", "gate"):
                continue
            if self.edit(item).get("delete"):
                continue
            if item == "carport":
                # Four legs straddle a straight drive. There must be a clear
                # paved rectangle under the entire roof between the posts.
                if len(line) != 2 or abs(x-line[1][0]) > .01 or min(self.front, line[1][1]) < 6.7:
                    continue
                y = min(self.front, line[1][1]) - 3.7
                shape = _rect(x, y, width+.56, 5.2)
                if not garden._contains(path, _rect(x, y, width-.02, 5.2)):
                    continue
                if not garden._contains(self.space, shape) or ((shape - path) ^ (self.keep+self.fittings+self.paved)).area() > 1e-6:
                    continue
                self.add(item, item, shape, "steel")
                continue
            w, d, y = {"letterbox": (.44, .36, .86), "lamp": (.22, .22, 1.74),
                       "gate": (.25, 2.4, 1.77), "bins": (1.55, 1., self.front-1.3),
                       "bike": (2.65, 1.35, self.front-1.5), "garden": (2.7, 1.3, 1.16)}[item]
            sides = (1, -1) if self.door[0] <= x else (-1, 1)
            for margin in ((.09,) if item == "gate" else (.46, 1.3, 2.5, 4.1)):
                for side in sides:
                    shape = _rect(x+side*(width/2+w/2+margin), y, w, d)
                    if item == "gate":
                        shape += _rect(x-side*(width/2+w/2+margin), y, w, d)
                    if garden._contains(self.space, shape) and (shape ^ (self.keep+self.paved+self.fittings)).area() < 1e-7:
                        self.add(item, item, shape, "bin" if item == "bins" else "steel")
                        break
                else:
                    continue
                break

    def wall(self):
        margin = (self.house.offset(0.36, circular_segments=12) ^ self.space) - self.paved
        if self.edit("wall").get("delete"):
            margin = Region()
        # Support edits on the wall strip, then cut out the actual grille
        # footprint before laying the flags and scattering loose gravel.
        original = self.paved
        self.paved += margin
        x, y = self.door
        if y > 1.5 and any(math.dist(route[2][-1], self.door) < 0.05 for route in self.routes):
            self.add("ramp", "ramp", _rect(x, y - 0.88, 0.88, 1.0) ^ self.paved, "concrete")
            self.add("mat", "mat", _rect(x, y - 0.20, 0.82, 0.4) ^ self.paved, "rubber")
        # A shoe and a grille stand in the margin. Keep them out of a door
        # opening even if the walk to that opening has been deleted.
        for name, w, h, mat, offset in [
            ("downpipe", 0.16, 0.31, "steel", 0.22),
            ("cellar", 0.82, 0.31, "steel", 1.3),
        ]:
            for xx in (self.x0 + offset, self.x1 - offset):
                shape = _rect(xx, self.front - 0.18, w, h)
                if garden._contains(margin, shape) and not (self.keep ^ shape).area():
                    actual = self.add(name, name, shape, mat)
                    if actual:
                        self.keep += actual
                        if name == "cellar":
                            margin -= actual
                    break
        self.paved = original
        self.add("wall", "margin", margin, "gravel" if self.paving != "concrete" else "slabs", base=True)
        # Default northern shade. A southern site supplies shade="south".
        y = self.front - 0.16 if self.row.get("shade") == "south" else self.back + 0.16
        self.mark("shade", "moss", [(self.x0 + 0.2, y), (self.x1 - 0.2, y)], 0.14)

    def equipment(self):
        free = self.yard - self.keep
        if free.area() < 3:
            return
        lo, start, hi, end = free.bounds()

        def station(name, kind, x, y, w, d, mat, **data):
            nonlocal free
            shape = _rect(x, y, w, d)
            if not garden._contains(free, shape):
                return False
            actual = self.add(name, kind, shape, mat, **data)
            if actual:
                free -= actual
                self.keep += actual
            return True

        if self.kind == "fuel":
            for j in (-1, 1):
                station("pump" + str(j), "pump", (lo + hi) / 2 + 4 * j, (start + end) / 2, 1.3, 4, "concrete")
        if self.kind == "school":
            station("court", "court", (lo + hi) / 2, (start + end) / 2, 8, 12, "paint")
        for kind, w, d, mat in [
            ("bike", 2.9, 1.8, "steel"),
            ("bins", 1.6, 1.1, "bin"),
            ("island", 1.6, 3.4, "grass"),
        ]:
            for x in (lo + w / 2 + 0.24, hi - w / 2 - 0.24, (lo + hi) / 2 - 3, (lo + hi) / 2 + 3):
                if station(
                    kind, kind, x, end - d / 2 - 0.42, w, d, mat, style=self.local["bin"] if kind == "bins" else ""
                ):
                    break
        if self.kind in ("school", "church", "farm", "fuel"):
            return
        # Park only where wheels can enter from a clear aisle.
        for i in range(min(32, int((hi - lo) / 2.5))):
            x = lo + 1.25 + i * 2.5
            y = start + 3.0
            if y + 8 > end:
                break
            if not garden._contains(self.yard - self.fittings, _rect(x, y + 5, 2.5, 5)):
                continue
            name = f"bay/{i}"
            if (
                station(name, "bay", x, y, 2.5, 5, "paint")
                and name in self.ids
                and not self.edit(name).get("delete")
            ):
                dx, dy = self.delta(self.edit(name).get("move", (0, 0)))
                x, y = x + dx, y + dy
                self.mark(f"bay/{i}/oil", "oil", [(x - 0.13, y - 1), (x + 0.13, y - 1)], 0.32)


def _shoulder(edge, side, y, v, phase):
    count = max(3, math.ceil((v-y)/.13))
    step = (v-y)/count
    return [(edge+side*(.038+.016*math.sin(4*j*step+phase)+.009*math.sin(9*j*step+phase)), y+j*step)
            for j in range(count+1)]


class _Mesh:
    """One indexed face list per selectable item. No Blender dependencies."""

    def __init__(self, site):
        self.site = site
        self.v, self.f, self.m = [], [], []
        self.near = site.detail == "near"

    def face(self, points, material):
        self.f.append(tuple(range(len(self.v), len(self.v) + len(points))))
        self.v.extend((*self.site.world(x, y), self.site.height(y) + dz) for x, y, dz in points)
        self.m.append(material)

    def cap(self, shape, mat, top=0.0, bottom=None):
        if shape.is_empty():
            return
        x, y, u, v = shape.bounds()
        sections = [y] + [h for h in self.site.cuts if y + 1e-6 < h < v - 1e-6] + [v]
        z = top if callable(top) else lambda x, y: top
        for a, b in itertools.pairwise(sections):
            rings = (
                shape if len(sections) == 2 else shape ^ _rect((x + u) / 2, (a + b) / 2, u - x + 1, b - a)
            ).to_polygons()
            if not rings:
                continue
            offset = len(self.v)
            self.v.extend(
                (*self.site.world(i, j), self.site.height(j) + z(i, j)) for ring in rings for i, j in ring.tolist()
            )
            faces = triangulate(rings).tolist()
            self.f.extend(tuple(k + offset for k in f) for f in faces)
            self.m.extend([mat] * len(faces))
        if bottom is not None:
            for ring in _rings(shape):
                for a, b in garden._edges(ring):
                    self.face([(*a, bottom), (*b, bottom), (*b, z(*b)), (*a, z(*a))], mat)

    def tube(self, line, radius, mat):
        # Centreline in a vertical plane. Ring normals follow each bend.
        axis = 0 if line[0][0] != line[-1][0] else 1
        n = 12 if self.near else 5
        last = None
        for i, p in enumerate(line):
            a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
            t = math.atan2(b[2] - a[2], b[axis] - a[axis])
            ring = []
            for j in range(n):
                angle = math.tau * j / n
                delta = radius * math.cos(angle)
                q = list(p)
                q[axis] -= delta * math.sin(t)
                q[1 - axis] += radius * math.sin(angle)
                q[2] += delta * math.cos(t)
                ring.append(len(self.v))
                self.v.append((*self.site.world(*q[:2]), self.site.height(q[1])+q[2]))
            if last:
                for j in range(n):
                    pts = [last[j - 1], last[j], ring[j], ring[j - 1]]
                    self.f.append(tuple(pts if axis else pts[::-1]))
                    self.m.append(mat)
            last = ring

    def pave(self, shape, finish, rng):
        x, y, u, v = shape.bounds()
        if finish == "grass_stones":
            self.cap(shape, "grass_stones")
            step = .2 if self.near else .6
            if (u-x)*(v-y) <= 160 and self.site.detail != "far":
                for j in range(math.floor(y/step), math.ceil(v/step)):
                    for i in range(math.floor(x/step), math.ceil(u/step)):
                        hole = _rect((i+.5)*step, (j+.5)*step, .63*step, .71*step)
                        self.cap(hole ^ shape, "grass", .004)
            return
        if finish == "strips":
            self.cap(shape, "grass")
            for centre in ((x + u) / 2 - 0.8, (x + u) / 2 + 0.8):
                self.cap(shape ^ _rect(centre, (y + v) / 2, 0.55, v - y), "strips", 0.005, 0)
            return
        dims = {
            "clinker": (0.20, 0.10, 0.005),
            "slabs": (0.52, 0.52, 0.034),
            "printed": (0.6, 0.32, 0.009),
            "concrete": (3, 3, 0.012),
        }
        if (
            self.near
            and finish in dims
            and ((u - x) * (v - y) < 320 or finish == "concrete" and (u - x) * (v - y) < 4000)
        ):
            w, d, gap = dims[finish]
            self.cap(shape, "grass" if finish == "slabs" else "joint", -0.006)
            if finish == "clinker" and u - x > 0.6:
                # A lengthwise soldier course restrains both sides of the bond.
                for side in (x + 0.05, u - 0.05):
                    for j in range(math.floor(y / 0.2), math.ceil(v / 0.2)):
                        edge = _rect(side, (j + 0.5) * 0.2, 0.095, 0.195)
                        self.cap(edge ^ shape, rng.choice(["clinker", "burnt"]), 0.0, -0.006)
                shape ^= _rect((x + u) / 2, (y + v) / 2, u - x - 0.20, v - y)
            for j in range(math.floor(y / d), math.ceil(v / d)):
                shift = (j % 2) * 0.5 if finish in ("clinker", "printed") else 0
                for i in range(math.floor(x / w - shift), math.ceil(u / w - shift)):
                    tile = _rect((i + 0.5 + shift) * w, (j + 0.5) * d, w - gap, d - gap)
                    mat = rng.choice(["clinker"] * 4 + ["burnt", "fired"]) if finish == "clinker" else finish
                    self.cap(tile ^ shape, mat, rng.uniform(-0.001, 0.0), -0.006)
        else:
            self.cap(shape, finish if finish in FINISH else "concrete")
        if finish == "gravel" and self.site.detail != "far":
            # A broken, grass-filled shoulder, always inside the fitted drive.
            if self.near and v-y < 80:
                for side, edge in ((1, x), (-1, u)):
                    rim = _shoulder(edge, side, y, v, rng.random()*math.tau)
                    self.cap(garden._region([(edge, y), *rim, (edge, v)]) ^ shape, "grass", .002)
            if self.near:
                for _ in range(min(3800, int(shape.area() * 130))):
                    sx, sy = rng.uniform(x, u), rng.uniform(y, v)
                    size = rng.uniform(0.006, 0.019)
                    n = rng.randrange(5, 9)
                    points = []
                    for j in range(n):
                        angle = (j + rng.random() * 0.42) * math.tau / n
                        r = size * rng.uniform(0.65, 1.15)
                        points.append((sx + r * math.cos(angle), sy + 0.8 * r * math.sin(angle)))
                    if not garden._contains(shape, garden._region(points)):
                        continue
                    apex = (sx, sy, size * rng.uniform(0.18, 0.65))
                    colour = rng.choice(["joint", "concrete", "granite", "gravel"])
                    for a, b in garden._edges(points):
                        self.face([(*a, -0.001), (*b, -0.001), apex], colour)

    def draw(self, kind, shape, mat, rng, data):
        a, b, c, d = shape.bounds()
        x, y = (a + c) / 2, (b + d) / 2
        w, h = c - a, d - b

        def slab(i, j, width, depth, z, finish, base=None):
            if base is not None and kind in ("letterbox", "carport", "bike", "bins", "lamp"):
                # The fitted rectangle encloses every component. Eight shared
                # vertices also give the underside of an overhead panel.
                offset = len(self.v)
                for level in (base, z):
                    for xx, yy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        u, v = i+xx*width/2, j+yy*depth/2
                        self.v.append((*self.site.world(u, v), self.site.height(v)+level))
                for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                    self.f.append(tuple(offset+k for k in face))
                    self.m.append(finish)
                return
            self.cap(_rect(i, j, width, depth) ^ shape, finish, z, base)

        if kind in ("drain", "cellar") and not self.near:
            self.cap(shape, mat, 0.002)
            self.cap(shape.offset(-0.045), "channel", 0.003)
        elif kind in ("drain", "cellar"):
            opening = shape.offset(-0.075)
            if opening.is_empty():
                opening = shape
            self.cap(shape - opening, "concrete", 0.003, -0.06)
            self.cap(opening, "channel", -0.006)
            self.cap(opening - opening.offset(-0.022), mat, 0.009, -0.006)
            n = max(1, int((w - 0.194) / (0.043 if self.near else 0.10)))
            for i in range(n):
                slab(a + 0.097 + (i + 0.5) * (w - 0.194) / n, y, 0.019, max(0.01, h - 0.194), 0.008, mat, -0.006)
        elif kind == "downpipe" and not self.near:
            self.tube([(x, d - 0.06, 0.72), (x, d - 0.06, 0.10), (x, b + 0.015, 0.064)], 0.05, mat)
        elif kind == "downpipe":
            self.tube(
                [
                    (x, d - 0.06, 0.72),
                    (x, d - 0.06, 0.16),
                    (x, d - 0.075, 0.115),
                    (x, d - 0.12, 0.077),
                    (x, b + 0.015, 0.064),
                ],
                0.05,
                mat,
            )
            self.cap(shape ^ Region.circle(.095, 14).translate((x, b+.025)), "joint", .003)
            self.tube([(x, d - 0.06, 0.23), (x, d - 0.06, 0.265)], 0.056, "channel")
        elif kind == "carport":
            for i in (a+.105, c-.105):
                for j in (b+.36, d-.36):
                    slab(i, j, .18, .18, .1, "concrete", 0)
                    slab(i, j, .12, .12, 2.32, mat, .1)
                slab(i, y, .14, h, 2.42, "channel", 2.30)
            for k in range(7):
                slab(x, b+.1+k*(h-.2)/6, w, .074, 2.51, mat, 2.42)
            slab(x, y, w, h, 2.55, "channel", 2.51)
            for i in range(12):
                slab(a+(i+.5)*w/12, y, .026, h, 2.57, mat, 2.55)
        elif kind == "gate":
            for i in (a+.125, c-.125):
                slab(i, b+.13, .22, .22, 1.32, "granite", 0)
                slab(i, b+.13, .25, .25, 1.37, "concrete", 1.32)
                for z in (.24, 1.02):
                    slab(i, y+.18, .06, h-.36, z+.04, "channel", z)
                    slab(i, b+.256, .11, .047, z+.09, mat, z-.05)
                for j in range(15):
                    slab(i, b+.32+j*.142, .039, .035, 1.2, mat, .075)
        elif kind in ("letterbox", "lamp"):
            slab(x, y, .16, .16, .055, "concrete", 0)
            if kind == "lamp":
                self.tube([(x, y, 0), (x, y, 1.19)], .052, "channel")
                slab(x, y, .136, .136, 1.34, "paint", 1.19)
                slab(x, y, .17, .17, 1.38, mat, 1.34)
            else:
                slab(x, y, .081, .081, 1.02, mat, 0)
                slab(x, y, .39, .29, 1.27, "channel", .91)
                slab(x, y-.15, .29, .029, 1.19, mat, 1.14)
                slab(x, y, .43, .34, 1.30, mat, 1.27)
        elif kind == "garden":
            self.cap(shape, "grass", .021, 0)
            for j in range(7):
                i = a+.22+j*.37
                r = rng.uniform(.14, .21)
                cy = y+rng.uniform(-.22, .22)
                height = rng.uniform(.19, .42)
                # Low rosettes with arched blades and light between their tips.
                n = 21 if self.near else 5
                for k in range(n):
                    angle = k * 2.4
                    u, v = r * math.cos(angle), r * math.sin(angle)
                    z = height * rng.uniform(.48, 1.)
                    self.face([(i, cy, .015), (i+.48*u+.25*v, cy+.48*v-.25*u, z*.8),
                               (i+u, cy+v, z), (i+.48*u-.25*v, cy+.48*v+.25*u, z*.8)], "leaf")
        elif kind == "bike":
            for xx in (x - 0.94, x, x + 0.94):
                pts = [(xx, y - 0.39, 0)]
                for j in range(0, 7, 1 if self.near else 3):
                    t = math.pi * j / 12
                    pts.append((xx, y - 0.27 - 0.12 * math.cos(t), 0.67 + 0.12 * math.sin(t)))
                self.tube(pts + [(xx, 2 * y - yy, z) for _, yy, z in pts[::-1]], 0.025, mat)
                for yy in ((y - 0.39, y + 0.39) if self.near else ()):
                    slab(xx, yy, 0.13, 0.13, 0.024, mat, 0)
        elif kind == "bins":
            self.cap(shape, "concrete", 0.03, 0)
            for xx in [x - 0.35, x + 0.35]:
                slab(xx, y, 0.57, 0.72, 0.90, mat, 0.03)
                slab(xx, y, 0.61, 0.76, 0.98, "channel", 0.90)
                slab(xx, y - 0.38, 0.35, 0.045, 0.95, "steel", 0.92)
        elif kind in ("island", "pump"):
            self.cap(shape, "concrete", 0.14, 0)
            if kind == "pump":
                slab(x, y, 0.72, 1.2, 1.7, "steel", 0.14)
                slab(x, y, 0.76, 1.1, 1.52, "channel", 1.16)
                slab(x, y, 0.8, 1.26, 1.81, "yellow", 1.70)
            else:
                self.cap(shape.offset(-0.13), mat, 0.15)
                for _ in range(26):
                    xx, yy = rng.uniform(a + 0.42, c - 0.42), rng.uniform(b + 0.44, d - 0.44)
                    z = rng.uniform(0.3, 0.74)
                    for i in range(7):
                        p, q = math.tau * i / 7, math.tau * (i + 1) / 7
                        self.face(
                            [
                                (xx + 0.31 * math.cos(p), yy + 0.31 * math.sin(p), 0.15),
                                (xx + 0.31 * math.cos(q), yy + 0.31 * math.sin(q), 0.15),
                                (xx, yy, z),
                            ],
                            "leaf",
                        )
        elif kind in ("bay", "court"):
            self.cap(shape - shape.offset(-0.08), mat, 0.005)
            if kind == "bay":
                for i in (x-.72, x+.72):
                    slab(i, b+.68, .51, .15, .095, "concrete", .005)
            if kind == "court":
                slab(x, y, w - 0.16, 0.08, 0.005, mat)
                ring = Region.circle(1.45, 48) - Region.circle(1.37, 48)
                self.cap(ring.translate((x, y)), mat, 0.006)
        elif kind == "margin" and not self.near:
            self.cap(shape, mat)
        elif kind == "mat":
            self.cap(shape, mat, 0.023, 0)
            if self.near:
                for i in range(12):
                    slab(x, b + 0.02 + i * 0.03, w - 0.05, 0.013, 0.026, "channel", 0.023)
        elif kind == "ramp":
            self.cap(shape, mat, lambda i, j: 0.002 + 0.017 * (j - b) / h, 0)
        elif kind == "wing":
            self.cap(shape, mat, lambda i, j: 0.009 + 0.105 * (0.5 + data["side"] * (i - x) / w), 0)
        elif kind == "kerb":
            style = data["style"]
            if style == "granite" and mat == "concrete":
                mat = "granite"
            n = max(1, round(w / 0.9))
            for i in range(n):
                block = _rect(a + (i + 0.5) * w / n, y, w / n - 0.005, h) ^ shape
                self.cap(block, mat, lambda i, j: 0.002 + (0.009 if style == "rolled" else 0.005) * (j - b) / h, 0)
        elif kind == "gutter":
            self.cap(shape, mat, 0.002)
            if self.near:
                for k in range(1, math.ceil(w/.6)):
                    slab(a+.6*k, y, .006, h, .003, "joint")
            slab(x, y, w, 0.028, 0.003, "channel")
        elif kind == "stripe":
            self.cap(shape, mat, 0.004)
        else:
            self.pave(shape, mat, rng)


def build(lot, *, country="", seed=0, detail="normal", edits=None):
    """Make one parcel. Keep the edits outside this call for the next remake."""
    if detail not in ("near", "normal", "far"):
        raise ValueError("Unknown detail")
    out = {"pieces": [], "ends": [], "turns": [], "marks": [], "left_out": []}
    try:
        site = _Site(lot, country, seed, detail, edits or {}, out)
        site.access()
        site.commercial()
        site.ground()
    except (ValueError, TypeError, KeyError, OverflowError) as err:
        return {
            "pieces": [],
            "ends": [],
            "turns": [],
            "marks": [],
            "left_out": [{"id": str(lot.get("id", "?")), "why": str(err)}],
        }
    return out
