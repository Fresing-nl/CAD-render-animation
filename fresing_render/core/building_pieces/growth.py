"""1018r. Dress the recorded footprints, without a second placement lottery.

Attached parts, stacks and dormers are already in the building. For the other
entries work from the outer left corner towards the wall (+y), in metres.
"""

import math

from . import BLOCK, LIGHT, CLOSE, STEP, WHAT, Mesh
from . import balconies, life
from .. import building_shape as S

IRON = ("frame", "steel dark")
ZINC = ("gutter", "zinc grey")
STONE = ("sill", "stone grey")
WOOD = ("frame", "{frame}")
GLASS = ("glass", "home")
DARK = ("dark", "")
CAPS = (True, True)
BALCONIES = {"balcony_slab", "balcony_brackets", "balcony_posts", "loggia"}
BAYS = {"bay_window", "oriel"}
DORMERS = {"box_dormer", "rear_lift", "dormer_row", "dormer"}


def opening(h, i, o):
    """The host opening stays, but has no second set of steps or blinds."""
    if o.q.kind == "door" and o.q.storey == 0 and h.removed("door_steps"):
        o.words["approach"] = True
    for key in ("shutters", "awning", "canopy", "open_porch"):
        if h.removed(key):
            if key == "shutters":
                o.words["shutters"] = "none"
            elif o.words.get("over") == ("porch" if key == "open_porch" else key):
                o.words["over"] = "none"
    for key in ("door_steps", "ramp", "canopy", "open_porch", "awning", "shutters"):
        item = h.items.get(key)
        if not item or item["wall"] != i:
            continue
        a, b = item["detail"]["u"]
        if not a <= (o.x0 + o.x1) / 2 <= b:
            continue
        if key in ("door_steps", "ramp") and o.q.kind == "door" and o.q.storey == 0:
            o.words["approach"] = True
        elif key == "shutters" and item["slot"] == o.slot:
            o.words["shutters"] = "none"
        elif key in ("canopy", "open_porch", "awning") and item["z0"] < o.z1 + 0.1 and item["z1"] > o.z0:
            o.words["over"] = "none"


def draw(sh, cover):
    for key, item in sh.house.items.items():
        if item["part"] or key == "chimney" or key in DORMERS:
            continue
        a, b, _, c = item["outline"]
        w, d = math.dist(a, b), math.dist(a, c)
        slot = sh.house.slot("growth/" + key) * STEP
        m = Mesh(slot)
        m.one = sh.house.number("growth/" + key)
        level = sh.house.level
        if item["family"] == "roofs":
            _roof(m, item, w, d, cover.lift, level)
        else:
            _wall(m, item, w, d, sh, level)
        if level == BLOCK and len(m.N) == 1:
            # A distant silhouette can also be seen from above or behind.
            m.face([(x, y, z-.00004) if item["family"] == "roofs" or key in
                     ("door_steps", "ramp", "coal_hole", "cellar_hatch", "basement", "plinth_storey",
                      "open_porch", "awning", "canopy") else (x, y+.00004, z)
                    for x, y, z in reversed(m.V)], m.looks[0])
        if not m.N:
            raise ValueError(f"No drawing for growth rule {key}")
        sh.m.add(m, (*a, 0), S.direction((a, b)))


def _slope(m, w, d, z, rise, thick, look):
    """Solid slab, with its low edge at the outlet (y = 0)."""
    _skin(m, [(0, 0, z), (w, 0, z), (w, d, z + rise), (0, d, z + rise)], thick, look)


def _skin(m, top, thick, look):
    base = [(x, y, z - thick) for x, y, z in top]
    m.face(top, look)
    m.face(base[::-1], look)
    for k in range(len(top)):
        m.face([base[k - 1], base[k], top[k], top[k - 1]], look)


def _guard(m, path, z, high, level):
    m.tag = m.tag // STEP * STEP + WHAT["rail"]
    balconies.railing(m, "sheet" if level <= LIGHT else "bars", path, z, z + high, level)


