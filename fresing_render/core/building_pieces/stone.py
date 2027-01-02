"""1018l. A facing in front of a continuous mortar bed. All lengths in metres.

Work in the wall's coordinates. Cut the courses at actual openings, never at the
extra UV seams used to darken the wall below a sill. A return ends on the mitre
plane shared by the two walls. Its long and short arms swap every course.
"""
import math
import random

from . import STEP, WHAT
from .looks import BRICK, STONE, choice
from .mesh import Mesh
from .shell import cells, clip, free

BED = ("sill", "stone #797268")
ZINC = ("gutter", "zinc grey")
SHADE = ("dark", "")
PITCH = .2215  # 1018b: facing brick plus perp
COURSE = .0625


def wear(b):
    return {"new": 0, "renovated": 0, "old": 2, "run down": 3}.get(b.care, 1)


def _tones(word, brick):
    table = BRICK if brick else STONE
    base = choice("wall", word)[1].split()[-1]
    if not base.startswith("#") or len(base) != 7 or any(c not in "0123456789abcdefABCDEF" for c in base[1:]):
        base = table["red" if brick else "cream"]
    rgb = bytes.fromhex(base[1:])
    # Plain, granular stone. Sampling a bond again across each cut face
    # would put a second set of joints through the middle of the stones.
    return [("sill", "stone #" + bytes(min(255, round(v * k)) for v in rgb).hex())
            for k in (.74, .88, .96, 1., 1.06, 1.14)]


def _corner(sh, i, right, row, tones):
    """The two sides of one quoin share a colour, including round the last turn."""
    corner = sh.next[i] if right else i
    return random.Random(sh.house.number(f"{sh.p.id}/corner/{corner}/{row}")).choice(tones)


def _block(sh, i, q, e, material, bevel, bed, left=False, right=False, fracture=None):
    """Facing, small bevel, then a short return to the backing. Ends at a mitre stay square."""
    n = sh.n[i]
    cx = sum(x for x, z in q) / len(q)
    cz = sum(z for x, z in q) / len(q)
    # Homothetic inset keeps each bevel plane flat on a broken stone too.
    scale = min(.18, bevel / max(.01, max(abs(z - cz) for x, z in q)))

    def ring(depth, shrink):
        def point(x, z):
            if (left and x == 0) or (right and x == n):
                x += sh.past(i, x == n, depth, depth)
            else:
                x += (cx - x) * shrink
            return sh.on(i, x, -depth, z + (cz - z) * shrink)
        return [point(x, z) for x, z in q]

    face = ring(e, scale)
    if fracture:
        # A shallow ridge catches the light on a split face.
        f = fracture.uniform(.7, 2.3)
        peak = sh.on(i, cx, -e - fracture.uniform(.002, .013), cz)
        uv = [(sh.run[i] + cx + f * (x - cx), cz + f * (z - cz)) for x, z in q]
        for j in range(len(q)):
            sh.m.face([face[j - 1], face[j], peak], material,
                      [uv[j - 1], uv[j], (sh.run[i] + cx, cz)])
    else:
        sh.m.face(face, material, [(sh.run[i] + x, z) for x, z in q])
    # In the returns a single splay takes the place of two bevel faces.
    simple = sh.sections and sh.role[i] != "front" and not (left or right)
    rim = None if simple else ring(e - bevel, 0)
    back = ring(bed, 0)
    for k in range(len(q)):
        j = k - 1
        if q[j][0] == q[k][0] and ((left and q[k][0] == 0) or (right and q[k][0] == n)):
            continue
        for a, b in ([(back, face)] if simple else [(back, rim), (rim, face)]):
            pts = [a[j], a[k], b[k], b[j]]
            if left or right:
                sh.m.face(pts[:3], material)
                sh.m.face([pts[0], *pts[2:]], material)
            else:
                sh.m.face(pts, material)


