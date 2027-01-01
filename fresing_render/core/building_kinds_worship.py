"""1035l. Places of worship, with 1018c face tags. For the map handoff see tasks/1035/l-API.md."""

import itertools
import math
import random

from . import building as B
from . import building_shape as S
from .building_pieces import STEP, WHAT, Mesh, buttress, domes, mapped_details, tower_tops
from .building_pieces import outline as arch
from .building_pieces.church_windows import GOLD, STONE, WOOD, bay, glaze, rose
from .building_pieces.looks import choice
from .building_styles.worship import REGIONAL, TYPES, choose

MOSQUES = {"mosque", "cascade", "egypt", "maghreb"}
EAST = {"hall", "pagoda", "hindu"}
WHITE = choice("beam", "timber white")
RED = choice("beam", "timber red")


def _gable(m, w, d, z, rise, wall, roof, over=0.18):
    a = w / 2
    for y, dx in ((0, 1), (d, -1)):
        m.face([(-a * dx, y, z), (a * dx, y, z), (0, y, z + rise)], wall)
    for s in (-1, 1):
        m.slab(
            [
                (0, z + rise),
                (s * (a + over), z - over * rise / a),
                (s * (a + over), z - over * rise / a + 0.16),
                (0, z + rise + 0.16),
            ][::s],
            -over,
            d + over,
            roof,
            back=True,
        )
    m.tube([(0, -over, z + rise + 0.16), (0, d + over, z + rise + 0.16)], 0.105, roof, 8, caps=(True, True))


def _front(m, kind, w, z, wall, roof, level):
    a = w * 0.5
    if kind == "baroque":
        for i in (-1, 1):
            for f in (0.38, 0.52, 0.86):
                x = i * a * f
                h = z * (0.96 if f < 0.8 else 0.59)
                m.box(x - 0.36, x + 0.36, -0.45, 0, 0, h, STONE)
                for t in (0, h - 0.36):
                    m.box(x - 0.49, x + 0.49, -0.53, 0, t, t + 0.36, STONE)
            points = [(a * 0.51 * i, -0.42, z * 0.92), (a * 0.66 * i, -0.42, z * 0.69), (a * 0.87 * i, -0.42, z * 0.62)]
            m.tube(points, 0.17, STONE, 8)
        m.box(-a, a, -0.57, 0, z * 0.57, z * 0.61, STONE)
        m.box(-a * 0.64, a * 0.64, -0.58, 0, z * 0.95, z, STONE)
        m.slab([(-0.64 * a, z), (0.64 * a, z), (0, z * 1.17)], -0.48, 0, STONE, back=True)
        for i in (-1, 1):
            m.tube([(i * a * 0.66, -0.52, z), (0, -0.52, z * 1.18)], 0.19, STONE, 6)
    if kind == "steeple":
        for f in (-0.79, -0.32, 0.32, 0.79):
            x = f * a
            m.lathe([(0.42, 0), (0.42, 0.35), (0.31, 0.42), (0.25, z * 0.78), (0.48, z * 0.82)], WHITE, (x, -1.7), 12)
        m.box(-a, a, -2.36, 0, z * 0.82, z * 0.89, WHITE)
        q = Mesh(m.tag)
        _gable(q, w, 2.38, z * 0.89, w * 0.17, wall, roof)
        m.add(q, (0, -2.38, 0))
    if kind == "synagogue":
        for j in range(1, 10):
            t = z * j / 10
            if t < 4 or t > z * 0.5:
                for s in (-1, 1):
                    m.box(
                        min(s * a, s * 0.31 * a),
                        max(s * a, s * 0.31 * a),
                        -0.06,
                        0,
                        t,
                        t + 0.17,
                        choice("wall", "brick brown"),
                    )
    if kind in ("baroque", "cathedral", "synagogue") and level:
        rose(m, 0, z * (0.78 if kind == "baroque" else 0.62), min(z * 0.145, w * 0.175), level == 2)
    if kind == "concrete":
        for i in (-1, 1):
            m.box(a * i - 0.23, a * i + 0.23, -1.32, 0, 0, z * 1.17, wall)
        m.box(-a, a, -1.32, 0, z * 1.1, z * 1.17, wall)
        domes.sign(m, -0.55 * a, -0.14, z * 0.41, z * 0.39, "cross")


def _posts(m, w, d, z, wall, level):
    for i in range(-2, 3):
        for j in (-1, 1):
            x, y = i * w * 0.225, d * (0.5 + j * 0.46)
            m.lathe([(0.37, 0), (0.37, 0.33), (0.26, 0.39)], STONE, (x, y), 8)
            m.lathe([(0.235, 0.39), (0.21, z)], RED, (x, y), 12 if level else 6)
    m.box(-w * 0.5, w * 0.5, 0, d, z - 0.64, z - 0.28, RED)


def _temple(m, kind, w, d, z, wall, roof, level):
    if kind == "hindu":
        y = d * 0.66
        for i in range(8):
            a = w * (0.45 - 0.044 * i)
            t = z + i * 2.35
            m.box(-a, a, y - a, y + a, t, t + 2.35, wall)
            m.box(-a - 0.27, a + 0.27, y - a - 0.27, y + a + 0.27, t + 1.93, t + 2.35, STONE)
            if level:
                n = max(3, round(a * 1.6)) if level == 2 else 3
                for u, v in tower_tops.SIDES:
                    q = Mesh(m.tag)
                    for j in range(n):
                        x = a * ((2 * j + 1) / n - 1)
                        q.box(x - 0.31, x + 0.31, -0.27, 0, t, t + 1.24, wall)
                        q.slab([(x - 0.44, t + 1.22), (x + 0.44, t + 1.22), (x, t + 1.84)], -0.34, 0, STONE, back=True)
                        if level == 2:
                            q.box(x - 0.18, x + 0.18, -0.34, -0.27, t + 0.18, t + 1.02, WOOD)
                    m.add(q, (v * a, y - u * a, 0), (u, v))
        domes.bulb(m, (0, y), z + 18.8, w * 0.147, 2, wall, level)
        domes.sign(m, 0, y, z + 20.8, 1.3, "pin")
        return
    n = 5 if kind == "pagoda" else 1
    for j in range(n):
        k = 1 - 0.105 * j
        t = z + j * 4.4
        if j:
            a = w * k * 0.38
            m.box(-a, a, d * 0.5 - a, d * 0.5 + a, t - 3.85, t, wall)
            if level == 2:
                for u, v in tower_tops.SIDES:
                    q = Mesh(m.tag)
                    q.box(-a, a, -0.08, 0, t - 2.67, t - 0.77, choice("dark", "black"))
                    for i in range(-2, 3):
                        x = a * 0.46 * i
                        q.box(x - 0.115, x + 0.115, -0.24, 0, t - 3.28, t, RED)
                        q.box(x - 0.24, x + 0.24, -0.43, 0, t - 0.65, t - 0.35, WOOD)
                    for zz in (t - 2.85, t - 2.24, t - 0.74):
                        q.box(-a - 0.16, a + 0.16, -0.31, 0, zz, zz + 0.14, RED)
                    m.add(q, (v * a, d * 0.5 - u * a, 0), (u, v))
        if not j:
            _posts(m, w * k, d * k, t, wall, level)
        domes.swept(m, 0, d / 2, t, w * 1.32 * k, d * 1.32 * k, 2.7 if n == 5 else 6.1, roof, level)
    if kind == "pagoda":
        t += 2.7
        m.lathe([(0.22, t), (0.065, t + 5.25)], GOLD, (0, d / 2), 8)
        for i in range(9):
            r = 0.55 - i * 0.045
            m.lathe([(r, t + 0.43 * i + 0.6), (r * 0.72, t + 0.43 * i + 0.73)], GOLD, (0, d / 2), 12)