def _balcony(m, key, w, d, z, top, info, level):
    floor = z + 0.16
    fall = info["fall"] * d
    m.tag += WHAT["balcony"]
    _slope(m, w, d, floor - fall, fall, 0.16 - fall, STONE)
    if key == "loggia":
        for x in (0, w - 0.12):
            m.box(x+.004, x + .116, .004, d-.004, floor - fall, top - 0.12, WOOD)
        _slope(m, w, d, top - fall, fall, 0.12, ZINC)
    for x in (0.12, w - 0.12):
        if key == "balcony_posts":
            m.box(x - 0.055, x + 0.055, 0.08, 0.19, 0, z + 0.02, WOOD)
        elif key == "balcony_brackets":
            m.tube([(x, d, z - 0.55), (x, 0.1, z + 0.02)], 0.045, IRON, 4, CAPS)
    path = [(0.06, d), (0.06, 0.06), (w - 0.06, 0.06), (w - 0.06, d)]
    _guard(m, path[1:3] if key == "loggia" else path, floor - fall, info["rail"] + fall, level)


def _stairs(m, sh, item, w, d, level):
    detail = item["detail"]
    landing, n = detail["landing"], detail["steps"]
    z = item["z1"] - detail["rail"]
    door = next(o for o in sh.open[item["wall"]] if o.slot(sh.p.id, item["wall"]) == item["slot"])
    centre = (door.u0 + door.u1) / 2 - detail["u"][0]
    left = centre < w / 2
    run = w - max(landing, min(centre, w - centre) + landing / 2)
    a, b = (0, w - run) if left else (run, w)
    m.tag += WHAT["step"]
    if level == BLOCK:
        # Keep the landing and the descending flight legible in silhouette.
        m.face([(a, 0, z), (b, 0, z), (b, d, z), (a, d, z)], STONE)
        lo, hi, low, high = (b, w, z, 0) if left else (0, a, 0, z)
        m.face([(lo, 0, low), (hi, 0, high), (hi, d, high), (lo, d, low)], STONE)
        m.tag += WHAT["rail"] - WHAT["step"]
        for x, y, h, k in ((a, b, z, z), (lo, hi, low, high)):
            m.face([(x, 0, h), (y, 0, k), (y, 0, k + 1), (x, 0, h + 1)], ("panel", "bars {rail}"))
        return
    m.box(a, b, 0, d, z - 0.15, z, STONE)
    for x in (a + 0.06, b - 0.06):
        m.box(x - 0.045, x + 0.045, 0.02, 0.11, 0, z - 0.15, IRON)
    dx = (1 if left else -1) * run / n
    start = b if left else a
    for j in range(n):
        x = start + j * dx
        t = z * (1 - (j + 1) / n)
        m.box(min(x, x + dx), max(x, x + dx), 0, d, t, t + z / n, STONE)
    end = start + n * dx
    for y in (0.04, d - 0.04):
        m.tube([(start, y, z - 0.1), (end, y, 0)], 0.07, IRON, 4, CAPS)
        m.tag = m.tag // STEP * STEP + WHAT["rail"]
        m.tube([(start, y, z + 1), (end, y, 1)], 0.028, IRON, 6, CAPS)
        for j in range(n + 1):
            x, t = start + j * dx, z * (1 - j / n)
            m.box(x - 0.018, x + 0.018, y - 0.018, y + 0.018, t, t + 1, IRON)
    far = 0.04 if left else w - 0.04
    _guard(m, [(far, d), (far, 0.04), (start, 0.04)], z, 1, level)