def _fieldstones(x, y, z0, z1, lo, hi, row, n, rng):
    """Fill a space between quoins with one stone or two interlocking wedges.

    Neighbours share the same wavy bed. Ease it down to horizontal at
    rectangular quoins and the edges of the cell cut by a window.
    """
    def bed(x, z, k):
        a = min(.029, .21 * max(0, min(z - lo, hi - z)))
        a *= max(0, min(1., (min(x, n - x) - .42) * 2.2))
        return z + a * math.sin(2.4 * x + 3.75 * k)

    bottom = bed(x, z0, row), bed(y, z0, row)
    top = bed(x, z1, row + 1), bed(y, z1, row + 1)
    cuts = [bottom, top]
    if min(t - b for b, t in zip(bottom, top)) > .148 and rng.random() < .44:
        # A long sloping fracture leaves a smaller pinning stone.
        t = rng.uniform(.22, .58)
        cuts.insert(1, (bottom[0] + t * (top[0] - bottom[0]),
                        top[1] - rng.uniform(.22, .64) * (top[1] - bottom[1])))
    for (a, b), (c, d) in zip(cuts, cuts[1:]):
        p = [(x, a + .006), (y, b + .006), (y, d - .006), (x, c - .006)]
        q = []
        for j, (u, v) in enumerate(p):
            # Break off unequal lengths on the two sides of each corner.
            for k, s in ((j - 1, rng.uniform(.025, .32)), ((j + 1) % 4, rng.uniform(.04, .42))):
                dx, dz = p[k][0] - u, p[k][1] - v
                s = min(s, .085 / math.hypot(dx, dz))
                q.append((u + dx * s, v + dz * s))
        yield q


def _beds(style, rubble, lo, hi):
    pitch = .225 if rubble else .26
    if style == "alternating":
        pattern = (.16, .31)
    elif style == "levelling" and rubble:
        pattern = (.225, .225, .07)
    else:
        # Preserve the original multiplication order at clipped cell edges.
        for row in range(math.floor(max(-.05, lo) / pitch), math.ceil(hi / pitch)):
            yield row, max(row * pitch, lo), min((row + 1) * pitch, hi), pitch
        return
    base = sum(pattern)
    for k in range(math.floor(max(-.05, lo) / base), math.ceil(hi / base)):
        z = k * base
        for j, height in enumerate(pattern):
            if z < hi and z + height > lo:
                yield k * len(pattern) + j, max(z, lo), min(z + height, hi), height
            z += height


def _aprons(sh, i):
    """Continue the existing 50 mm stool round a projecting ground bay.
    A zinc fold covers the perimeter joint and kicks out clear of the masonry.
    """
    from .boxes import plan, _out
    for o in sh.open[i]:
        if o.kind != "window" or o.storey != 0 or o.z0 < .25:
            continue
        words = sh.house.words(o.letter)
        box = words.get("box")
        if not box or box.get("form") not in ("slant", "square"):
            continue
        if o.u0 < .20 or o.u1 > sh.n[i] - .20 or any(
                q is not o and q.z1 > o.z0 - .18 and q.z0 < o.z1
                and q.u1 > o.u0 - .4 and q.u0 < o.u1 + .4 for q in sh.open[i]):
            continue
        pts = plan(box["form"], round(o.u1 - o.u0, 3) + .1, float(box.get("d", .7)), True)
        sh.tag("ledge", o.slot(sh.p.id, i))
        # Sweep from the bed joint, up the fascia and onto the weathered top.
        prior = None
        for offset, z, look in ((0, -.080, SHADE), (.010, -.080, SHADE), (.010, -.070, SHADE),
                                (.054, -.082, ZINC), (.054, -.089, ZINC), (.058, -.089, ZINC),
                                (.058, -.003, ZINC), (.012, .004, ZINC), (.012, 0, ZINC)):
            ring = [sh.on(i, o.u0 - .05 + x, y, o.z0 + z) for x, y in _out(pts, offset)]
            if prior:
                for j in range(len(ring) - 1):
                    sh.m.face([prior[j], prior[j + 1], ring[j + 1], ring[j]], look)
            prior = ring