class _Site(mapped_details.DetailMesh):
    """A slot survives changes of detail. Edits are applied after placement, in world metres."""

    def __init__(self, kind, level, seed):
        self.kind, self.s = REGIONAL.get(kind, (kind, TYPES[kind]))
        super().__init__(level)
        self.rng = random.Random(seed)
        self.wall, self.roof = choice("wall", self.s.wall), choice("roof", self.s.roof)

    def facade(self, name, e, low, top, mode="windows", wall=None, overlay=False, head=None):
        wall = wall or self.wall
        head = head or self.s.head
        length, h = S.length(e), top - low
        if h <= 0 or length < 0.001:
            return
        door = mode in ("door", "grille")
        n = 1 if door else max(1, min(30, round(length / (3.9 if h < 11 else 5.1))))
        span = length / n
        dx, dy = S.direction(e)
        for j in range(n):
            pos = (e[0][0] + j * span * dx, e[0][1] + j * span * dy, 0)
            q = self.piece(f"{name}/{j}", "door" if door else "wall")
            if not self.level or mode == "blank" or span < 1.3 or h < 1.45:
                if not overlay:
                    q.face([(0, 0, low), (span, 0, low), (span, 0, top), (0, 0, top)], wall, top=top)
            else:
                tall = head == "pointed"
                w = min(span * 0.51, h * 0.38, 2.9 if tall else 1.68)
                sill = low + h * 0.23
                win = h * 0.62
                if door:
                    w = min(span * 0.48, 3.8, h * 0.47)
                    sill, win = low, min(h * 0.81, max(2.42, w * 1.68))
                if self.kind == "concrete" and not door:
                    w = 0.59
                bay(q, span, low, top, w, sill, win, head, wall, self.level, mode, overlay)
            self.mesh.add(q, pos, (dx, dy))

    def hall(self, name, w, d, z, x=0, y=0, door=True, pitch=None, low=0, side="windows"):
        a = w / 2
        pitch = self.s.pitch if pitch is None else pitch
        ring = S.rect(x - a, y, x + a, y + d)
        for i, e in enumerate(S.edges(ring)):
            mode = "blank" if i % 2 == 0 else side
            if not i and door:
                mode = "grille" if self.kind == "chapel" else "door"
            if mode == "door" and w > 8 and self.kind not in ("stave", "steeple", "concrete", "baroque", "cathedral"):
                # The door does not consume an entire twenty metre frontage.
                mid = min(w * 0.47, 5.9)
                self.facade(f"{name}/entry", [(x - mid / 2, y), (x + mid / 2, y)], low, z, mode)
                for sign in (-1, 1):
                    end = [(x + sign * mid / 2, y), (x + sign * a, y)][::sign]
                    self.facade(f"{name}/front/{sign}", end, low, z)
            else:
                self.facade(f"{name}/face/{i}", e, low, z, mode)
        m = self.piece(name + "/roof", "roof")
        if pitch:
            _gable(m, w, d, z, a * math.tan(math.radians(pitch)), self.wall, self.roof)
        else:
            m.box(-a - 0.1, a + 0.1, -0.1, d + 0.1, z - 0.14, z, self.roof)
        if self.level:
            m.box(-a - 0.11, a + 0.11, -0.11, d + 0.11, z - 0.25, z - 0.14, WOOD if self.kind == "stave" else STONE)
            if low == 0:
                for s in (-1, 1):
                    m.box(a * s - 0.09, a * s + 0.09, 0, d, 0, 0.4, STONE)
        self.mesh.add(m, (x, y, 0))

    def skyline(self):
        """Keep the big breaks in the skyline at block distance, without any openings."""
        s, k = self.s, self.kind
        a, d, z = s.width / 2, s.depth, s.eaves
        b = a * 0.55 if s.aisles else a
        if k in ("pagoda", "stave", "hall", "hindu"):
            tiers = {"pagoda": 5, "stave": 3, "hall": 1, "hindu": 6}[k]
            height = {"pagoda": 4.4, "stave": 4.3, "hall": 9, "hindu": 4}[k]
            for i in range(tiers):
                scale = 1 - i * 0.64 / tiers
                t = height * i
                m = self.piece(f"stage/{i}" if k == "stave" else "temple", "roof")
                m.box(
                    -a * scale, a * scale, -0.5 * d * scale, 0.5 * d * scale, t, t + height * 0.71, self.wall, skip="du"
                )
                m.lathe(
                    [(a * scale * 1.72, t + 0.64 * height), (a * scale * 0.72, t + height)],
                    self.roof,
                    n=4,
                    smooth=False,
                )
                self.mesh.add(m, (0, d * 0.5, 0))
            if k in ("pagoda", "stave"):
                m = self.piece("temple" if k == "pagoda" else "spire", "roof")
                m.lathe([(1.1, tiers * height), (0, tiers * height + 6)], self.roof, (0, d * 0.5), 4, False)
                self.mesh.add(m)
            return
        m = self.piece("hall" if k in MOSQUES or k == "russian" else "nave")
        m.box(-b, b, 0, d, 0, z, self.wall, skip="u")
        if s.aisles:
            m.box(-a, a, 0, d, 0, z * 0.54, self.wall, skip="du")
            m.box(-a, a, 0, d, z * 0.54, z * 0.56, self.roof, skip="d")
        self.mesh.add(m)
        m = self.piece(("hall" if k in MOSQUES or k == "russian" else "nave") + "/roof", "roof")
        if s.pitch:
            t = z + b * math.tan(math.radians(s.pitch))
            m.slab([(-b, z), (b, z), (0, t)], 0, d, self.roof, back=True)
        else:
            m.face([(-a, 0, z), (a, 0, z), (a, d, z), (-a, d, z)], self.roof)
        self.mesh.add(m)
        if k in MOSQUES or k in ("greek", "russian"):
            r = a * {"russian": 0.36, "greek": 0.42, "cascade": 0.56, "mosque": 0.9, "maghreb": 0.23, "egypt": 0.66}[k]
            group = [(0, d * 0.5, r)]
            if k in ("russian", "cascade"):
                group.extend((i * a * 0.62, d * (0.5 + j * 0.28), a * 0.25) for i in (-1, 1) for j in (-1, 1))
            for j, (x, y, r) in enumerate(group):
                m = self.piece(f"dome/{j}", "roof")
                h = r * (4 if k == "russian" else 1.4)
                m.lathe(
                    [(0.76 * r, z), (r, z + h * 0.47), (0, z + h)],
                    GOLD if k == "russian" else self.roof,
                    (x, y),
                    6,
                    False,
                )
                self.mesh.add(m)
        if s.crown:
            twin = k in ("romanesque", "cathedral", "synagogue", "cascade")
            r = min(a * (0.29 if twin else 0.48), s.height * 0.11)
            x = r - a if twin else 0  # Tower 0 remains on the left at every distance.
            if k in MOSQUES:
                r = a * (0.21 if k == "maghreb" else 0.11)
                x = a + r
            for j in range(2 if twin else 1):
                m = self.piece(("minaret/" if k in MOSQUES else "tower/") + str(j))
                t = s.height * (0.94 if k == "parish" else 0.77 if k in MOSQUES or k == "brick" else 0.66)
                m.box(-r, r, -r, r, 0, t, self.wall, skip="d")
                if s.crown == "battlement":
                    m.box(-r, r, -r, r, t, s.height, self.wall, skip="d")
                elif s.crown == "saddle":
                    m.slab([(-r, t), (r, t), (0, s.height)], -r, r, self.roof, back=True)
                else:
                    m.lathe(
                        [
                            (r, t),
                            (r * 1.13 if s.crown == "onion" else r * 0.67, t + 0.31 * (s.height - t)),
                            (0, s.height),
                        ],
                        self.roof,
                        n=6,
                        smooth=False,
                    )
                self.mesh.add(m, ((-1) ** j * x, r, 0))
        if k == "bell_wall":
            m = self.piece("front", "gable")
            m.box(-1.5, 1.5, -0.2, 0.2, z, z + 2.4, self.wall)
            m.box(-0.65, 0.65, -0.2, 0.2, z + 2.4, z + 3.8, self.wall)
            self.mesh.add(m)

    def default(self):
        k, s, l = self.kind, self.s, self.level
        w, d, z = s.width, s.depth, s.eaves
        if not l:
            self.skyline()
            return
        if k in EAST:
            self.hall(
                "hall",
                w * (0.72 if k != "hindu" else 1),
                d * (0.7 if k != "hindu" else 1),
                z,
                y=d * (0.15 if k != "hindu" else 0),
            )
            m = self.piece("temple", "roof")
            _temple(m, k, w, d, z, self.wall, self.roof, l)
            self.mesh.add(m)
            return
        if k in MOSQUES or k in ("russian", "greek"):
            self.cross_or_dome()
            return
        twin = k in ("romanesque", "cathedral", "synagogue")
        tower = min(w * 0.29 if twin else w * 0.48, s.height * 0.22)
        front = tower if s.crown and not twin and k not in ("steeple", "stave") else 0
        back = d - w * 0.21 if s.apse else d
        nave = w * 0.55 if s.aisles else w
        if k == "stave":
            for j, (scale, low, top) in enumerate(((1, 0, 2.5), (0.74, 2.5, 6.4), (0.45, 6.4, 10.6))):
                self.hall(
                    f"stage/{j}",
                    w * scale,
                    d * scale,
                    top,
                    y=d * (1 - scale) / 2,
                    door=j == 0,
                    pitch=54,
                    low=low,
                    side="blank",
                )
            m = self.piece("spire", "roof")
            m.box(-0.86, 0.86, -0.96, 0.96, 0, 3.8, self.wall)
            m.lathe([(1.73, 3.8), (0, 7.8)], self.roof, n=4, smooth=False)
            for y in (-1, 1):
                m.tube([(0, y * 3.1, 2.56), (0, y * 3.82, 2.71), (0, y * 4.06, 3.12)], 0.115, WOOD, 5)
            if l:
                q = self.piece("porch", "porch")
                for i in (-1, 1):
                    q.box(i * 1.42 - 0.13, i * 1.42 + 0.13, 0, 0.26, 0, 2.4, WOOD)
                _gable(q, 3.5, 1.35, 2.38, 1.38, self.wall, self.roof)
                self.mesh.add(q, (0, -1.34, 0))
            self.mesh.add(m, (0, d / 2, 11.2))
            return
        if k == "synagogue":
            nave = w - 2 * tower + 0.05
            for i in (-1, 1):
                self.hall(
                    f"wing/{i}",
                    tower - 0.04,
                    back - tower,
                    tower * 1.72,
                    x=(w - tower) * i / 2,
                    y=tower * 0.95,
                    door=False,
                    pitch=18,
                )
        self.hall(
            "nave",
            nave,
            back - front,
            z,
            y=front,
            door=not front,
            side="blank" if s.aisles or k == "chapel" else "windows",
        )
        if s.aisles:
            self.aisles(nave, front, back)
        if k == "brick" and l:
            count = round((back - front) / 3.9)
            for i in range(count + 1):
                for sign in (-1, 1):
                    m = self.piece(f"pier/{sign}/{i}")
                    buttress.pier(m, z * 0.81, self.wall, l)
                    self.mesh.add(m, (sign * w / 2, front + (back - front) * i / count, 0), (-sign, 0))
        if s.apse:
            self.apse(nave, back, d)
        if s.crown:
            for j, x in enumerate((-(w - tower) * 0.5, (w - tower) * 0.5) if twin else (0,)):
                m = self.piece(f"tower/{j}")
                roof = choice("roof", "sheet green") if k == "alpine" else self.roof
                symbol = "" if k == "synagogue" else "vane" if k == "brick" else "cross"
                tower_tops.tower(m, tower, s.height, s.crown, self.wall, roof, l, bool(front), s.head, symbol)
                self.mesh.add(m, (x, tower * 0.65 if k == "steeple" else tower * 0.5 if front else tower * 0.46, 0))
        if k in ("cathedral", "romanesque", "gothic", "parish") and l:
            for j, x in enumerate((-(w - tower) * 0.5, (w - tower) * 0.5) if twin else (0,)):
                if twin:
                    for side in (-1, 1):
                        m = self.piece(f"tower/{j}/pier/{side}")
                        buttress.pier(m, s.height * 0.48, self.wall, l)
                        self.mesh.add(m, (x + side * tower * 0.405, -tower * 0.04, 0), (0, -1))
                    e = [(x - tower * 0.32, -tower * 0.04), (x + tower * 0.32, -tower * 0.04)]
                    self.facade(f"tower/{j}/lights", e, 0, z * 0.67, overlay=True)
                if k == "cathedral" and s.crown != "battlement":
                    for i in range(4):
                        m = self.piece(f"tower/{j}/pinnacle/{i}")
                        m.lathe([(tower * .10, s.height * .58), (tower * .068, s.height * .63),
                                 (0, s.height * .72)], STONE, (0, 0), 4, False)
                        self.mesh.add(m, (x + (-1) ** i * tower * 0.40, tower * (0.46 + (-1) ** (i // 2) * 0.40), 0))
            if k == "cathedral":
                for i in (-1, 1):
                    x = i * nave * 0.288
                    self.facade(f"portal/{i}", [(x - 2.1, 0), (x + 2.1, 0)], 0, 11, overlay=True)
                self.facade("gallery", [(-nave * 0.37, 0), (nave * 0.37, 0)], z * 0.8, z, overlay=True)
                for t in (z * 0.36, z * 0.79):
                    m = self.piece(f"string/{t}", "band")
                    m.box(-nave * 0.39, nave * 0.39, -0.42, 0, t, t + 0.46, STONE, skip="b")
                    self.mesh.add(m)
        m = self.piece("front", "gable")
        _front(m, k, nave, z, self.wall, self.roof, l)
        if k == "bell_wall":
            tower_tops.bell_wall(m, 3.2, self.wall, l)
            self.mesh.add(m, (0, 0, z + w * 0.5 * math.tan(math.radians(s.pitch))))
        else:
            if k in ("chapel", "baroque"):
                domes.sign(m, 0, 0, z + nave * 0.5 * math.tan(math.radians(s.pitch)), min(2, w * 0.25), "cross")
            self.mesh.add(m)

    def aisles(self, nave, front, back):
        z, w = self.s.eaves, self.s.width
        a, b = nave / 2, w / 2
        outer = z * 0.49
        flying = self.kind in ("cathedral", "gothic")
        start = max(front, w * 0.29 if self.kind in ("cathedral", "romanesque") else 0)
        transept = (0.62 * back, 0.62 * back + 0.62 * nave) if flying else (back, back)
        for s in (-1, 1):
            for j, (y, end) in enumerate(((start, transept[0]), (transept[1], back))):
                length = end - y
                if length < 1:
                    continue
                name = f"aisle/{s}/{j}"

                def line(x, s=s, y=y, end=end):
                    return [(s * x, y), (s * x, end)][::s]

                self.facade(name, line(b), 0, outer)
                self.facade(name + "/high", line(a), z * 0.7, z, overlay=True)
                m = self.piece(name + "/roof", "roof")
                m.slab(
                    [(a * s, outer), (b * s, outer), (a * s, z * 0.69)][::s], y, end, self.wall, back=True, sides=False
                )
                m.slab(
                    [(a * s, z * 0.69), (b * s, outer), (b * s, outer + 0.19), (a * s, z * 0.69 + 0.19)][::s],
                    y,
                    end,
                    self.roof,
                    back=True,
                )
                m.box(min(a * s, b * s), max(a * s, b * s), y, end, 0, outer, self.wall, skip="lr")
                self.mesh.add(m)
                if self.level:
                    n = max(1, round(length / (3.9 if outer < 11 else 5.1)))
                    for i in range(n + 1):
                        m = self.piece(f"{name}/pier/{i}")
                        buttress.pier(m, z * (0.65 if flying else 0.48), self.wall, self.level, b - a if flying else 0)
                        self.mesh.add(m, (s * b, y + i * length / n, 0), (-s, 0))
            if flying:
                y, end = transept
                x1, x2 = sorted((s * a, s * (b + 2)))
                m = self.piece(f"transept/{s}")
                m.box(x1, x2, y, end, 0, z * 0.9, self.wall)
                self.mesh.add(m)
                q = self.piece(f"transept/{s}/roof", "roof")
                _gable(q, end - y, x2 - x1, 0.9 * z, 0.28 * nave, self.wall, self.roof)
                if self.level:
                    rose(q, 0, z * 0.57, nave * 0.21, self.level == 2)
                self.mesh.add(q, (s * (b + 2), (y + end) / 2, 0), (0, s))

    def apse(self, w, back, d):
        z = self.s.eaves * 0.83
        arc = [(w * 0.43 * math.cos(i * math.pi / 6), back + (d - back) * math.sin(i * math.pi / 6)) for i in range(7)]
        m = self.piece("apse/roof", "roof")
        for i, e in enumerate(itertools.pairwise(arc)):
            self.facade(f"apse/{i}", e, 0, z)
            m.face([(*e[0], z), (*e[1], z), (0, back, z + w * 0.25)], self.roof)
        self.mesh.add(m)

    def cross_or_dome(self):
        k, s = self.kind, self.s
        w, d, z = s.width, s.depth, s.eaves
        if k == "greek":
            self.hall("nave", w * 0.46, d, z)
            for i in (-1, 1):
                m = self.piece(f"arm/{i}")
                m.box(-d * 0.22, d * 0.22, 0, w * 0.28, 0, z, self.wall, skip="f")
                _gable(m, d * 0.44, w * 0.28, z, d * 0.1, self.wall, self.roof)
                self.mesh.add(m, (i * w / 2, d * 0.5, 0), (0, i))
                self.facade(f"arm/{i}/end", [(i * w / 2, d * 0.28), (i * w / 2, d * 0.72)][::i], 0, z)
        else:
            self.hall("hall", w, d if not s.apse else d * 0.85, z)
            if self.level:
                q = self.piece("entry-canopy", "porch")
                if k in MOSQUES:
                    for i in (-1, 1):
                        x = 2.45 * i
                        q.lathe(
                            [(0.36, 0), (0.36, 0.4), (0.24, 0.56), (0.23, 4.52), (0.4, 4.79)], STONE, (x, -1.23), 10
                        )
                    q.box(-3.16, 3.16, -1.76, 0, 4.76, 5.08, STONE)
                    domes.bulb(q, (0, -0.8), 5.08, 0.94, 0.68, self.roof, self.level)
                elif k == "russian":
                    for i in range(-1, 2):
                        outer = arch(w / 3, z * 0.35, "round")
                        q.slab(
                            [(u + w * (i - 0.5) / 3, v + z * 0.75) for u, v in outer], -0.18, 0.13, self.wall, back=True
                        )
                        q.tube([(u + w * (i - 0.5) / 3, -0.24, v + z * 0.75) for u, v in outer[2:]], 0.14, STONE, 6)
                self.mesh.add(q)
        if s.apse:
            self.apse(w, 0.85 * d, d)
        r, h = {
            "mosque": (0.45, 0.57),
            "cascade": (0.28, 0.44),
            "russian": (0.184, 0.78),
            "greek": (0.212, 0.52),
            "maghreb": (0.115, 0.17),
            "egypt": (0.33, 0.56),
        }[k]
        group = [(0, d * 0.5, r * w, h * w)]
        if k in ("cascade", "russian"):
            for i in (-1, 1):
                for j in (-1, 1):
                    group.append(
                        (
                            i * w * 0.31,
                            d * (0.5 + j * 0.28),
                            w * (0.145 if k == "cascade" else 0.122),
                            w * (0.186 if k == "cascade" else 0.54),
                        )
                    )
        if k == "cascade":
            for dx, dy in tower_tops.SIDES:
                group.append((dx * w * 0.375, d * (0.5 + dy * 0.375), w * 0.122, w * 0.125))
        for j, (x, y, radius, high) in enumerate(group):
            m = self.piece(f"dome/{j}", "roof")
            domes.dome(m, (x, y), z, radius, high, self.wall, self.roof, self.level, k)
            self.mesh.add(m)
        if k in MOSQUES:
            r = w * {"maghreb": 0.112, "egypt": 0.079, "mosque": 0.066, "cascade": 0.035}[k]
            for j, x in enumerate((w / 2 + r, -w / 2 - r) if k == "cascade" else (w / 2 + r,)):
                m = self.piece(f"minaret/{j}")
                tower_tops.minaret(m, r, s.height, s.crown, self.wall, self.roof, self.level)
                self.mesh.add(m, (x, r, 0))

    def yard(self, ring, blocked, forecourt, x):
        x0, y0, x1, y1 = S.bbox(ring)
        left, right, front, back = x0 - 10, x1 + 10, y0 - 12, y1 + 5
        lot = S.rect(left, front, right, back)
        # Include the projecting gate roof, coping and spreading lime crowns.
        # Test edge crossings directly, since narrow ditches can lie between samples.
        clear = S.rect(left - 1, front - 0.3, right + 1, back + 0.1)
        if any(
            any(S.inside(p, clear) for p in q)
            or any(S.inside(p, q) for p in clear)
            or any(S.cross(a, b, c, d) for a, b in S.edges(clear) for c, d in S.edges(q))
            for q in blocked
        ):
            self.said.add("Left out the yard because its site is occupied.")
            return
        edges = [((left, front), (x - 1.6, front)), ((x + 1.6, front), (right, front)), *S.edges(lot)[1:]]
        for j, (a, b) in enumerate(edges):
            m = self.piece(f"yard/wall/{j}", "fence")
            m.plank(a, b, 0, 0.35, 0, 1.04, self.wall)
            m.plank(a, b, -0.05, 0.4, 1.04, 1.13, STONE)
            self.mesh.add(m)
        m = self.piece("yard/path", "path")
        m.box(x - 1.22, x + 1.22, front, y0, 0, 0.035, choice("roof", "gravel grey"))
        self.mesh.add(m)
        if forecourt:
            m = self.piece("yard/fountain")
            m.box(-3.5, 3.5, -4, 4, 0, 0.045, STONE)
            m.lathe([(2, 0), (2, 0.48), (1.77, 0.5), (1.76, 0.31)], STONE, n=24, caps=(False, False))
            m.lathe([(1.76, 0.30), (1.76, 0.32)], choice("frame", "steel #4b9398"), n=24)
            m.lathe(
                [(0.52, 0.3), (0.22, 0.94), (0.88, 1.24), (0.89, 1.37), (0.19, 1.36), (0.11, 1.85), (0, 1.98)],
                STONE,
                n=24,
            )
            self.mesh.add(m, (x + 5, y0 - 6, 0))
        else:
            m = self.piece("yard/gate", "gate")
            for s in (-1, 1):
                for t in (0, 1):
                    m.box(1.48 * s - 0.12, 1.48 * s + 0.12, t - 0.1, t + 0.1, 0, 2.4, WOOD)
                m.box(1.48 * s - 0.14, 1.48 * s + 0.14, -0.27, 1.27, 2.22, 2.45, WOOD)
            _gable(m, 3.55, 1.36, 2.45, 1.12, WOOD, self.roof)
            self.mesh.add(m, (x, front, 0))
            for s in (-1, 1):
                for i in range(min(7, int((y1 - y0) / 2.8))):
                    m = self.piece(f"yard/stone/{s}/{i}")
                    w = self.rng.uniform(0.25, 0.39)
                    m.box(-w, w, -0.77, 0.84, 0, 0.12, STONE)
                    m.box(-w, w, 0.65, 0.82, 0.12, 0.87, STONE)
                    m.slab([(a - w, b + 0.78) for a, b in arch(2 * w, 0.39, "round")], 0.65, 0.82, STONE, back=True)
                    self.mesh.add(m, ((x0 - 3 if s < 0 else x1 + 3), y0 + 1.5 + 2.8 * i, 0))
        for i in (-1, 1):
            for j in range(3):
                m = self.piece(f"yard/tree/{i}/{j}", "plants")
                h = self.rng.uniform(5, 7) if j else 9
                m.lathe([(0.25, 0), (0.14, h * 0.67)], WOOD, n=8)
                # Lime by the entrance, narrow yews beside the graves. Keep
                # planting positions and heights independent of leaf detail.
                _tree(m, h, self.rng.randrange(1 << 24), j == 0, self.level)
                self.mesh.add(m, ((left + 3 if i < 0 else right - 3), y0 - 5 + j * (y1 - y0 + 4) / 3, 0))


def _tree(m, h, seed, lime, level):
    from .plant_shapes import icosphere

    rng = random.Random(seed)
    palette = ("#577032", "#657c35", "#48662e") if lime else ("#253e26", "#304527", "#3b502e")
    count = (18 if lime else 10) if level == 2 else 1
    verts, faces = icosphere(1 if level == 2 else 0)
    for k in range(count):
        theta = k * 2.4
        t = k / count
        r = (2.38 if lime else 0.97) * (1 - 0.48 * t)
        if count == 1:
            cx, cy, cz, rx, rz = 0, 0, 0.65 * h, r, 0.38 * h
        else:
            width = r * (math.sin(math.pi * t) ** 0.65 if lime else (0.93 - 0.5 * t))
            cx, cy = width * math.cos(theta), width * math.sin(theta)
            cz = h * (0.47 + 0.44 * t)
            rx = r * rng.uniform(0.49, 0.78)
            rz = rx * 1.14 if lime else 1.49
            m.tube(
                [(0, 0, 0.31 * h + t * 0.31 * h), (cx * 0.57, cy * 0.57, cz - rz * 0.45), (cx, cy, cz)],
                [0.085, 0.06, 0.02],
                WOOD,
                5,
            )
        points = []
        for x, y, z in verts.tolist():
            scale = rng.uniform(0.78, 1.24)
            points.append((cx + x * rx * scale, cy + y * rx * scale, cz + z * rz * scale))
        look = choice("wall", "render_rough " + rng.choice(palette))
        for a, b, c in faces:
            m.face([points[a], points[b], points[c]], look, smooth=True)


def path_end(ring):
    """Gate centre and path along the outward normal of the entrance edge."""
    a, b = ring[:2]
    dx, dy = S.outward((a, b) if S.area(ring) > 0 else (b, a))
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    return {
        "line": [(x, y), (x + 12 * dx, y + 12 * dy)],
        "level": 0.035,
        "width": 2.44,
        "cross_fall": 0,
        "direction": (dx, dy),
        "surface": "gravel",
    }


def _records(parts, solid, level, site):
    if not isinstance(parts, B.Building):
        yield from parts
        return
    site.said.update(parts.left_out)
    meta = parts.more.get("real_parts", {})
    for p in parts.parts:
        info = meta.get(p.id, {})
        looks = {**parts.looks, **p.looks}
        role = info.get("role", p.id.split("_")[0])
        source = info.get("source", p.id)
        z = B.eaves(p)
        rise = info["rise"] if "rise" in info else max(B.roof_height(p), p.roof.parapet)
        for msg in info.get("guesses", ()):
            site.said.add(f"{source} guess – {msg}")
        yield {
            "id": source,
            "role": role,
            "outline": p.outline,
            "yards": p.yards,
            "base": p.base,
            "height": z + rise,
            "rise": rise,
            "roof": info.get("shape", p.roof.type),
            "wall": looks.get("wall"),
            "cover": looks.get("roof"),
            "shell": solid(parts, p, level=("far", "normal", "near")[level]) if solid else None,
            "walls": p.walls,
            "ends": p.roof.ends,
            "blocked": info.get("blocked", {}),
            "floors": B.floors(p),
        }


def _ring(points):
    # The generic cleaner removes the first corner for a repeated closing
    # pair. Remove the final point instead, to preserve the street edge.
    if len(points) > 1 and math.dist(points[0], points[-1]) < 0.02:
        points = points[:-1]
    return S.clean(points)


def _rows(site, record, i, edge, wall, overlay):
    """Keep k's door bays and blank joint spans. Coordinates follow the same edge numbering as the 1018 part."""
    source = record["id"]
    face = record["walls"][i]
    floors = record["floors"]
    dx, dy = S.direction(edge)
    length = S.length(edge)
    blocked = record.get("blocked", {}).get(str(i), ())
    for row, (low, high) in enumerate(itertools.pairwise(floors)):
        letters = face.rows[row] if row < len(face.rows) else ""
        if face.role in ("joint", "party") or not letters or not site.level:
            if not overlay:
                site.facade(f"{source}/face/{i}/{row}", edge, low, high, "blank", wall)
            continue
        margin = min(face.margin, length * 0.25)
        pitch = (length - 2 * margin) / len(letters)
        # A dial belongs to the whole stage, never to the first half of a blocked bay.
        if (overlay and record["role"] == "tower" and site.kind not in MOSQUES | EAST | {"synagogue"}
                and set(letters) == {"N"} and length > 2.4 and not record.get("has_clock")
                and record.get("dial_face", i) == i
                and not any(lo < high and hi > low for _, _, lo, hi in blocked)):
            record["has_clock"] = True
            q = site.piece(f"{source}/face/{i}/clock", "bell")
            tower_tops.clock(q, length/2, (low+high)/2, min(.22*length, .39*(high-low)), site.level == 2)
            site.mesh.add(q, (*edge[0], 0), (dx, dy))
        for j, letter in enumerate(letters):
            name = f"{source}/face/{i}/{row}/{j}"
            mode = {"D": "door", "X": "door", "L": "louvre", "-": "blank", "N": "blank"}.get(letter, "windows")
            start = margin + j * pitch
            e = [(edge[0][0] + dx * t, edge[0][1] + dy * t) for t in (start, start + pitch)]
            if overlay and mode == "blank":
                if letter == "-" and record["role"] in ("nave", "wing", "choir"):
                    # An aisle may hide the lower wall but leave the clerestory clear.
                    tops = [hi for a, b, lo, hi in blocked if a < start+pitch and b > start and lo <= low]
                    if tops and high-max(tops) > 2.3:
                        site.facade(name+"/clerestory", e, max(tops)+.15, high, "windows", wall, True)
                continue
            if overlay and mode == "louvre" and high-low >= 2.5 and pitch >= 1.6:
                q = site.piece(name+"/bells", "louvre")
                sill = max(low-.7, max((t for _, _, _, t in blocked), default=low-.7)+.15, floors[0]+.25)
                if high-sill > 2:
                    bay(q, pitch, sill-.14, high, min(pitch*.56, 1.85), sill,
                        high-sill-.46, site.s.head, wall, site.level, "louvre", True)
                    site.mesh.add(q, (*e[0], 0), (dx, dy))
                continue
            if overlay and mode == "door" and pitch >= 1.3 and high-low > 2.6:
                q = site.piece(name+"/0", "door")
                w, h = min(pitch*.48, 2.2), min(3.35, (high-low-.30)*.90)
                if site.kind in EAST:
                    mapped_details.lattice(q, pitch, w, low+.30, h, site.level)
                else:
                    bay(q, pitch, low, high, w, low+.30, h, site.s.head, wall, site.level, "door", True)
                site.mesh.add(q, (*e[0], 0), (dx, dy))
                continue
            site.facade(name, e, low, high, mode, wall, overlay)
        if not overlay:
            for j, sign in enumerate((1, -1)):
                x, y = edge[j]
                span = [(x, y), (x + dx * margin * sign, y + dy * margin * sign)][::sign]
                site.facade(f"{source}/jamb/{i}/{row}/{j}", span, low, high, "blank", wall)


def _mapped(site, record):
    name = str(record["id"])
    ring = list(record["outline"]) if record.get("walls") else _ring(record["outline"])
    if not all(math.isfinite(x + y) for x, y in ring):
        site.said.add(f"Skipped non-finite coordinates of {name}.")
        return []
    if len(ring) < 3 or abs(S.area(ring)) < 0.1 or S.self_crossing(ring):
        site.said.add(f"Skipped invalid outline {name}.")
        return []
    if S.area(ring) < 0:
        ring = [ring[1], ring[0], *reversed(ring[2:])]
    role = record.get("role", "nave")
    wall = choice("wall", record["wall"]) if record.get("wall") else site.wall
    roof = choice("roof", record["cover"]) if record.get("cover") else site.roof
    if "height" not in record:
        site.said.add(f"Guessed height of {name}.")
    try:
        base = float(record.get("base", 0))
        top = float(record.get("height", base + site.s.eaves))
    except (TypeError, ValueError):
        site.said.add(f"Skipped invalid height of {name}.")
        return []
    if not math.isfinite(top + base) or top <= base:
        site.said.add(f"Skipped invalid height of {name}.")
        return []
    h = top - base
    family = site.kind
    level = site.level
    shell = record.get("shell")
    shape = record.get("roof", "dome" if role == "dome" else "flat")
    if shape != "flat" and "rise" not in record:
        site.said.add(f"Guessed roof rise of {name}.")
    centre = S.centre(ring)
    radius = S.to_ring(centre, ring)
    edge = S.edges(ring)[0]
    axis = S.direction(edge)
    guessed = min(0.38 * h, radius) if shape != "flat" else 0
    try:
        rise = float(record.get("rise", guessed))
        if not math.isfinite(rise) or not 0 <= rise <= h:
            raise ValueError
    except (TypeError, ValueError):
        rise = guessed
        site.said.add(f"Guessed roof rise of {name}.")
    if shape == "flat" and shell is None:
        rise = 0
    z = top - rise
    m = site.piece(name)
    if shell is not None:
        symbol = ""
        if role in ("tower", "minaret", "dome"):
            if family in MOSQUES:
                symbol = "crescent"
            elif family not in EAST | {"synagogue"}:
                symbol = "cross"
        mapped_details.shell(site, record, m, wall, roof, symbol)
        if level:
            site.said.add(f"{name} – guessed fittings from the building type.")
    elif role in ("tower", "minaret") and "roof" not in record and S.inside(centre, ring):
        site.said.add(f"Guessed crown of {name}.")
        if role == "minaret" or family in MOSQUES:
            tower_tops.minaret(m, radius, h, site.s.crown if family in MOSQUES else "turkish", wall, roof, level)
        else:
            tower_tops.tower(
                m,
                2 * radius,
                h,
                site.s.crown or "needle",
                wall,
                roof,
                level,
                symbol="" if family == "synagogue" else "cross",
            )
        # Small fittings must not lift a short tower above the given height.
        high = max(q[2] for q in m.V)
        m.V = [(x, y, max(0, t) * h / high) for x, y, t in m.V]
        site.mesh.add(m, (*centre, base), axis)
        return ring
    else:
        yards = [S.cw([tuple(p) for p in r]) for r in record.get("yards", ())]
        flat = B.Part(outline=ring, yards=yards, heights=[h - rise], base=base)
        if shape in ("dome", "onion", "cone", "spire", "pyramid") and S.inside(centre, ring) and rise:
            if shape in ("dome", "onion"):
                domes.bulb(m, centre, z, radius, rise, roof, level, shape == "onion")
                # Folded metal seams form the highest surface of the roof.
                scale = rise / (max(v[2] for v in m.V) - z)
                m.V = [(x, y, z + max(0, t - z) * scale) for x, y, t in m.V]
            else:
                for a, b in S.edges(ring):
                    m.face([(*a, z), (*b, z), (*centre, top)], roof)
                flat = None
        elif rise:
            # Roof solver handles re-entrant plans. Scale its vertical component to the mapped ridge.
            flat.roof = B.Roof(
                type="gable" if shape in ("gable", "gabled") else "hip",
                pitch=35,
                ends=[0, 2] if shape in ("gable", "gabled") and len(ring) == 4 else [],
            )
        if flat:
            faces = B.roof_faces(flat)
            if not faces:
                site.said.add(f"{name} roof could not be pitched. Flat cap at mapped height.")
                z = top
                flat.roof = B.Roof()
                flat.heights = [h]
                faces = B.roof_faces(flat)
            peak = max((p[2] for f in faces or [] for p in f.points), default=z)
            for f in faces or []:
                m.face(
                    [(x, y, z + (t - z) * rise / (peak - z) if peak > z else t) for x, y, t in f.points],
                    wall if f.kind == "gable" else roof,
                )
        for yard in yards:
            for a, b in S.edges(yard):
                m.face([(*a, base), (*b, base), (*b, z), (*a, z)], wall)
    site.mesh.add(m)
    if shell is not None and role == "tower":
        # A tower set into the nave may have only one free side. Give it the clock.
        free = [i for i, e in enumerate(S.edges(ring))
                if str(i) not in record["blocked"] and S.length(e) > 2.4]
        if len(free) == 1:
            record["dial_face"] = free[0]
    for i, e in enumerate(S.edges(ring)):
        if i < len(record.get("walls", ())):
            if shell is not None:
                minaret = family in MOSQUES and role in ("tower", "minaret")
                if role == "dome" or minaret:
                    if record["walls"][i].role != "joint":
                        mapped_details.drum(site, record, i, e, wall, minaret)
                    continue
                mapped_details.wall_trim(site, record, i, e, wall, temple=family in EAST,
                                         church=family not in EAST | MOSQUES | {"synagogue", "concrete"})
            _rows(site, record, i, e, wall, shell is not None)
            continue
        if i in record.get("joint", ()):
            continue
        if role in ("tower", "minaret"):
            if shell is None:
                site.facade(f"{name}/shaft/{i}", e, base, z, "blank", wall)
            if level and z - base > 4:
                site.facade(f"{name}/bell/{i}", e, base + 0.67 * (z - base), z, "louvre", wall, True)
                if i == 0 and role == "tower" and family not in MOSQUES:
                    q = site.piece(name + "/clock", "bell")
                    tower_tops.clock(
                        q,
                        S.length(e) / 2,
                        base + 0.53 * (z - base),
                        min(0.18 * S.length(e), 0.095 * (z - base)),
                        level == 2,
                    )
                    site.mesh.add(q, (*e[0], 0), S.direction(e))
        else:
            mode = "door" if i == 0 and role in ("nave", "main", "porch") and not base else "windows"
            if role in ("dome", "chimney", "stair tower"):
                mode = "blank"
            site.facade(f"{name}/face/{i}", e, base, z, mode, wall, shell is not None)
    return ring


def draw(
    kind="",
    *,
    outline=(),
    parts=(),
    tags=None,
    country="",
    year=0,
    seed=0,
    level="full",
    yard=False,
    blocked=(),
    edits=None,
    night=False,
    solid=None,
    record=None,
):
    """Make an invented building or dress a supplied plan. All map coordinates are in one local frame."""
    from .building_draw import Drawn

    from . import real_parts as rp

    context = parts.more.get("map_context", {}) if isinstance(parts, B.Building) else {}
    tags = rp.evidence(record, tags, context.get("tags"))
    year = year or context.get("year") or rp.built(tags)
    country = country or context.get("country", "")
    style = kind or choose(tags, country.upper(), year)
    level = {"block": 0, "far": 0, "light": 1, "normal": 1, "full": 2, "near": 2}.get(level, level)
    if level not in (0, 1, 2):
        raise ValueError("Choose block, light or full.")
    site = _Site(style, level, seed)
    if not kind and tags.get("building:architecture") != style:
        site.said.add(f"Guessed {style} from place and use.")
    if not year:
        site.said.add("Construction year unknown, period details are guesses.")
    s = site.s
    ring = _ring(outline)
    if (
        len(outline)
        and not parts
        and (len(ring) < 3 or not all(math.isfinite(x + y) for x, y in ring) or abs(S.area(ring)) < 0.1)
    ):
        site.said.add("Skipped incomplete outline.")
        ring = []
    elif parts:
        ring = [p for r in _records(parts, solid, level, site) for p in _mapped(site, r)]
    elif ring:
        if S.area(ring) < 0:
            ring = [ring[1], ring[0], *reversed(ring[2:])]
        edges = S.edges(ring)
        width, depth = map(S.length, edges[:2])
        guesses = []
        finishes = rp.finishes(tags, s.wall, s.roof, guesses)
        site.said.update("Guessed " + g for g in guesses)
        wall, roof = tags.get("wall", finishes["wall"]), tags.get("cover", finishes["roof"])
        site.wall, site.roof = choice("wall", wall), choice("roof", roof)
        height = rp._number(tags.get("height"), True) or None
        if not height:
            site.said.add("Guessed the height from the style.")
        # With one rectangular outline and no mapped subdivisions, fit the
        # whole composition. An explicit roof or irregular footprint wins.
        if (
            len(ring) == 4
            and S.orthogonal(S.rotate(ring, -S.main_angle(ring)), 0.001)
            and not S.self_crossing(ring)
            and min(width, depth) > 1
            and not any(tags.get(k) for k in ("roof:shape", "roof:height", "roof:levels", "roof:angle",
                                              "roof:direction", "roof:orientation", "building:levels"))
        ):
            site.said.add("Guessed the subdivisions inside the outline.")
            site.default()
            dx, dy = S.direction(edges[0])
            xs, ys, zs = zip(*site.mesh.V)
            x0, y0 = min(xs), min(ys)
            sx, sy = width / (max(xs) - x0), depth / (max(ys) - y0)
            sz = height / max(zs) if height else 1
            x, y = ring[0]
            site.mesh.V = [
                (x + (a - x0) * sx * dx - (b - y0) * sy * dy, y + (a - x0) * sx * dy + (b - y0) * sy * dx, z * sz)
                for a, b, z in site.mesh.V
            ]
        else:
            # Pass the whole roof description through the same solver as a mapped part.
            plan = dict(tags)
            plan.setdefault("building", "church")
            if not plan.get("roof:shape"):
                plan["roof:shape"] = "gabled" if s.pitch or plan.get("roof:height") else "flat"
                site.said.add("Guessed roof shape from the style.")
                if s.pitch:
                    plan.setdefault("roof:angle", str(s.pitch))
            if not height and not plan.get("building:levels"):
                rise = min(width * .5 * math.tan(math.radians(s.pitch)), s.eaves)
                plan["height"] = s.eaves + (rp._number(plan.get("roof:height"), True) or rise)
            building = rp.make({"id": "main", "tags": plan, "rings": [ring]}, [], country=country, year=year)
            for part in building.parts:
                part.looks.update(wall=wall, roof=roof)
            ring = [p for r in _records(building, rp.solid, level, site) for p in _mapped(site, r)]
    else:
        site.said.add("Guessed the plan and sizes from the style.")
        site.default()
        ring = S.rect(-s.width / 2, 0, s.width / 2, s.depth)
    if ring and yard and level:
        # Draw the gate in the front edge's frame. Transform exclusions too.
        front = _ring(outline) if len(outline) else ring
        dx, dy = path_end(front)["direction"]
        axis = (-dy, dx)
        angle = math.atan2(axis[1], axis[0])
        local = S.rotate(ring, -angle)
        obstacles = [S.rotate(r, -angle) for r in blocked if len(r) >= 3]
        mid = S.rotate([path_end(front)["line"][0]], -angle)[0]
        if abs(S.bbox(local)[1] - mid[1]) > 0.1:
            site.said.add("Left out a yard with an inset entrance.")
        else:
            body, site.mesh = site.mesh, Mesh()
            site.yard(local, obstacles, site.kind in MOSQUES or site.kind in EAST or site.kind == "synagogue", mid[0])
            body.add(site.mesh, d=axis)
            site.mesh = body
    if context and edits:
        # Projected moves were applied before cutting. Keep the 3D edits of named fittings.
        sources = {i["source"] for i in parts.more["real_parts"].values()} | {context["outline"]}
        edits = {key: ({"look": rule["look"]} if "look" in rule else {}) if key in sources else rule
                 for key, rule in edits.items()}
    result = Drawn(level, mapped_details.edited(site, edits or {}), [], site.names, site.said, site.rng.random())
    result.night = bool(night)
    return result


def apply_glass(drawing, mesh, material):
    """After buildings.mesh, supply bpy.data.materials.new or a keyed factory. No borrowed lights."""
    glaze(mesh, drawing.mesh, material, drawing.night)