def _bay(m, sh, item, w, d, level):
    info, z, top = item["detail"], item["z0"], item["z1"]
    m.tag += WHAT["box"]
    tilt = min(0.2 * w, d * 0.48) if item["id"] == "bay_window" else 0
    plan = [(0, d), (tilt, 0), (w - tilt, 0), (w, d)]
    frame = ("frame", info["frame"])
    for index, (a, b) in enumerate(zip(plan, plan[1:])):
        if not tilt and index != 1:
            # Square returns butt against the back of the front panel.
            a, b = (a[0], max(.055, a[1])), (b[0], max(.055, b[1]))
        length = math.dist(a, b)
        panel = Mesh(m.tag)
        bottom = z
        for slot in info["slots"]:
            o = next(q for q in sh.open[item["wall"]] if q.slot(sh.p.id, item["wall"]) == slot)
            panel.box(0, length, 0, 0.055, bottom, o.z0 - .05, ("wall", info["wall"]))
            panel.box(.004, length-.004, -0.028, 0.06, o.z0 - 0.05, o.z0, STONE)
            count = info["leaves"] if length > 0.9 else 1
            if count % 2 == 0:
                count += 1  # Keep the centre light clear of a mullion.
            for j in range(count):
                x, right = length * j / count, length * (j + 1) / count
                panel.box(x, x + 0.045, 0, 0.055, o.z0, o.z1, frame)
                panel.tag = panel.tag // STEP * STEP + WHAT["glass"]
                panel.box(x + 0.045, right - (.04 if j == count-1 else 0), 0.02, 0.033, o.z0, o.z1, GLASS, skip="b")
                panel.tag = m.tag
            panel.box(length - 0.04, length, 0, 0.055, o.z0, o.z1, frame)
            bottom = o.z1
        panel.box(0, length, .004, 0.055, bottom, top - 0.05, frame)
        m.add(panel, (*a, 0), S.direction((a, b)))
    _skin(m, [(x, y, top - (d - y) * info["fall"]) for x, y in plan], 0.06, ZINC)
    m.face([(x, y, z) for x, y in reversed(plan)], STONE)


def _porch(m, key, w, d, z, top, info, level):
    m.tag += WHAT["porch" if key == "open_porch" else key]
    fall = info["fall"] * d
    cloth = ("cloth", "{awning}")
    _slope(m, w, d, top - fall, fall, 0.018 if key == "awning" else 0.095, cloth if key == "awning" else ZINC)
    if key == "awning":
        m.box(0, w, 0, 0.012, z, top - fall - 0.018, cloth)
        m.tube([(0, d - 0.06, top - 0.06), (w, d - 0.06, top - 0.06)], 0.06, ZINC, 10, CAPS)
    for x in (0.09, w - 0.09):
        if key == "open_porch":
            r = info["posts"] / 2
            m.box(x - r, x + r, 0.04, 0.04 + 2 * r, 0, top - fall - 0.09, WOOD)
        else:
            m.tube([(x, d, z), (x, d * 0.55, z + 0.02), (x, 0.03, top - fall - 0.02)], 0.022, IRON, 6, CAPS)