def _dress(sh, i, slot):
    """Relief only on clear intervals of the front. Never span a door or shutter."""
    if sh.role[i] != "front" or sh.p.on or sh.det.get("form", "masonry") != "masonry":
        return
    style = sh.sections.get("wall")
    if style in (None, "-"):
        return
    wall = sh.house.look(sh.p, "wall")
    if wall.startswith(("half_timber", "stone_", "sheet")):
        return
    from .around import section
    m = Mesh(sh.house.slot(slot) * STEP + WHAT["wall"])
    start = max(.26, sh.det.get("plinth_h", 0) + .05, sh.p.base)
    top = min(sh.eaves - .26, sh.floors[1] - .24 if len(sh.p.heights) > 1 else sh.eaves - .26)
    trim = ("sill", "stone cream")
    brick = ("sill", "stone #914b38")
    wood = ("beam", "timber brown")

    def spans(z0, z1):
        gaps = [(x - .08, y + .08) for x, y, low, high in sh.blocked[i]
                if z0 < high + .23 and z1 > low - .05]
        return free(.54, sh.n[i] - .54, gaps)

    if style in ("spandrel", "grid", "boards", "tiles"):
        for o in sh.open[i]:
            if o.kind != "window" or o.storey < 0:
                continue
            if style == "tiles" and o.storey != 1:
                continue
            z0 = max(start, sh.floors[o.storey] + .23)
            z1 = o.z0 - .20
            if z1 - z0 < .25 or z0 > 8:
                continue
            a, b = o.u0, o.u1
            if b - a < .55 or not any(x <= a and y >= b for x, y in spans(z0, z1)):
                continue
            if style in ("spandrel", "grid"):
                w = .095 if style == "spandrel" else .23
                e = .045 if style == "spandrel" else .065
                for x in (a, b - w):
                    m.box(x, x + w, -e, 0, z0, z1, trim, skip="b")
                if style == "spandrel":
                    m.box(a + w, b - w, -.010, 0, z0, z1, ("plinth", "concrete grey"), skip="b")
                else:
                    for z in (z0, z1 - .07):
                        m.box(a + w, b - w, -e, 0, z, z + .07, trim, skip="b")
            elif style == "boards":
                n = max(2, round((b - a) / .16))
                for j in range(n):
                    x = a + j * (b - a) / n
                    m.box(x + .002, x + (b - a) / n - .002, -.023, 0, z0, z1, wood, skip="b")
                    if j:
                        m.box(x - .015, x + .015, -.038, -.023, z0, z1, wood)
            else:
                rows = max(1, round((z1 - z0) / .16))
                n = max(2, round((b - a) / .18))
                for j in range(rows):
                    z = z0 + j * (z1 - z0) / rows
                    t = z + (z1 - z0) / rows
                    for k in range(n):
                        x = a + k * (b - a) / n
                        section(m, x + .002, x + (b - a) / n - .002,
                                [(0, z), (-.043, z), (-.021, t), (0, t)], ("sill", "stone #924738"), skip=(3,))
            section(m, a, b, [(0, z1), (-.078, z1), (-.078, z1 + .006), (0, z1 + .019)], ZINC)
    elif style == "channel" and sh.det.get("ground", "plain") == "plain":
        rows = max(1, round((top - start) / .32))
        for j in range(rows):
            z, t = start + j * (top - start) / rows, start + (j + 1) * (top - start) / rows
            if t - z > .08:
                for a, b in spans(z, t):
                    if b - a > .15:
                        section(m, a, b, [(0, z), (-.025, z + .01), (-.025, t - .01), (0, t)], trim, skip=(3,))
    elif style == "corbel":
        for a, b in spans(top - .15, top):
            if b - a > .20 and top - start > .16:
                section(m, a, b, [(0, top - .15), (-.028, top - .15), (-.028, top - .075),
                        (-.056, top - .075), (-.056, top - .012), (0, top)], brick, skip=(5,))
    sh.m.add(m, sh.on(i, 0, 0, 0), sh.d[i])


def _skirt(m, a, b, z, style):
    from .around import section
    if style == "batter":
        section(m, a, b, [(0, -.02), (-.086, -.02), (-.026, z - .012), (0, z - .012)], BED)
        return .086
    if style == "engineering":
        for j in range(2):
            lo = -.02 if j == 0 else .094
            hi = .09 if j == 0 else z - .012
            n = max(1, round((b - a) / .225))
            for k in range(n):
                x = a + k * (b - a) / n
                m.box(x + .003, x + (b - a) / n - .003, -.035, 0, lo, hi, ("sill", "stone #463d42"), skip="b")
        return .035
    if style == "tile":
        n = max(1, round((b - a) / .15))
        for k in range(n):
            x = a + k * (b - a) / n
            section(m, x + .002, x + (b - a) / n - .002, [(0, -.02), (-.022, -.02),
                    (-.022, .13), (-.030, .14), (-.030, .15), (-.025, .16), (0, z - .012)],
                    ("sill", "stone #856150"), skip=(6,))
        return .022
    m.box(a, b, -.026, 0, -.02, z - .012, ("sill", "stone dark"), skip="bdu")
    return .026


