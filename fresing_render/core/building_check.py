"""What is wrong with a building, in plain sentences (task 1018a). Pure Python; it never raises, whatever it is given.

    for f in check(b): print(f.text)            [] = the building can be built
    check(b, neighbours=[outline, …])           with what stands around it, in the building's own frame

A **Fault** has a ``code`` (for tests and for the words of a panel), ``grave`` (True = it cannot be built or drawn like
this; False = it can, but it is odd), ``where`` (the slot of a window, wall or part, "" = the whole building) and ``text``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import building as B
from . import building_gen as G
from . import building_kinds as K
from . import building_shape as S
from . import building_styles as ST
from .building_styles import layout as LAY

MOST = 60                      # sentences; what is broken in a hundred places is said once with its number
AREA_MOST = 40000.0            # m² of one part


@dataclass
class Fault:
    code: str
    grave: bool
    where: str
    text: str


class _List(list):
    def say(self, code: str, where: str, text: str, grave: bool = True) -> None:
        if len(self) < MOST:
            self.append(Fault(code, grave, where, text))


def check(b, neighbours=()) -> list:
    out = _List()
    if isinstance(b, dict):
        try:
            b = B.from_data(b)
        except B.BuildingError as e:
            out.say("read", "", str(e))
            return out
    if not isinstance(b, B.Building):
        out.say("read", "", "This is no building.")
        return out
    if not _sound(out, b):
        return out
    for step in (_known, _parts, _fronts, _ways_in, _stair, _light, _roofs):
        try:
            step(out, b)
        except Exception as e:                           # noqa: BLE001 - a wrong building is an answer, never a stop
            out.say("broken", "", f"The building cannot be worked out ({type(e).__name__}: {e}).")
    if neighbours:
        try:
            _around(out, b, neighbours)
        except Exception as e:                           # noqa: BLE001
            out.say("broken", "", f"What stands around the building cannot be worked out ({type(e).__name__}: {e}).")
    return out


def _name(p) -> str:
    return "The building" if p.id == "main" else f"The part {p.id.replace('_', ' ')!r}"


def _in(p) -> str:
    return "" if p.id == "main" else f"{p.id.replace('_', ' ').capitalize()}, "


# ----------------------------------------------------------------------------------------------------------------------
# can it be read at all: numbers, lists, outlines
# ----------------------------------------------------------------------------------------------------------------------

def _fine(v, lo: float, hi: float) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo - 1e-9 <= v <= hi + 1e-9


def _sound(out, b) -> bool:
    """False: what follows would only be nonsense."""
    try:
        return _numbers(out, b) and ("layout" not in b.details or _layouts(out, b))
    except Exception as e:                               # noqa: BLE001
        out.say("read", "", f"The building holds something that cannot be read ({type(e).__name__}: {e}).")
        return False


def _numbers(out, b) -> bool:
    def num(v, what, lo, hi, where=""):
        if not _fine(v, lo, hi):
            out.say("number", where, f"{what} is {v if not isinstance(v, float) else round(v, 3)} – it goes from {lo:g} to {hi:g}.")
            return False
        return True
    ok = num(b.wall, "The walls' thickness", 0.02, 2.0)
    ok &= len(b.at) == 2 and all(num(v, "The building's place", -1e8, 1e8) for v in b.at)
    ok &= num(b.turn, "The building's turn", -3600, 3600) & num(b.level, "The ground's height", -1e4, 1e4)
    if not b.parts:
        out.say("parts", "", "The building has no parts.")
        return False
    for ch, o in b.openings.items():
        for k, lo, hi in (("w", 0.2, 30), ("h", 0.2, 30), ("sill", 0.0, 30), ("share", 0.0, 1.0)):
            ok &= num(getattr(o, k), f"Opening {ch!r}, {k}", lo, hi)
        if o.kind not in B.OPENINGS:
            out.say("opening", "", f"Opening {ch!r} is a {o.kind!r} – there are {', '.join(B.OPENINGS)}.")
            ok = False
    ids = [p.id for p in b.parts]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        out.say("parts", i, f"Two parts are called {i!r}.")
        ok = False
    for p in b.parts:
        me = _name(p)
        if not p.heights or len(p.heights) > B.STOREYS_MOST:
            out.say("storeys", p.id, f"{me} has {len(p.heights)} storeys – 1 to {B.STOREYS_MOST} are possible.")
            ok = False
            continue
        for st, h in enumerate(p.heights):
            if not num(h, f"{_in(p)}{G.storey_name(st)}: the height", 1.8, 40.0, p.id):
                ok = False
                break
        ok &= num(p.base, f"{me}: the floor above the ground", -1.0, 400.0, p.id) & num(p.knee, f"{me}: the wall under the eaves", 0.0, 6.0, p.id) \
            & num(p.taper, f"{me}: the size at the top", 0.3, 1.5, p.id)
        r = p.roof
        if r.type not in B.ROOFS:
            out.say("roof", p.id, f"{me} has a {r.type!r} roof – there are {', '.join(B.ROOFS)}.")
            ok = False
        elif r.type != "flat":
            ok &= num(r.pitch, f"{me}: the roof's slope", 1.0, 85.0, p.id)
        for k, hi in (("overhang", 3.0), ("verge", 3.0), ("parapet", 6.0), ("cut", 40.0), ("pitch2", 85.0), ("cap", 60.0)):
            ok &= num(getattr(r, k), f"{me}, roof, {k}", 0.0, hi, p.id)
        if p.body not in B.BODIES:
            out.say("parts", p.id, f"{me} is a {p.body!r} – there are {', '.join(B.BODIES)}.")
            ok = False
        ok &= _ground(out, p, me)
    return bool(ok)


def _ground(out, p, me: str) -> bool:
    for r in B.rings(p):
        if len(r) < 3 or not all(len(q) == 2 and all(_fine(v, -1e6, 1e6) for v in q) for q in r):
            out.say("outline", p.id, f"{me}: an outline of {len(r)} corners cannot be read.")
            return False
    if len(p.outline) + sum(map(len, p.yards)) > 400:
        out.say("outline", p.id, f"{me}: the outline has too many corners.")
        return False
    if any(S.length(e) < 0.005 for e in B.wall_edges(p)):
        out.say("outline", p.id, f"{me}: two corners of the outline lie on each other.")
        return False
    a = abs(S.area(p.outline))
    if a < 0.5 or a > AREA_MOST:
        out.say("outline", p.id, f"{me} covers {a:.0f} m² – 1 to {AREA_MOST:.0f} m² are possible.")
        return False
    if any(S.self_crossing(r) for r in B.rings(p)):
        out.say("outline", p.id, f"{me}: the outline crosses itself.")
        return False
    if S.area(p.outline) < 0 or any(S.area(y) > 0 for y in p.yards):
        out.say("outline", p.id, f"{me}: the outline runs the wrong way round (outside counter-clockwise, yards clockwise).")
        return False
    for y in p.yards:
        if not all(S.inside(q, p.outline) for q in y) or any(S.inside(q, y) for q in p.outline) or \
                any(S.cross(*e, *f) for e in S.edges(y) for f in S.edges(p.outline)):
            out.say("outline", p.id, f"{me}: a yard reaches outside.")
            return False
    for i, y in enumerate(p.yards):
        if any(S.overlap(S.ccw(y), S.ccw(z)) for z in p.yards[:i]):
            out.say("outline", p.id, f"{me}: two yards lie on each other.")
            return False
    if p.walls and len(p.walls) != len(B.wall_edges(p)):
        out.say("walls", p.id, f"{me} has {len(B.wall_edges(p))} walls, and {len(p.walls)} fronts are described.")
        return False
    return True


# ----------------------------------------------------------------------------------------------------------------------
# kind, style, looks
# ----------------------------------------------------------------------------------------------------------------------

def _known(out, b) -> None:
    if ST.raw(b.style) is None:
        out.say("style", "", f"The style {b.style!r} is not there – the plain one is used.", False)
    try:
        K.like(b.kind, b.style if ST.raw(b.style) else "")
    except KeyError as e:
        out.say("kind", "", e.args[0])
    if b.care not in B.CARE:
        out.say("care", "", f"The care is {b.care!r} – there are {', '.join(B.CARE)}.", False)
    for owner, looks in [("", b.looks), *[(p.id, p.looks) for p in b.parts]]:
        for slot, look in looks.items():
            bad = ST.look_problem(slot, look)
            if bad:
                out.say("look", owner, bad, False)


# ----------------------------------------------------------------------------------------------------------------------
# the parts
# ----------------------------------------------------------------------------------------------------------------------

def _spec(b) -> dict:
    return K.spec(b.kind, *ST._style_of(b))


def _layouts(out, b):
    layouts = b.details["layout"]
    fronts = b.details.get("layout_front", {})
    if not isinstance(layouts, dict) or not isinstance(fronts, dict):
        out.say("layout", "", "The layouts need part names.")
        return False
    for pid, data in layouts.items():
        p = B.part(b, pid)
        i = fronts.get(pid, 0)
        if p is None or type(i) is not int or not 0 <= i < len(p.walls):
            out.say("layout", pid, f"{pid}: the layout has no such front.")
            return False
        problems = LAY.problems(data, set(b.openings))
        if problems:
            for problem in problems:
                out.say("layout", pid, problem)
            return False
        rows = p.walls[i].rows
        for r in data.get("cladding", ()):
            if not LAY.exposed(p, r["wall"]):
                out.say("cladding", pid, "That cladding needs an exposed wall.")
        if "axes" in data and not LAY.grid(p, data["axes"]):
            out.say("axes", pid, "The posts would stand outside the roof or in each other.")
        if "bays" in data and any(len(row) != len(data["bays"]) for row in rows):
            out.say("bays", pid, "The row has a different number of bays from the front.")
        for r in data.get("runs", ()):
            st = r["storey"]
            if st >= len(rows) or r not in LAY.runs(data, st, rows[st]):
                out.say("run", pid, f'The {r["kind"]} no longer fits those bays.')
        for r in data.get("thresholds", ()):
            if not any(o.storey == 0 and o.bay == r["bay"] and o.kind in ("gate", "door") for o in B.openings(b, p, i)):
                out.say("threshold", pid, "The threshold has no gate or door.")
        for r in data.get("steps", ()):
            door = next((o for o in B.openings(b, p, i) if o.storey == r["storey"] and o.bay == r["bay"]), None)
            if not door or door.kind != "door" or door.u1 - door.u0 > r.get("w", 1.4) + .001:
                out.say("steps", pid, "The landing needs a door that fits its width.")
        if "angles" in data:
            for r in data["angles"]:
                st, ch = r["storey"], r["put"]
                cuts = LAY.angle_pieces(p, r["angle"], st, b.openings[ch].w) if st < len(p.heights) else []
                if p.body != "round" or not cuts or any(st >= len(p.walls[j].rows) or p.walls[j].rows[st] != ch for j, _, _ in cuts):
                    out.say("angle", pid, "The opening no longer fits the chosen angle.")
        if "profile" in data:
            prev, scale = p, 1
            for st, ratio in enumerate(data["profile"]):
                part = B.part(b, f"{pid}_stage{st}") if st else p
                if not part or part.body != "round" or abs(part.taper - ratio / scale) > .001 or st and part.on != prev.id:
                    out.say("profile", pid, "The shell no longer follows its taper.")
                    break
                prev, scale = part, ratio
    return True


def _stage(b, p, q):
    if not q or p.body != "round" or q.body != "round" or "_stage" not in p.id:
        return False
    root, _, st = p.id.rpartition("_stage")
    base = B.part(b, root)
    return base and st.isdigit() and int(st) < len(LAY.of(b, base).get("profile", ()))


def _parts(out, b) -> None:
    for i, p in enumerate(b.parts):
        thin = S.narrowest(p.outline, p.yards)
        thickness = max([b.wall, *(level.get("wall", b.wall) for level in LAY.of(b, p).get("levels", ())[:len(p.heights)])])
        if p.body == "walls" and not p.on and thin < 2 * thickness + 1.0:
            out.say("thin", p.id, f"{_name(p)} is {thin:.1f} m wide at its thinnest – nobody can stand between its walls.")
        for q in b.parts[:i]:
            if bool(q.on) == bool(p.on) and q.on == p.on and S.overlap(p.outline, q.outline, 0.08) and not (p.yards or q.yards):
                out.say("overlap", p.id, f"{_name(p)} and {_name(q).lower()} stand in each other.")
        if not p.on:
            if p.base > 2.5:
                out.say("floats", p.id, f"{_name(p)}: the ground floor is {p.base:.1f} m above the ground.", p.base > 4)
            continue
        q = B.part(b, p.on)
        if _stage(b, p, q):
            rim = B.rings_at(q, B.eaves(q))[0]
            if abs(p.base-B.eaves(q)) > .002 or len(rim) != len(p.outline) or any(
                    math.dist(a, c) > .002 for a, c in zip(rim, p.outline)):
                out.say("profile", p.id, "The two sections of the shell no longer meet.")
            continue
        if q is None or q is p or q.on:
            out.say("on", p.id, f"{_name(p)} stands on {p.on!r}, and there is no such part.")
            continue
        if not all(S.inside_shape(c, q.outline, q.yards) or S.to_ring(c, q.outline) < 0.05 for c in p.outline):
            out.say("on", p.id, f"{_name(p)} reaches past the part it stands on.")
        high = B.eaves(q)
        if p.base > high + 0.05 or p.base < high - 3.0:
            out.say("on", p.id, f"{_name(p)} starts {p.base:.1f} m above the ground – the part under it ends at {high:.1f} m.")


# ----------------------------------------------------------------------------------------------------------------------
# the fronts
# ----------------------------------------------------------------------------------------------------------------------

def _fronts(out, b) -> None:
    unknown: set = set()
    for p in b.parts:
        es = B.wall_edges(p)
        faces = None
        for i, w in enumerate(p.walls):
            name = f"{_in(p)}{G.wall_name(p, i)}"
            name = name[:1].upper() + name[1:]
            me = f"{p.id}/{i}"
            if w.role not in B.ROLES:
                out.say("walls", me, f"{name}: the wall is a {w.role!r} – there are {', '.join(B.ROLES)}.")
            if not _fine(w.margin, 0, 20):
                out.say("walls", me, f"{name}: the wall before the first bay is {w.margin} m.")
                continue
            if w.rows and len(w.rows) != len(p.heights):
                out.say("rows", me, f"{name}: {len(w.rows)} storeys are drawn, the building has {len(p.heights)}.")
            for ch in {c for r in [*w.rows, w.gable] for c in r}:
                if ch != B.BLANK and ch not in b.openings and ch not in unknown:
                    unknown.add(ch)
                    out.say("letter", me, f"{name}: nothing says what {ch!r} is.")
            if p.body == "posts" and any(set(r) - {B.BLANK} for r in w.rows):
                out.say("walls", me, f"{name}: there is no wall to put a window in.")
                continue
            placed = B.openings(b, p, i)
            if not placed:
                continue
            _wall(out, b, p, i, name, S.length(es[i]), placed)
            if any(o.storey < 0 for o in placed):
                faces = B.roof_faces(p) if faces is None else faces
                if faces is not None and not G.gable_holds(b, p, i, faces):
                    out.say("gable", f"{me}/g/0", f"{name}: the window in the gable does not fit under the roof.")


def _wall(out, b, p, i, name, long, placed) -> None:
    floors = B.floors(p)
    covered = B.covers(b, p, i)
    said: dict = {}

    def once(code, o, text, grave=True):
        """The same trouble on many storeys is one sentence."""
        if code in said:
            said[code] += 1
            return
        said[code] = 1
        out.say(code, o.slot(p.id, i), f"{name}, {'gable' if o.storey < 0 else G.storey_name(o.storey)}, bay {o.bay + 1}: {text}", grave)
    if p.walls[i].role == "party":
        once("party", placed[0], "a window or door in a wall shared with the neighbour.")
    if p.walls[i].role == "joint":
        once("covered", placed[0], "a window or door in a wall inside the building.")
    layout = LAY.of(b, p) if i == LAY.main(b, p) else {}
    before = None
    for o in placed:
        n = long * B.shrink(p, o.z0)
        if o.u0 < -1e-3 or o.u1 > n + 1e-3:
            once("wide", o, f"the {o.kind} is wider than the wall.")
        if before is not None and before.storey == o.storey and o.u0 < before.u1 - 1e-3:
            once("wide", o, f"the {o.kind} runs into the one beside it.")
        if before and layout and before.storey == o.storey and o.storey >= 0 and p.body == "walls" and \
                o.u0 - before.u1 < layout.get("pier", G.PIER) - .001:
            once("pier", o, "there is too little wall between these openings.")
        before = o
        if o.storey >= 0:
            if o.z1 > floors[o.storey + 1] - 0.02:
                once("high", o, f"the {o.kind} is higher than its storey ({o.z1 - floors[o.storey]:.1f} of {p.heights[o.storey]:.1f} m).")
            if o.storey > 0 and o.kind in ("door", "gate") and not LAY.step(layout, o.storey, o.bay):
                once("air", o, f"a {o.kind} opens into the air.")
        for u0, u1, z0, z1 in covered:
            if o.u1 > u0 + 0.02 and o.u0 < u1 - 0.02 and o.z1 > z0 and o.z0 < z1 - 0.02:
                once("covered", o, f"another part of the building stands in front of the {o.kind}.")


def _ways_in(out, b) -> None:
    if "layout" in b.details and not K.needs_entry(b):
        return
    doors = blocked = closed = 0
    yard = gate = False
    for p in b.parts:
        if p.on or p.body == "posts":
            continue
        es = B.wall_edges(p)
        for i, w in enumerate(p.walls):
            steps = LAY.of(b, p).get("steps") if "layout" in b.details and i == LAY.main(b, p) else None
            if not w.rows or not (set(w.rows[0]) - {B.BLANK} or steps):
                continue
            for o in B.openings(b, p, i):
                reached = steps and o.kind == "door" and LAY.step(LAY.of(b, p), o.storey, o.bay)
                if (o.storey and not reached) or o.kind not in B.WAYS_IN:
                    continue
                if o.kind == "shop" and b.openings[o.letter].sill > 0.25:
                    continue
                # The jambs of a curved hatch can lie on different panels.
                width = o.u1 - o.u0
                if p.body == "round" and any(r["put"] == o.letter and r["storey"] == o.storey
                                              for r in LAY.of(b, p).get("angles", ())):
                    width = b.openings[o.letter].w
                if o.kind == "open" and b.openings[o.letter].sill > 0.4 or width < 0.5 or o.z1 - o.z0 < 1.6 and o.kind == "door" \
                        and p.body == "walls":
                    continue
                if w.role in ("party", "joint"):
                    closed += 1
                    continue
                if w.role == "yard":
                    yard = True
                    continue
                e = es[i]
                (dx, dy), (nx, ny), u = S.direction(e), S.outward(e), (o.u0 + o.u1) / 2
                q = (e[0][0] + dx * u + nx * 0.9, e[0][1] + dy * u + ny * 0.9)
                if any(S.inside(q, x.outline) for x in b.parts if x is not p and not x.on and x.body != "posts"):
                    blocked += 1
                    continue
                doors += 1
                gate |= o.kind == "gate"
                if b.openings[o.letter].sill > 0.4:
                    out.say("door", o.slot(p.id, i), f"The {o.kind} starts {b.openings[o.letter].sill:.1f} m above the floor.")
    if doors:
        return
    if yard:
        out.say("door", "", "The only doors are in the yard, and nothing leads into it.")
    elif blocked:
        out.say("door", "", "Something stands right in front of every door.")
    elif closed:
        out.say("door", "", "Every door is in a wall that has something behind it.")
    else:
        out.say("door", "", "There is no door that can be reached from outside.", b.kind != "silo")


# ----------------------------------------------------------------------------------------------------------------------
# inside
# ----------------------------------------------------------------------------------------------------------------------

def _stair(out, b) -> None:
    need = _spec(b).get("stair", "home")
    p = b.parts[0]
    if need == "none" or len(p.heights) < 2 or p.body == "posts":
        return
    common = need == "common"
    wide, long, straight = K.stair(max(p.heights[:-1]), common)
    inner = S.narrowest(p.outline, p.yards) - 2 * b.wall
    box = (abs(S.area(p.outline)) - sum(abs(S.area(y)) for y in p.yards)) / max(0.1, inner + 2 * b.wall) - 2 * b.wall
    one = 1.2 if common else 0.85
    fits = [(inner, box)]
    if not p.yards and 4 < len(p.outline) <= 20 and S.orthogonal(p.outline):    # it may stand in the wide leg of an L
        fits += [tuple(sorted((r[2] - r[0] - 2 * b.wall, r[3] - r[1] - 2 * b.wall))) for r in S.rectangles(p.outline)]
    if not any(i >= wide and x >= long or i >= one and x >= straight and not common for i, x in fits):
        out.say("stair", p.id, f"There is no room for a stair: it takes {wide:.1f} × {long:.1f} m, and there are {inner:.1f} × {box:.1f} m.")
    elif not common and len(p.heights) > 6:
        out.say("stair", p.id, f"{len(p.heights)} storeys with the stair of one house: from the seventh on a common stair and a lift "
                "are needed (the kind \"flats\" has them).", False)


def _light(out, b) -> None:
    far = _spec(b).get("light", 0)
    if not far:
        return
    for p in b.parts:
        if p.body != "walls" or p.on or p.id.split("_")[0] in ("garage", "stairs", "barn", "annex"):
            continue
        es = B.wall_edges(p)
        lit: list = [[] for _ in p.heights]
        for i in range(len(p.walls)):
            for o in B.openings(b, p, i):
                if o.storey >= 0 and o.kind in B.LIGHT:
                    lit[o.storey].append(i)
                elif o.storey == 0 and ST.piece(b, o.letter).get("panel") in ("glazed", "half_glazed", "sunburst"):
                    lit[0].append(i)
        x0, y0, x1, y1 = S.bbox(p.outline)
        step = max(1.0, math.sqrt((x1 - x0) * (y1 - y0) / 120))
        pts = [(x0 + step * (a + 0.5), y0 + step * (c + 0.5)) for a in range(int((x1 - x0) / step) + 1)
               for c in range(int((y1 - y0) / step) + 1)]
        pts = [q for q in pts if S.inside_shape(q, p.outline, p.yards)]
        done: dict = {}
        for st, walls in enumerate(lit):
            name = f"{_in(p)}{G.storey_name(st)}"
            name = name[:1].upper() + name[1:]
            if not walls:
                out.say("dark", f"{p.id}/{st}", f"{name}: there is no window.", st > 0 or len(p.heights) == 1)
                continue
            key = tuple(sorted(set(walls)))
            if key not in done:
                done[key] = sum(all(S.to_edge(q, *es[i])[0] > far for i in key) for q in pts) / max(1, len(pts))
                if done[key] > 0.3:
                    out.say("dark", f"{p.id}/{st}", f"{name}: {done[key] * 100:.0f} % of the floor is more than {far:g} m from a wall "
                            "with windows.", False)


# ----------------------------------------------------------------------------------------------------------------------
# the roofs
# ----------------------------------------------------------------------------------------------------------------------

def _roofs(out, b) -> None:
    most = _spec(b).get("roof_most", 9.0)
    for p in b.parts:
        me, r, n = _name(p), p.roof, len(B.wall_edges(p))
        if any(not 0 <= i < n for i in [*r.ends, *r.halves]) or r.type == "mono" and not 0 <= r.low < n:
            out.say("roof", p.id, f"{me}: a gable stands on a wall that is not there.")
            continue
        faces = B.roof_faces(p)
        if not faces:
            out.say("roof", p.id, f"{me}: a {r.type} roof does not close over this outline.")
            continue
        over = abs(S.area(B.rings_at(p, B.eaves(p))[0])) - sum(abs(S.area(y)) for y in p.yards)
        got = sum(_seen(f.points) for f in faces if f.kind != "gable")
        if r.type == "flat" and p.yards:
            got = over
        if abs(got - over) > max(0.05, 0.003 * over):
            out.say("hole", p.id, f"{me}: the roof covers {got:.1f} of {over:.1f} m².")
        high = max(z for f in faces for _x, _y, z in f.points) - B.eaves(p)
        if p.id == "main" and high > 1.6 * most and r.type != "spire":
            out.say("roof", p.id, f"{me}: the roof is {high:.0f} m high.", False)
        for k, d in enumerate(r.dormers):
            if not all(_fine(d.get(a), -1e4, 1e4) for a in ("at", "w", "h")) or d["letter"] not in b.openings:
                out.say("dormer", p.id, f"{me}: dormer {k + 1} cannot be read.")
            elif not G.dormer_holds(p, d, faces):
                out.say("dormer", p.id, f"{me}: dormer {k + 1} does not fit on the roof.")
            elif any(x["wall"] == d["wall"] and abs(x["at"] - d["at"]) < (x["w"] + d["w"]) / 2 for x in r.dormers[:k]):
                out.say("dormer", p.id, f"{me}: dormers {k} and {k + 1} stand in each other.")
        for k, c in enumerate(r.chimneys):
            if len(c) != 5 or not all(_fine(v, -1e5, 1e5) for v in c) or min(c[2:4]) < 0.15 or max(c[2:4]) > 6 or not 0 <= c[4] <= 30:
                out.say("chimney", p.id, f"{me}: chimney {k + 1} cannot be read.")
            elif k == 0 and p.id == "main" and b.made.get("shared_stack"):
                if not any(w.role == "party" and S.to_edge(c[:2], *edge)[0] < .001 for w, edge in zip(p.walls, B.wall_edges(p))):
                    out.say("chimney", p.id, "The shared chimney is off the party wall.")
            elif not S.inside_shape(c[:2], p.outline, p.yards):
                out.say("chimney", p.id, f"{me}: chimney {k + 1} stands beside the building.")


def _seen(points) -> float:
    a = 0.0
    x0, y0, _z = points[-1]
    for x1, y1, _z in points:
        a += x0 * y1 - x1 * y0
        x0, y0 = x1, y1
    return a / 2


# ----------------------------------------------------------------------------------------------------------------------
# what stands around it
# ----------------------------------------------------------------------------------------------------------------------

def _around(out, b, neighbours) -> None:
    plain = [q[0] if len(q) == 2 and isinstance(q[1], (int, float)) else q for q in neighbours]
    for p in b.parts:
        if p.on:
            continue
        if any(len(q) >= 3 and S.overlap(p.outline, S.ccw(q), 0.1) for q in plain):
            out.say("neighbour", p.id, f"{_name(p)} stands in a neighbour.")
        for i, u0, u1, h, away in G.near(p.outline, p.yards, neighbours):
            for o in B.openings(b, p, i):
                if o.u1 > u0 + 0.05 and o.u0 < u1 - 0.05 and (h <= 0 or o.z0 < h - 0.02):
                    out.say("neighbour", o.slot(p.id, i), f"{_in(p)}{G.wall_name(p, i)}, {'gable' if o.storey < 0 else G.storey_name(o.storey)}: "
                            f"the {o.kind} looks at a neighbour's wall {away:.1f} m away." if away > 0.3 else
                            f"{_in(p)}{G.wall_name(p, i)}: a {o.kind} in a wall that touches the neighbour.", away <= 0.3)
                    break