def _wall(m, item, w, d, sh, level):
    key, info = item["id"], item["detail"]
    z, top = item["z0"], item["z1"]
    if key == "outside_stairs":
        _stairs(m, sh, item, w, d, level)
        return
    if level == BLOCK:
        # Keep small things visible as their front silhouette from the street.
        m.tag += WHAT.get(key, WHAT["wall"])
        if key in BALCONIES:
            m.tag = m.tag // STEP * STEP + WHAT["balcony"]
            floor = z + 0.16
            front = floor - d * info["fall"]
            if sh.house.thin < 4:
                _slope(m, w, d, front, floor - front, front - z, STONE)
            m.tag += WHAT["rail"] - WHAT["balcony"]
            high = floor + info["rail"]
            m.face([(0, 0, front), (w, 0, front), (w, 0, high), (0, 0, high)], ("panel", "bars {rail}"))
        elif key in ("door_steps", "ramp", "coal_hole", "cellar_hatch", "basement", "plinth_storey"):
            toe = z if key == "ramp" else top
            m.face([(0, 0, toe), (w, 0, toe), (w, d, top), (0, d, top)], STONE)
        elif key in ("open_porch", "awning", "canopy"):
            fall = info["fall"] * d
            m.face([(0, 0, top - fall), (w, 0, top - fall), (w, d, top), (0, d, top)], ZINC)
        elif key == "shutters":
            for x in (0, w - info["leaf"]):
                r = x + info["leaf"]
                m.face([(x, 0, z), (r, 0, z), (r, 0, top), (x, 0, top)], ("shutter", "{shutter}"))
        else:
            m.face([(0, 0, z), (w, 0, z), (w, 0, top), (0, 0, top)], GLASS if key in BAYS else STONE)
        return
    if key in BALCONIES:
        _balcony(m, key, w, d, z, top, info, level)
    elif key in BAYS:
        _bay(m, sh, item, w, d, level)
    elif key in ("open_porch", "awning", "canopy"):
        _porch(m, key, w, d, z, top, info, level)
    elif key in ("ramp", "door_steps"):
        m.tag += WHAT["step"]
        n = info["steps"]
        if n:
            for j in range(n):
                m.box(0, w, d * j / n, d * (j + 1) / n, z, top * (j + 1) / n, STONE)
        else:
            _slope(m, w, d, z, top - z, 0.1, STONE)
        if top > 0.35 or not n:
            for x in (0.045, w - 0.045):
                m.tube([(x, 0, z), (x, 0, z + 0.9), (x, d, top + 0.9), (x, d, top)], 0.023, IRON, 6, CAPS)
    elif key in ("basement", "plinth_storey"):
        m.tag += WHAT["plinth"]
        lo, hi, sill, head = info["window"]
        _slope(m, w, d, z, info["fall"] * d, 0.08, STONE)
        m.box(0, w, 0, 0.08, z, top-.004, STONE)
        for x in (0, w - 0.08):
            m.box(x, x + 0.08, 0.08, d, z, top-.004, STONE)
        m.box(0, w, d+.005, d + 0.1, z, info["ceiling"]-.005, ("wall", info["wall"]))
        m.box(lo, hi, d - 0.03, d, sill, head, GLASS)
        if info["grate"]:
            for j in range(1, 16):
                x = w * j / 16
                m.box(x - 0.01, x + 0.01, 0, d, top - 0.022, top, IRON)
    elif key == "arcade":
        m.tag += WHAT["porch"]
        n = info["arches"]
        for j in range(n + 1):
            x = 0.09 + (w - 0.18) * j / n
            m.box(x - 0.09, x + 0.09, 0, 0.18, z, top-.65, STONE)
            if j < n:
                span = (w - 0.18) / n
                arch = [
                    (x + span / 2 * (1 - math.cos(k * math.pi / 12)), top - 0.65 + 0.52 * math.sin(k * math.pi / 12))
                    for k in range(13)
                ]
                for k, (a, b) in enumerate(zip(arch, arch[1:])):
                    shared = tuple(side for side, inside in ((1, j < n-1 or k < 11), (3, j or k)) if inside)
                    m.slab([a, b, (b[0], top), (a[0], top)], 0, 0.18, STONE, back=True, open_=shared)
        m.box(0, w, 0.18, d, top - 0.14, top, STONE)
    elif key == "shutters":
        m.tag += WHAT["shutter"]
        for x in (0, w - info["leaf"]):
            m.box(x, x + info["leaf"], 0, d - 0.012, z, top, ("shutter", "boards {shutter}"))
            for h in (z + 0.14 * (top - z), top - 0.14 * (top - z)):
                m.box(x + 0.03, x + info["leaf"] - 0.03, d - 0.012, d, h - 0.024, h + 0.024, IRON)
    elif key == "flower_box":
        # A style can put a bay in front of this sill after the wall was
        # measured. Its mounting straps still start at the recorded wall.
        centre = sum(info["u"]) / 2
        offset = 0.0
        for opening in sh.open[item["wall"]]:
            if opening.u0 <= centre <= opening.u1 and abs(opening.z0 - top - 0.025) < 0.001:
                box = sh.house.words(opening.letter).get("box")
                if box:
                    offset = float(box.get("d", 0.7))
        m.tag += WHAT["flowers"]
        m.box(0, w, -offset, d - offset, z, top - 0.05, ("frame", "timber brown"))
        for x in (0.12 * w, 0.88 * w):
            m.box(x - 0.02, x + 0.02, -offset, d, z - 0.015, z, IRON)
        if level == CLOSE:
            life._leaves(
                m,
                0.025,
                w - 0.025,
                0.025 - offset,
                d - 0.025 - offset,
                top - 0.068,
                top + 0.018,
                max(12, round(w * 78)),
                seed=round(m.one * 1000),
                size=0.041,
            )
        else:
            for j in range(7):
                m.lathe([(0.018, top - 0.05), (0.068, top)], ("plant", "hedge"), ((j + 0.5) * w / 7, d / 2 - offset), 6)
    elif key == "gutter":
        _drain(m, info, w, d)
    else:
        _fitting(m, item, w, d, level)