def _stone(sh, i, poly, holes, breaks, looks, rng, slot):
    n = sh.n[i]
    palettes = {}
    # Lift the same beds at both faces of a corner, even if window heights differ.
    for cell in cells(poly, holes, breaks):
        lo, hi = min(z for x, z in cell), max(z for x, z in cell)
        limit = sh.p.base + (7.5 if sh.role[i] == "front" else 3.25)
        if sh.sections and sh.eaves - sh.p.base > 8 and lo >= limit:
            continue
        what, look = looks((lo + hi) / 2)
        word = sh.house.look(sh.p, look[0])
        if not word.startswith("stone_"):
            continue
        rubble = word.startswith("stone_rubble")
        if word not in palettes:
            palettes[word] = _tones(word, False)
        tones = palettes[word]
        bed = .035 if what == "plinth" and sh.det.get("plinth") == "proud" else 0
        if bed:
            hi -= .03
        sh.tag(what, slot)
        style = sh.sections.get("courses")
        for row, z0, z1, height in _beds(style, rubble, lo, hi):
            if z1 - z0 < .025:
                continue
            band = clip(clip(cell, 1, z0, False), 1, z1, True)
            if len(band) < 3:
                continue
            a, b = min(x for x, z in band), max(x for x, z in band)
            corners = [x == limit and sh.goes_on(i, end) and sh.turn(i, end) > .3
                       for end, x, limit in ((False, a, 0), (True, b, n))]
            # Use rectangular corner blocks only at a plumb end.
            l = corners[0] and sum(x == 0 for x, z in band) >= 2
            r = corners[1] and sum(x == n for x, z in band) >= 2
            u, v = a, b
            if l:
                u = min(b, a + (.42 if row % 2 else .22))
            if r:
                v = max(a, b - (.22 if row % 2 else .42))
            spans = []
            if v - u < .09:
                spans.append((a, b, l, r))
            else:
                if l:
                    spans.append((a, u, True, False))
                while v - u > .60:
                    w = rng.uniform(.19, .45) if rubble else rng.uniform(.39, .50)
                    spans.append((u, u + w, False, False))
                    u += w
                spans.append((u, v, False, False))
                if r:
                    spans.append((v, b, False, True))
            for x0, x1, L, R in spans:
                if x1 - x0 < .035:
                    continue
                broken = rubble and style != "rock" and not (L or R) and height != .07
                if broken:
                    shapes = _fieldstones(x0 + .005, x1 - .005, z0, z1, lo, hi, row, n, rng)
                else:
                    x, y = x0 if L else x0 + .0035, x1 if R else x1 - .0035
                    h, t = z0 + .0035, z1 - .0035
                    shapes = [[(x, h), (y, h), (y, t), (x, t)]]
                for q in shapes:
                    # Clip along a sloping verge. Using the cell's box alone leaves teeth in the sky.
                    for (ax, az), (bx, bz) in zip(band, band[1:] + band[:1]):
                        if ax == bx or az == bz or not q:
                            continue
                        k = (bx - ax) / (bz - az)
                        q = [(u + k * (z - az), z) for u, z in
                             clip([(u - k * (z - az), z) for u, z in q], 0, ax, bz > az)]
                    if len(q) < 3 or abs(sum(x * q[j - 1][1] - z * q[j - 1][0] for j, (x, z) in enumerate(q))) < .00015:
                        continue
                    e = .019 if L or R else rng.uniform(.010, .025) if broken else rng.uniform(.009, .013)
                    material = rng.choice(tones if broken else tones[1:5])
                    if L or R:
                        material = _corner(sh, i, R, row, tones[1:5])
                    if style == "rock" and not (L or R) and len(q) == 4 and z1 - z0 > .13 and x1 - x0 > .13:
                        _block(sh, i, q, bed + e, material, .003, bed)
                        # A drafted border left around the rough boss.
                        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                        inset = [(x + (cx - x) * .07 / (x1 - x0), z + (cz - z) * .07 / (z1 - z0)) for x, z in q]
                        _block(sh, i, inset, bed + e + .009, material, .004, bed + e, fracture=rng)
                        continue
                    _block(sh, i, q, bed + e, material,
                           rng.uniform(.002, .005) if broken else .003, bed, L, R, rng if broken else None)