def _drain(m, info, w, d):
    """Run to the recorded head, offset under the eave and drop to the outlet."""
    m.tag += WHAT["gutter"]
    x, z = info["head"]
    y = d - info["projection"]
    for end in info["run"]:
        u = end - info["u"][0]
        if abs(u - w / 2) > 0.001:
            m.tube([(w / 2, y, z), (u, y, z + abs(end - x) * info["fall"])], 0.067, ZINC, 8, CAPS)
    m.tag += WHAT["downpipe"] - WHAT["gutter"]
    r = info["pipe_d"] / 2
    m.tube(
        [(w / 2, y, z), (w / 2, y, z - 0.12), (w / 2, d / 2, z - 0.38), (w / 2, d / 2, 0.15), (w / 2, 0, 0.06)],
        r,
        ZINC,
        10,
        CAPS,
    )
    for h in (0.28, z * 0.5, z - 0.5):
        m.box(w / 2 - r, w / 2 + r, d / 2, d, h - 0.018, h + 0.018, IRON)


def _fitting(m, item, w, d, level):
    key, info = item["id"], item["detail"]
    z, t = item["z0"], item["z1"]
    if key in ("pipe", "flue"):
        m.tag += WHAT["downpipe"]
        m.tube([(w / 2, d / 2, z), (w / 2, d / 2, t)], w * 0.47, ZINC, 10, (True, True))
        for j in range(math.ceil(t / 1.6)):
            h = 0.2 + j * 1.6
            m.box(0, w, d / 2, d, h, h + 0.035, IRON)
        if key == "flue":
            m.lathe([(w * 0.52, t - 0.15), (w * 0.6, t - 0.08), (w * 0.3, t+.006)], ZINC, (w / 2, d / 2), caps=CAPS)
    elif key == "cable":
        m.tag += WHAT["band"]
        m.tube([(0, d / 2, t), (w / 2, d / 2, z + 0.01), (w, d / 2, t)], 0.012, IRON, 6, CAPS)
    elif key in ("brick_band", "string_course", "cornice"):
        m.tag += WHAT["band"]
        n = 2 if key == "brick_band" else 3
        for j in range(n):
            m.box(
                0,
                w,
                0.2 * d * (n - j - 1),
                d,
                z + (t - z) * j / n,
                z + (t - z) * (j + 1) / n,
                ("wall", info["wall"]) if key == "brick_band" else STONE,
                skip=("d" if j else "") + ("u" if j+1 < n else ""),
            )
            if j:
                front = .2 * d * (n-j-1)
                height = z + (t-z) * j / n
                m.face([(0, front, height), (0, front+.2*d, height),
                        (w, front+.2*d, height), (w, front, height)],
                       ("wall", info["wall"]) if key == "brick_band" else STONE)
    elif key == "corner_stones":
        m.tag += WHAT["corner"]
        n = max(1, round(t / info["block_h"])) if level > LIGHT else max(2, round(t))
        for j in range(n):
            m.box(0, w * (0.72 if j % 2 else 1), 0, d, j * t / n, (j + 1) * t / n - 0.008, STONE)
    elif key in ("pilaster", "gable_top"):
        m.tag += WHAT["corner"]
        m.box(0.07 * w, 0.93 * w, 0.02 * d, d, z, t - 0.08, STONE)
        m.box(0, w, 0, d, t - 0.08, t, STONE)
    elif key == "bricked_window":
        m.tag += WHAT["wall"]
        m.box(0, w, 0, d, z, t, ("wall", info["wall"]), skip="b")
    elif key == "tie_plate":
        m.tag += WHAT["hinge"]
        for x in (0.02, w - 0.02):
            m.tube([(x, d, z), (w - x, d, t)], 0.02, IRON, 4, CAPS)
        m.box(0.32 * w, 0.68 * w, 0, d, (z + t) / 2 - 0.035, (z + t) / 2 + 0.035, IRON)
    elif key == "boot_scraper":
        m.tag += WHAT["step"]
        m.tube(
            [(0.015, d / 2, z), (0.015, d / 2, t - 0.015), (w - 0.015, d / 2, t - 0.015), (w - 0.015, d / 2, z)],
            0.015,
            IRON,
            6,
            CAPS,
        )
    elif key == "coal_hole":
        m.tag += WHAT["step"]
        m.lathe([(0.5 * w, z), (0.5 * w, t), (0.44 * w, t), (0.44 * w, t - 0.006)], IRON, (w / 2, d / 2), 16)
    elif key == "cellar_hatch":
        m.tag += WHAT["step"]
        m.box(0, w, 0, d, z, t, ZINC)
        for x in (0.15 * w, 0.85 * w):
            m.box(x - 0.04, x + 0.04, d - 0.24, d, t, t + 0.012, IRON)
    elif key == "bracket_lamp":
        m.tag += WHAT["frame"]
        m.tube([(w / 2, d, t - 0.05), (w / 2, w / 2, t - 0.05), (w / 2, w / 2, t - 0.12)], 0.02, IRON, 8, CAPS)
        m.lathe([(0.07, z), (0.1, t - 0.16), (0.025, t - 0.11)], ("glass", "frosted"), (w / 2, w / 2), 8, caps=CAPS)
        m.lathe([(0.11, t - 0.16), (0.025, t - 0.1)], IRON, (w / 2, w / 2))
    elif key == "house_number":
        m.tag += WHAT["sign"]
        life.plaque(m, int(info["text"]), ("frame", "steel blue"), w / 2, d, z, w, d, t - z)
    elif key in ("meter_box", "wall_vent", "bell", "letter_box"):
        m.tag += WHAT["bell" if key == "bell" else "vent" if key == "wall_vent" else "frame"]
        m.box(0, w, 0.01, d, z, t, ZINC)
        if key == "bell":
            m.box(w * 0.3, w * 0.7, 0, 0.01, z + 0.04, z + 0.08, WOOD)
        elif key == "letter_box":
            m.box(0.1 * w, 0.9 * w, 0, 0.01, t - 0.1, t - 0.055, DARK)
            m.box(0, w, 0, 0.01, t - 0.025, t, IRON)
        elif key == "wall_vent":
            for j in range(5):
                m.box(0.012, w - 0.012, 0, 0.01, z + 0.02 + j * 0.03, z + 0.036 + j * 0.03, IRON)
        else:
            m.box(0.02, w - 0.02, 0, 0.01, z + 0.02, t - 0.02, WOOD)
            m.box(0.09, w - 0.09, -0.004, 0, t - 0.22, t - 0.09, DARK)


def _roof(m, item, w, d, lift, level):
    key, info = item["id"], item["detail"]
    # Feet are on the structural plane. Carry them through the covering,
    # including the relief of close tiles, without moving them in plan.
    feet = info["feet"]
    base, top = item["z0"], item["z1"]
    extra = lift + (0.11 if level == CLOSE and max(feet) - min(feet) > 0.01 else 0)
    z = max(feet) + extra
    height = top - max(feet)
    t = z + height
    ring = [(0, 0), (w, 0), (w, d), (0, d)]
    if level == BLOCK:
        m.tag += WHAT.get(key, WHAT["roof"])
        m.face([(*q, h + height + lift) for q, h in zip(ring, feet)], ("panel", "solar") if key == "solar" else ZINC)
        return
    if key in ("solar", "roof_window", "snow_guard"):
        m.tag += WHAT[{"solar": "solar", "roof_window": "roof window", "snow_guard": "rail"}[key]]

        def plane(x, y, h):
            return (x, y, feet[0] + extra + h + x / w * (feet[1] - feet[0]) + y / d * (feet[3] - feet[0]))

        if key == "snow_guard":
            for x in (0.05, w / 2, w - 0.05):
                m.tube([plane(x, d / 2, -extra), plane(x, d / 2, height)], 0.017, IRON, 6, CAPS)
            for h in (0.07, height):
                m.tube([plane(0.05, d / 2, h), plane(w - 0.05, d / 2, h)], 0.021, ZINC, 8, CAPS)
            return
        if key == "solar":
            rail = info["rails"]
            for y in (d * 0.2, d * 0.8):
                _skin(
                    m,
                    [plane(x, v, height - 0.026) for x, v in ((0, y), (w, y), (w, y + rail), (0, y + rail))],
                    height + extra - 0.026,
                    ZINC,
                )
        else:
            _skin(m, [plane(*q, height - 0.026) for q in ring], height + extra - 0.026, ZINC)
        count = info.get("panels", 1)
        for k in range(count):
            x, r = w * k / count, w * (k + 1) / count
            _skin(m, [plane(u, v, height - 0.003) for u, v in ((x, 0), (r, 0), (r, d), (x, d))], 0.023, IRON)
            lip = min(0.027, (r - x) * 0.1, d * 0.1)
            _skin(
                m,
                [
                    plane(u, v, height)
                    for u, v in ((x + lip, lip), (r - lip, lip), (r - lip, d - lip), (x + lip, d - lip))
                ],
                0.003,
                ("panel", "solar") if key == "solar" else GLASS,
            )
    elif key in ("aerial", "lightning_rod", "weather_vane", "ridge_end", "roof_vent"):
        m.tag += WHAT["vents" if key == "roof_vent" else "antenna"]
        radius = min(w, d) * 0.45
        r = radius * 0.76 if key in ("roof_vent", "ridge_end") else 0.016
        m.lathe([(radius, base), (radius, z + 0.05), (r, z + 0.08), (r, t)], ZINC, (w / 2, d / 2), 10, caps=CAPS)
        if key == "aerial":
            m.tube([(w / 2, -0.4, t - 0.08), (w / 2, 0.6, t - 0.08)], 0.012, ZINC, 6, CAPS)
            for j in range(5):
                y = -0.38 + 0.235 * j
                m.tube([(-0.28, y, t - 0.065), (0.46, y, t - 0.065)], 0.009, ZINC, 6, CAPS)
        elif key == "weather_vane":
            m.slab(
                [
                    (-0.28, t - 0.11),
                    (0.18, t - 0.11),
                    (0.18, t - 0.19),
                    (0.46, t - 0.09),
                    (0.18, t),
                    (0.18, t - 0.07),
                    (-0.28, t - 0.07),
                ],
                d / 2 - 0.012,
                d / 2 + 0.012,
                IRON,
                back=True,
            )
        elif key == "roof_vent":
            m.lathe([(radius, t - 0.08), (radius, t - 0.05), (0.022, t)], IRON, (w / 2, d / 2))
    elif key in ("roof_tank", "air_handler", "lift_housing"):
        m.tag += WHAT["aircon" if key == "air_handler" else "roof"]
        m.box(0, w, 0, d, base, z + 0.15, STONE)
        if key == "roof_tank":
            r = min(w, d) / 2
            m.lathe([(r, z + 0.15), (r, t - 0.12), (0.25 * r, t)], ZINC, (w / 2, d / 2), 20)
        else:
            m.box(
                0.03, w - 0.03, 0.03, d - 0.03, z + 0.15, t - 0.08, ZINC if info["louvres"] else ("wall", info["wall"])
            )
            _slope(m, w, d, t - info["fall"] * d, info["fall"] * d, 0.08, ZINC)
            if info["louvres"]:
                for j in range(12):
                    m.box(0.15, w - 0.15, 0, 0.03, z + 0.28 + j * 0.08, z + 0.32 + j * 0.08, IRON)
    elif key in ("roof_walk", "roof_terrace", "parapet"):
        m.tag += WHAT["parapet" if key == "parapet" else "roof"]
        height = info.get("decking", height)
        fall = info["fall"] * d
        cap = info.get("coping", 0)
        _slope(m, w, d, z + height - fall - cap, fall, height + lift - cap, STONE)
        if key == "roof_terrace":
            _guard(m, [*ring, ring[0]], z + height - fall, info["rail"], level)
        elif key == "parapet":
            _slope(m, w, d, t - fall, fall, info["coping"], ZINC)