def _brick(sh, i, slot, holes, rng, looks, age):
    n, m = sh.n[i], sh.m
    # A sealant strip on long elevations. Keep the entire joint clear of jambs.
    clear = free(.5, n - .5, [(a - .18, b + .18) for a, b, *_ in sh.blocked[i]])
    seam = None
    if n > 8 and clear:
        a, b = max(clear, key=lambda span: span[1] - span[0])
        seam = (a + b) / 2
    patch = rng.choice(clear) if clear and age >= 1 else None
    repair = rng.randint(8, 24)
    palettes = {}
    vented = False
    height = min(sh.eaves, sh.p.base + 7.5) if sh.sections and sh.eaves - sh.p.base > 8 else sh.eaves
    for row in range(math.floor(height / COURSE)):
        mid = (row + .5) * COURSE
        what, look = looks(mid)
        word = sh.house.look(sh.p, look[0])
        if not word.startswith("brick"):
            continue
        if word not in palettes:
            palettes[word] = _tones(word, True)
        tones = palettes[word]
        za, zb = mid - .026, mid + .026
        blocked = [(a, b) for a, b, z0, z1 in holes if z1 > za and z0 < zb]
        bed = .035 if what == "plinth" and sh.det.get("plinth") == "proud" else 0.
        sh.tag(what, slot)
        for end in (False, True):
            if not sh.goes_on(i, end) or sh.turn(i, end) < .3:
                continue
            w = PITCH * (.5 if (row + end) % 2 else 1.) - .005
            a, b = (n - w, n) if end else (0., w)
            if n < .5 or any(x < b and y > a for x, y in blocked):
                continue
            _block(sh, i, [(a, za), (b, za), (b, zb), (a, zb)], bed + .006,
                   _corner(sh, i, end, row, tones if age else tones[1:5]), .0016, bed, not end, end)
        if patch and not bed and repair <= row < repair + age + 1:
            a, b = patch
            u = (a + b) / 2 - .5 * PITCH * (1 + row % 2)
            for x in (u, u + PITCH):
                if a < x and x + PITCH < b:
                    _block(sh, i, [(x, za), (x + .21, za), (x + .21, zb), (x, zb)],
                           rng.uniform(.004, .008), rng.choice(tones[3:]), .001, bed=0)
        if seam is not None and not bed:
            sh.strip(i, mid - COURSE / 2, mid + COURSE / 2, .003, ("sill", "stone #504740"),
                     [(0, seam - .006), (seam + .006, n)], least=.01)
        # A tie disappears in the two bed joints. Leave its drip in the cavity.
        if row % 7 == 4 and (not sh.sections or mid < 3):
            for a, b in free(.15, n - .15, blocked):
                x = a + (.45 if row % 2 else .07)
                while x < b:
                    z = mid + COURSE / 2
                    m.tube([sh.on(i, x, y, z - dz) for y, dz in
                            ((.045, 0), (.135, 0), (.15, .012), (.165, 0), (.25, 0))], .002, ZINC, n=4)
                    x += .9
        if not vented and row >= 4 and mid < .85 and not bed:
            vented = True
            for a, b in free(.36, n - .36, [(x - .1, y + .1) for x, y, z, t in sh.blocked[i] if z < zb and t > za]):
                if b - a < .55:
                    continue
                x = a + .17
                if seam and x - .03 < seam < x + .24:
                    continue
                sh.tag("vent", slot)
                m1 = Mesh(m.tag)
                m1.box(x, x + .21, -bed - .004, -bed, za, zb, SHADE, skip="b")
                for z in (za, mid - .004, zb - .008):
                    m1.box(x, x + .21, -bed - .014, -bed - .004, z, z + .008, tones[2])
                for j in range(10):
                    u = x + j * .022
                    m1.box(u, u + .012, -bed - .014, -bed - .004, za + .008, zb - .008, tones[2])
                m.add(m1, sh.on(i, 0, 0, 0), sh.d[i])


def facing(sh, i, polys, holes, looks, breaks):
    slot = f"{sh.p.id}/{i}"
    rng = random.Random(sh.house.number(slot + "/stone"))
    age = wear(sh.b)
    words = tuple(sh.house.look(sh.p, k) for k in ("wall", "ground", "base", "gable"))
    if any(w.startswith("stone_") for w in words):
        for poly in polys:
            _stone(sh, i, poly, holes, breaks, looks, rng, slot)
    if any(w.startswith("brick") for w in words):
        _brick(sh, i, slot, holes, rng, looks, age)
    if sh.sections:
        if not sh.p.on and sh.role[i] == "front" and not sh.layout and "growth" not in sh.b.more:
            _aprons(sh, i)
        _dress(sh, i, slot)
    if not sh.p.on:
        _foot(sh, i, slot, rng, age, looks)


def _earlier_strips(sh, i):
    """At an inside corner of two wings, the first wing owns the paving square."""
    x0, y0 = sh.edges[i][0]
    dx, dy = sh.d[i]
    for part in sh.b.parts:
        if part is sh.p:
            break
        if part.on:
            continue
        points = [((x - x0) * dx + (y - y0) * dy, (y - y0) * dx - (x - x0) * dy) for x, y in part.outline]
        # Include the 310 mm strip outside the other wall. Ignore a flush
        # continuation where the paving just runs on in the same direction.
        if min(y for x, y in points) >= -1e-6:
            continue
        near = clip(clip(points, 1, -.62, False), 1, .31, True)
        if near:
            yield min(x for x, y in near) - .312, max(x for x, y in near) + .312


def _foot(sh, i, slot, rng, age, looks):
    """Stop the splash strip at doors, projecting bays, covered walls and returns."""
    n = sh.n[i]
    skirt = float(sh.det.get("plinth_h", 0))
    raised = sh.det.get("plinth") == "proud" and skirt > .05
    z = min(skirt, sh.eaves - .3) if raised else .18
    gap = [(a - .04, b + .04) for a, b, low, high in sh.blocked[i] if low < z and high > 0]
    for q in sh.open[i]:
        if q.storey == 0 and (q.kind in ("door", "gate", "shop", "open") or sh.house.words(q.letter).get("box")):
            gap.append((q.u0 - .28, q.u1 + .28))
    m = Mesh(sh.house.slot(slot) * STEP + WHAT["plinth"])
    soft = sh.b.plot.get("front", 0) and sh.role[i] != "front"
    facing_word = sh.house.look(sh.p, looks(z + .06)[1][0])
    render = facing_word.startswith(("render", "limewash"))
    earlier = list(_earlier_strips(sh, i))
    for a, b in free(0, n, gap):
        if b - a < .15:
            continue
        def tag(what):
            m.tag = sh.house.slot(slot) * STEP + WHAT[what]
        tag("plinth")
        edge = .035 if raised else .026
        if not raised:
            edge = _skirt(m, a, b, z, sh.sections.get("foot"))
        if render:
            sh.tag("plinth", slot)
            sh.sweep(i, [(0, z - .008), (.043, z - .008), (.043, z), (.014, z + .018), (0, z + .018)], ZINC, a, b)
        elif not raised:
            sh.tag("plinth", slot)
            sh.sweep(i, [(0, z - .012), (.033, z - .012), (.033, z - .005), (0, z + .004)], BED, a, b)
        tag("path")
        # Leave room for the strip coming the other way in an inside corner.
        if sh.turn(i, False) < -.1:
            a = max(a, .34)
        if sh.turn(i, True) < -.1:
            b = min(b, n - .34)
        for start, end in free(a, b, earlier):
            _paving(m, start, end, soft, edge, rng, 0 if edge == .086 or sh.sections and sh.role[i] != "front" else age, z, bool(sh.sections))
    sh.m.add(m, sh.on(i, 0, 0, 0), sh.d[i])
    if age >= 2 and render:
        _cracks(sh, i, slot, rng, holes=sh.open[i])


def _paving(m, a, b, soft, edge, rng, age, z, limited=False):
    if b - a < .14:
        return
    slot = (m.tag // STEP) * STEP
    m.tag = slot + WHAT["path"]
    if soft:
        m.box(a, b, -.29, -.022, -.04, .011, BED, skip="d")
        m.box(a, b, -.31, -.29, -.04, .035, ("sill", "stone grey"), skip="d")
        # Irregular chips partly buried in the fines. One crown per chip.
        size = .041
        for j in range(2 if limited else 6):
            for k in range(min(250, int((b - a) / size))):
                x = a + (k + .5) * size + rng.uniform(-.003, .003)
                y = -.267 + j * size + rng.uniform(-.003, .003)
                r = rng.uniform(.011, .019)
                phase = rng.random() * math.pi
                peak = (x + .2 * r, y - .3 * r, .011 + rng.uniform(.45, .85) * r)
                tone = ("sill", rng.choice(("stone grey", "stone dark", "stone #a79e8c", "stone #82796d")))
                rim = [(x + r * math.cos(phase + k * math.tau / 5),
                        y + r * math.sin(phase + k * math.tau / 5), .010) for k in range(5)]
                for t in range(5):
                    m.face([rim[t - 1], rim[t], peak], tone)
    else:
        count = max(1, round((b - a) / .46))
        width = (b - a) / count
        for k in range(count):
            x = a + k * width
            m.box(x + .003, x + width - .003, -.30, -edge, -.04, .026 + age * rng.uniform(-.001, .001),
                  ("sill", "stone #908c82"), skip="d")
    if not age:
        return
    m.tag = slot + WHAT["plinth"]
    # Damp gathers along the joint. Break the top line, then scatter
    # much smaller splashes further up the wall.
    def dirt():
        return ("sill", rng.choice(("stone #60594e", "stone #575247", "stone #645d50")))
    count = min(28 if limited else 110, int((b - a) * age * 10))
    for k in range(count):
        x = a + (k + .5) * (b - a) / count
        w = min(rng.uniform(.008, .030), (b - a) * .49 / count)
        h = rng.uniform(.006, .027)
        m.slab([(x - w, .012), (x + w, .012), (x + w * .6, .029 + h * .6), (x - w * .35, .029 + h)],
               -edge - .0008, -edge, dirt())
        for j in range(3):
            u = x + rng.uniform(-.008, .008)
            t = rng.uniform(.0015, .006)
            high = .04 + rng.random() ** 2 * min(.105, z * .55)
            m.slab([(u - t, high), (u, high - t), (u + t, high), (u + t / 2, high + t * 1.5)],
                   -edge - .0012, -edge, dirt())
    m.tag = slot + WHAT["plants"]
    for _ in range(min(16, math.ceil((b - a) * age * .95))):
        x = rng.uniform(a + .04, b - .04)
        for k in range(3 + 2 * age):
            t = rng.uniform(-.039, .039)
            h = .031 + rng.uniform(.012, .038 * age)
            p = (x, -edge - .002, .012)
            q = (x + t, -edge - rng.uniform(.008, .04), h)
            r = (x + t * .45, q[1] + .006, h * .7)
            leaf = ("plant", "leaf")
            for s in (-1, 1):
                v = (r[0] + s * .006, r[1] + .003, r[2])
                for tri in ([p, v, r], [r, v, q]):
                    m.face(tri, leaf)
                    m.face(tri[::-1], leaf)


def _cracks(sh, i, slot, rng, holes):
    sh.tag("wall", slot)
    for q in holes:
        if q.kind != "window" or rng.random() < .43:
            continue
        side = rng.choice((-1, 1))
        x = q.u1 if side > 0 else q.u0
        z = q.z0
        for k in range(7):
            u, v = x + side * rng.uniform(-.006, .036), z - rng.uniform(.019, .042)
            if not .01 < u < sh.n[i] - .01 or v < .24 or any(t.u0 < u < t.u1 and t.z0 < v < t.z1 for t in holes):
                break
            w = .00045 * (7 - k)
            sh.m.face([sh.on(i, a, -.001, b) for a, b in ((x, z), (u, v), (u + .8 * w, v), (x + w, z))],
                      ("sill", "stone #564e42"))
            x, z = u, v
