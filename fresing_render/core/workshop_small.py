"""The small workshop cranes in a workshop (task 0831b): light crane, single track and gantry on castors – where one stands,
how big it is made and what is said about it. Pure Python. ``core/workshop_stands.py`` (**S**) asks this module for the
kinds in ``KINDS``: callers use S, ``fit`` and ``plan`` as for every kind. Shapes and sizes: ``core/workshop_crane_light.py``
(**L**, ``tasks/0831/LIGHT-API.md``).

**Saved** (choices only), as every crane with a ``kind``:

* **hung** (``LIGHT`` / ``MONORAIL``, own choice ``supports`` "HALL" or none): ``{"id", "kind", "room"}`` and, when chosen,
  ``"along": "cross"`` (its tracks run across the room) and ``"x", "y"`` (its middle, after a drag). ``span``, ``length`` and
  ``height`` stand in its choices only when the user typed them; without them it fills the room and hangs as high as fits.
  A room too small for what was typed gets what fits, says so, and the typed number stays;
* **on its own frame** (``supports`` "COLUMNS"): ``{"id", "kind", "x", "y", "turn"}`` – its middle, and which way its tracks
  run; ``span``, ``length`` and ``height`` are always its own;
* ``GANTRY_CASTORS``: ``{"id", "kind", "x", "y", "turn"}`` – the middle of the gantry where it stands parked; it rolls
  ``length`` metres along ``turn`` and ``aside`` metres to either side.

**The free floor** (``free``): the biggest rectangle in the room's own directions that keeps clear of walls, columns,
mezzanines and what doors take up as they open, at the height the crane needs.

Never a statement that a crane is safe or that a roof can carry it: ``HANGS`` is said under every hung one.
"""

from __future__ import annotations

import math
from dataclasses import replace

from . import workshop as W
from . import workshop_crane as C
from . import workshop_crane_kinds as K
from . import workshop_crane_light as L

KINDS = L.KINDS
HANGS = "Hangs from the roof. The app does not check whether the roof can carry it."
HOOK_LEAST = 1.5       # m: a hook that stays lower than this is said, with what helps
HOOK_GOOD = 2.5        # m: Add crane by size takes 1 t where the hook stays this high, else 0.5 t
CLOSE = 0.05           # m: the rods of a track close under the roof
UNDER_LAMPS = 0.35     # m: the rods in a room with high-bay lamps, so that the bridge runs under them
WALL_GAP = 0.05        # m: kept free beside a wall, a column, a door's leaf
YARD = (10.0, 12.0)    # m: the biggest span and length of a frame Add crane by size puts in a yard
OWN = ("capacity_t", "hook_low", "hoist", "height", "length", "colour", "colour_trolley", "colour_hook", "colour_runway",
       "name")
_KEYS = {"LIGHT": OWN + ("span", "girders", "supports"), "MONORAIL": OWN + ("supports",),
         "GANTRY_CASTORS": OWN + ("span", "aside")}
ROOM_SIZES = ("span", "length", "height")
_NEEDS = ("x", "y")


def own_keys(kind: str) -> tuple:
    return _KEYS[kind]


def _raw(e) -> dict:
    raws = e.get("cranes")
    return raws[0] if isinstance(raws, list) and raws and isinstance(raws[0], dict) else {}


def hung(e) -> bool:
    """Whether an entry of ``ws.cranes`` is a small crane that hangs from its room's roof."""
    return isinstance(e, dict) and e.get("kind") in ("LIGHT", "MONORAIL") and _raw(e).get("supports") != "COLUMNS"


def fills(e) -> bool:
    """A hung crane that takes its place and its sizes from the room."""
    return hung(e) and "x" not in e and not any(k in _raw(e) for k in ROOM_SIZES)


# ----------------------------------------------------------------------------------------------------- the spaces it needs

def spaces(c: C.Crane) -> list:
    """``C.zones`` without the hook's way down and without the pendant or hand chain (whoever drives holds it aside); a hung
    crane's tracks as the strips they are, not the whole ceiling between them."""
    c = C.fitted(c)
    s = C.sizes(c)
    body = s.z_rope - 0.02 - s.hoist.bag[3]
    out = []
    for z in C.zones(c):
        if z.name == "hoist":
            continue
        if z.name == "trolley":
            z = replace(z, z0=max(z.z0, body))
        if z.name == "girders" and c.kind == "LIGHT" and c.supports != "COLUMNS":
            z = replace(z, z1=s.z_gt)                    # (its wheels run in the tracks: the strips have them)
        if z.name == "tracks" and c.kind == "LIGHT" and c.supports != "COLUMNS":
            xs = [p[0] for p in z.outline]
            for name, y in (("tracks −y", -c.span / 2.0), ("tracks +y", c.span / 2.0)):
                w = max(0.075, s.rail_t.w / 2.0 + 0.012)
                out.append(replace(z, name=name, outline=K._rect(min(xs), max(xs), y - w, y + w)))
            continue
        out.append(z)
    return out


def middle_x(c: C.Crane) -> float:
    """Where an entry's (x, y) lies on the crane's own x axis: its middle, a gantry on castors' parked place."""
    c = C.fitted(c)
    return C.sizes(c).park if c.kind == "GANTRY_CASTORS" else float(c.length) / 2.0


def middle_of(p) -> tuple:
    """That point of a crane as it stands (``R.Placed``), in the world."""
    x = middle_x(p.crane)
    return p.matrix[0][0] * x + p.matrix[0][3], p.matrix[1][0] * x + p.matrix[1][3]


FIX = {"LIGHT": "Drag it, or give it a smaller span or a shorter track", "MONORAIL": "Drag it, or give it a shorter track",
       "GANTRY_CASTORS": "Drag it, or let it roll less far"}


def part_words(name: str) -> str:
    """A space's name (``spaces``) in a sentence."""
    first = name.split(" ")[0]
    return {"tracks": "track", "posts": "posts", "girders": "bridge", "trolley": "hoist", "frame": "legs",
            "beam": "beam"}.get(first, "track")


def lamps_over(p) -> float:
    """The height over the room's floor the lamps must stay above so that a hung crane runs under them."""
    s = C.sizes(C.fitted(p.crane))
    return s.z_gt if p.crane.kind == "LIGHT" else s.z_top


def _lamps_at(site, p) -> list:
    """The lamps that hang in the crane's own floor area: [the same height for all, over the room's floor]. A line lamp is
    1.5 m long and 0.12 m wide, along the room."""
    rf = site.frames[p.room]
    if rf.lamps not in ("highbay", "line"):
        return []
    a, b = (0.75, 0.06) if rf.lamps == "line" else (0.2, 0.2)
    from . import workshop_stands as S
    return [S._rect(x, y, rf.ux, rf.uy, a, b) for x, y in site.lamps(p.room)]


def _track_hits(site, p) -> bool:
    """Whether a lamp hangs where a track itself runs (no lamp drop helps there)."""
    from . import site_move as SM
    from . import workshop_stands as S
    tracks = [S._world(p.matrix, z.outline) for z in spaces(p.crane) if z.name.startswith("tracks")]
    return any(SM.meet(list(o), list(q)) for q in _lamps_at(site, p) for o in tracks)


def lamps_in(site, p) -> bool:
    """Whether the room's lamps hang in the way of a hung crane."""
    from . import site_move as SM
    from . import workshop_stands as S
    rf = site.frames[p.room]
    if _track_hits(site, p):
        return True
    if rf.eaves - rf.lamp_drop > lamps_over(p) - 1e-6:
        return False
    moving = [S._world(p.matrix, z.outline) for z in spaces(p.crane) if z.name in ("girders", "trolley")]
    return any(SM.meet(list(o), list(q)) for q in _lamps_at(site, p) for o in moving)


def lamps_help(site, p, drop) -> bool:
    """Whether the lamp drop ``drop`` takes the lamps out of the way of a hung crane."""
    rf = site.frames[p.room]
    return not _track_hits(site, p) and drop is not None and rf.eaves - drop > lamps_over(p) - 1e-6


def rails(c: C.Crane, matrix) -> tuple:
    from . import workshop_stands as S
    ys = {"LIGHT": (-c.span / 2.0, c.span / 2.0), "MONORAIL": (0.0,)}.get(c.kind, ())
    return tuple(tuple(S._world(matrix, ((0.0, y), (float(c.length), y)))) for y in ys)


# --------------------------------------------------------------------------------------------------------- the free floor

def free(site, rf, z0: float, z1: float, at=None, doors: bool = True, others=(), ways: bool = False,
         good=None):
    """(u0, u1, v0, v1) of the biggest free rectangle of a room between the heights ``z0`` and ``z1`` (the world's), or None.
    ``at``: a floor point it should hold (one that holds it goes first); ``others``: more outlines to keep off
    [(outline, z0, z1)]; ``ways``: also the passage of every door; ``good(r)``: whether a
    rectangle is big enough to be of use (one that is goes first)."""
    import numpy as np

    from . import workshop_runway as R
    g = rf.wall_gap + WALL_GAP
    edges = [(rf.uv(*a), rf.uv(*b), g) for a, b in zip(rf.outline, rf.outline[1:] + rf.outline[:1])]
    for hole in rf.holes:
        h = [rf.uv(*p) for p in hole]
        edges += [(a, b, g) for a, b in zip(h, h[1:] + h[:1])]
    edges += [(rf.uv(*a), rf.uv(*b), h + WALL_GAP) for a, b, h in rf.spurs]
    from . import workshop_stands as S
    things = [(S._rect(x, y, ux, uy, a, b), lo, hi) for _i, x, y, (ux, uy), a, b, lo, hi in site.columns()]
    things += [(o, lo, hi) for _i, o, lo, hi in site.decks()] + list(others)
    if doors:
        things += [(pts, lo, hi) for _o, _s, boxes in site.doors() for what, pts, lo, hi in boxes
                   if what != "hole" and (ways or what != "way")]
    boxes = []
    for pts, lo, hi in things:
        if lo < z1 - 1e-3 and hi > z0 + 1e-3:
            uv = [rf.uv(*p) for p in pts]
            boxes.append((min(u for u, _v in uv) - WALL_GAP, max(u for u, _v in uv) + WALL_GAP,
                          min(v for _u, v in uv) - WALL_GAP, max(v for _u, v in uv) + WALL_GAP))
    us, vs = {rf.umin + g, rf.umax - g}, {rf.vmin + g, rf.vmax - g}
    slanted = False
    for (au, av), (bu, bv), h in edges:
        us |= {au - h, au + h, bu - h, bu + h}
        vs |= {av - h, av + h, bv - h, bv + h}
        slanted = slanted or min(abs(bu - au), abs(bv - av)) > 1e-3
    for a, b, c, d in boxes:
        us |= {a, b}
        vs |= {c, d}
    if slanted:                                          # (walls at an angle: no corner says where a rectangle may end)
        us |= {rf.umin + (rf.umax - rf.umin) * i / 24.0 for i in range(25)}
        vs |= {rf.vmin + (rf.vmax - rf.vmin) * i / 24.0 for i in range(25)}
    us = _lines(us, rf.umin + g, rf.umax - g)
    vs = _lines(vs, rf.vmin + g, rf.vmax - g)
    if len(us) < 2 or len(vs) < 2:
        return None
    outline = [rf.uv(*p) for p in rf.outline]
    holes = [[rf.uv(*p) for p in h] for h in rf.holes]
    taken = np.zeros((len(us) - 1, len(vs) - 1), dtype=int)
    for i, (a, b) in enumerate(zip(us, us[1:])):
        for k, (c, d) in enumerate(zip(vs, vs[1:])):
            m = (a + b) / 2.0, (c + d) / 2.0
            if not R._in_poly(outline, *m) or any(R._in_poly(h, *m) for h in holes) or \
                    any(q[0] < m[0] < q[1] and q[2] < m[1] < q[3] for q in boxes) or \
                    any(R._crosses(p, q, a - h + 1e-6, b + h - 1e-6, c - h + 1e-6, d + h - 1e-6) for p, q, h in edges):
                taken[i, k] = 1
    total = np.zeros((len(us), len(vs)), dtype=int)
    total[1:, 1:] = taken.cumsum(axis=0).cumsum(axis=1)
    p = None if at is None else rf.uv(*at)
    best = None
    for i in range(len(us) - 1):
        for j in range(i + 1, len(us)):
            k0 = 0
            for k in range(1, len(vs)):                  # the longest free runs across, for this stretch along
                if total[j, k] - total[i, k] - total[j, k - 1] + total[i, k - 1]:
                    k0 = k
                    continue
                holds = p is not None and us[i] - 0.1 <= p[0] <= us[j] + 0.1 and vs[k0] - 0.1 <= p[1] <= vs[k] + 0.1
                key = (good is None or good((us[i], us[j], vs[k0], vs[k])), holds, (us[j] - us[i]) * (vs[k] - vs[k0]))
                if best is None or key > best[0]:
                    best = key, (us[i], us[j], vs[k0], vs[k])
    return None if best is None else best[1]


def _lines(vals, lo: float, hi: float) -> list:
    out: list = []
    for v in sorted(v for v in vals if lo - 1e-9 <= v <= hi + 1e-9):
        if not out or v - out[-1] > 1e-4:
            out.append(v)
    return out


# ------------------------------------------------------------------------------------------------------- where it stands

def _num(v) -> bool:
    from . import workshop_stands as S
    return S._num(v)


def choices(c: C.Crane, own: dict) -> C.Crane:
    """What the module picks itself where the user chose nothing: two girders where one is not made that long, supports no
    further apart than their track carries."""
    c = replace(c, supports="COLUMNS" if own.get("supports") == "COLUMNS" else "HALL", hoist=c.hoist or "CHAIN")
    if c.kind == "GANTRY_CASTORS":
        return replace(c, girders=1)
    q = min(max(float(c.capacity_t), L.RANGES[c.kind]["capacity_t"][0]), L.RANGES[c.kind]["capacity_t"][1])
    c = replace(c, bay=min(max(float(c.bay), L.bay_least(c.supports)), L.bay_most(q, c.supports)))
    if c.kind == "LIGHT" and "girders" not in own:
        c = replace(c, girders=1 if L.one_girder(q, min(max(c.span, 1.2), 10.0)) else 2)
    return c


def where(site, e: dict, c: C.Crane, own: dict, said: str, cid: str, probs: list, others=()):
    """As ``workshop_stands._where`` for these kinds: (the crane, its matrix, its room, more) or None with a problem said."""
    from . import workshop_stands as S
    if hung(e):
        return _hung(site, e, c, own, said, cid, probs, others)
    if any(not _num(e.get(k)) for k in _NEEDS) or not _num(e.get("turn", 0.0)):
        probs.append(W.Problem("crane_broken", f"{said} has no place that can be read: it is left out.", ("crane", cid)))
        return None
    x, y, t = float(e["x"]), float(e["y"]), math.radians(float(e.get("turn", 0.0)))
    ux, uy = math.cos(t), math.sin(t)
    c = choices(c, own)
    f = C.fitted(c)
    back = middle_x(f)
    room = site.room_at(x, y)
    m = S._matrix(x - ux * back, y - uy * back, ux, uy, site.level(x, y, room))
    return c, m, room, {"rails": rails(f, m)}


def _hung(site, e, c, own, said, cid, probs, others):
    from . import workshop_runway as R
    from . import workshop_stands as S

    def no(code, text, **values):
        probs.append(W.Problem(code, text, ("crane", cid), values))

    def note(code, text, **values):
        probs.append(W.Problem(code, text, ("crane", cid), values, stops=False))

    room = e.get("room")
    rf = site.frames.get(room) if isinstance(room, str) else None
    if rf is None:
        return no("crane_room", f"{said} has no room: its walls were changed. Pick a room and add the crane again.")
    if rf.roof == "open":
        return no("crane_roof", f"{R._room_words(rf)} has no roof {said[0].lower()}{said[1:]} can hang from: let it stand on "
                                f"its own frame.")
    light = c.kind == "LIGHT"
    typed = {k: float(own[k]) for k in ROOM_SIZES if k in own and (k != "span" or light)}
    c = choices(replace(c, hang=CLOSE), own)
    if rf.lamps == "highbay":
        c = replace(c, hang=UNDER_LAMPS)
    close = c.hang
    at = (float(e["x"]), float(e["y"])) if _num(e.get("x")) and _num(e.get("y")) else None
    # what it takes up under the roof: from its hoist's body to its top
    top = site.ceiling(room, rf.outline) + rf.level
    probe = C.fitted(replace(c, height=4.0, span=min(max(c.span, 1.2), 10.0)))
    s = C.sizes(probe)
    deep = s.z_top - (s.z_rope - 0.02 - s.hoist.bag[3])
    if "height" in typed:
        deep = max(deep, top - rf.level - typed["height"] + 0.6)
    cross = e.get("along") == "cross"
    need_l, need_w = s.min_length + 0.03, L.RANGES["LIGHT"]["span"][0] + 0.3 if light else 2.0 * s.hoist.v

    def fits(r):
        a, b = (r[1] - r[0], r[3] - r[2]) if not cross else (r[3] - r[2], r[1] - r[0])
        return a >= need_l and b >= need_w
    rect = free(site, rf, top - deep, top, at, True, others, good=fits)
    if rect is None or not fits(rect):                   # (a door that opens up there: better in its way than no crane)
        rect = free(site, rf, top - deep, top, at, False, others, good=fits) or rect
    if rect is None:
        return no("crane_shape", f"{said} finds no free place under the roof of {R._room_words(rf)}: walls, columns or a "
                                 f"mezzanine take it all.")
    if cross:
        frame = R.turned(rf)
        us, vs = (rect[2], rect[3]), (-rect[1], -rect[0])
    else:
        frame, us, vs = rf, (rect[0], rect[1]), (rect[2], rect[3])
    have_l, have_w = us[1] - us[0], vs[1] - vs[0]
    # ---- across: the span, as wide as the bridge's ends let it be
    side = 0.0
    if light:
        want = typed.get("span")
        span = min(max(want if want is not None else have_w - 0.3, 1.2), 10.0)
        for _ in range(8):
            c = choices(replace(c, span=span), own)
            side = C.envelope(replace(c, length=max(have_l, 3.0), height=4.0)).below
            most = have_w - 2.0 * side
            new = min(max(most if want is None else min(want, most), 1.2), 10.0)
            if abs(new - span) < 1e-5:
                break
            span = new
        if have_w - span - 2.0 * side < -1e-3:
            return no("crane_fit", f"{said} does not fit in {R._room_words(rf)}: {{have}} is free across its tracks, and it "
                                   f"needs at least {{need}}.", have=(have_w, "distance"),
                      need=(1.2 + 2.0 * side, "distance"))
        span = math.floor(span * 1000.0 + 1e-6) / 1000.0
        c = replace(c, span=span)
        if want is not None and span < want - 0.002:
            note("crane_choice", f"{said}: its span is {{now}} here, not the {{was}} you typed: no more fits.",
                 now=(span, "distance"), was=(want, "distance"))
        elif want is None and have_w - 2.0 * side > 10.0 + 0.05:
            note("crane_wide", f"{said} spans {{most}} at most: it leaves a strip free along the walls of "
                               f"{R._room_words(rf)}.", most=(10.0, "distance"))
        half = span / 2.0 + side
    else:
        half = C.envelope(replace(c, length=max(have_l, 3.0), height=4.0)).above
        if have_w < 2.0 * half - 1e-3:
            return no("crane_fit", f"{said} does not fit in {R._room_words(rf)}: {{have}} is free across its track, and it "
                                   f"needs at least {{need}}.", have=(have_w, "distance"), need=(2.0 * half, "distance"))
    # ---- along
    room_l = have_l - 0.03
    want = typed.get("length")
    length = min(room_l if want is None else min(want, room_l), L.LENGTH)
    need = C.sizes(C.fitted(replace(c, length=max(length, 1.0), height=4.0))).min_length
    if room_l < need - 1e-6:
        return no("crane_short", f"{R._room_words(rf)} is too short for {said[0].lower()}{said[1:]}: {{have}} is free along its "
                                 f"track, and it needs at least {{need}}.", have=(room_l, "distance"), need=(need, "distance"))
    length = math.floor(max(length, need) * 1000.0 + 1e-6) / 1000.0
    if want is not None and length < want - 0.002:
        note("crane_choice", f"{said}: its track is {{now}} long here, not the {{was}} you typed: no more fits.",
             now=(length, "distance"), was=(want, "distance"))
    c = replace(c, length=length)
    # ---- its middle: the free floor's, or as near to where it was put as it fits
    u, v = (us[0] + us[1]) / 2.0, (vs[0] + vs[1]) / 2.0
    if at is None:                                       # its tracks beside a row of lamps, not under it
        v = _beside_lamps(site, rf, frame, u, v, length, vs[0] + half, vs[1] - half,
                          (-c.span / 2.0, c.span / 2.0) if light else (0.0,))
    if at is not None:
        pu, pv = frame.uv(*at)
        slack_u, slack_v = max(0.0, (room_l - length) / 2.0), max(0.0, have_w / 2.0 - half)
        u, v = u + min(max(pu - u, -slack_u), slack_u), v + min(max(pv - v, -slack_v), slack_v)
    x0 = u - length / 2.0
    # ---- its height
    fit = _fit_under(site, room, frame, c, x0, v, half)
    want = typed.get("height")
    if light and want is None and "span" not in typed and _hook_at(c, fit) < HOOK_LEAST:
        # a low room: under a sloping roof, or beside its rafters' haunches, tracks further in hang higher
        best = _hook_at(c, fit), c, half, fit
        s_ = c.span - 0.2
        while s_ >= 1.2 and best[0] < HOOK_LEAST:
            n = choices(replace(c, span=round(s_, 3)), own)
            n = replace(n, length=max(length, C.sizes(C.fitted(replace(n, length=max(length, 1.0), height=4.0))).min_length))
            if n.length <= room_l + 1e-6:
                h_ = n.span / 2.0 + side
                got = _fit_under(site, room, frame, n, x0, v, h_)
                if _hook_at(n, got) > best[0] + 0.02:
                    best = _hook_at(n, got), n, h_, got
            s_ -= 0.2
        _h, c, half, fit = best
        length = c.length
    height = min(fit if want is None else want, L.RANGES[c.kind]["height"][1])
    if want is not None and want > fit + 1e-3:
        note("crane_high", f"{said} hangs with its track at {{now}}, not the {{was}} you typed: the roof lets it no higher.",
             now=(fit, "distance"), was=(want, "distance"))
        height = min(fit, height)
    if fit - height + close > L.HANG[1] + 1e-6:
        if want is None:
            return no("crane_roof", f"The roof of {R._room_words(rf)} is too high to hang {said[0].lower()}{said[1:]} from: its "
                                    f"rods are {{most}} long at most. Let it stand on its own frame.",
                      most=(L.HANG[1], "distance"))
        low = fit + close - L.HANG[1]
        if low > L.RANGES[c.kind]["height"][1]:
            return no("crane_roof", f"The roof of {R._room_words(rf)} is too high to hang {said[0].lower()}{said[1:]} from: its "
                                    f"rods are {{most}} long at most. Let it stand on its own frame.",
                      most=(L.HANG[1], "distance"))
        note("crane_raised", f"{said} hangs with its track at {{now}}, not the {{was}} you typed: its rods are {{most}} long at "
                             f"most.", now=(low, "distance"), was=(want, "distance"), most=(L.HANG[1], "distance"))
        height = low
    made = C.fitted(replace(c, height=height))
    if made.height > height + 1e-6:
        if want is not None and want < fit - 1e-3 and made.height <= fit + 1e-6:
            note("crane_raised", f"{said} needs its track at least {{need}} high: it is raised from the {{was}} you typed.",
                 need=(made.height, "distance"), was=(want, "distance"))
            height = made.height
        else:
            up = math.ceil((rf.eaves + made.height - fit) * 20.0 - 1e-6) / 20.0
            return no("crane_low", f"{R._room_words(rf)} is too low for {said[0].lower()}{said[1:]}. Pick a smaller load, or "
                                   f"raise the eaves to {{eaves}}.", eaves=(up, "distance"))
    c = replace(c, height=height, hang=round(fit - height + close, 4))
    ox, oy = frame.xy(x0, v)
    m = [[frame.ux, frame.vx, 0.0, ox], [frame.uy, frame.vy, 0.0, oy], [0.0, 0.0, 1.0, rf.level], [0.0, 0.0, 0.0, 1.0]]
    return c, m, room, {"rails": rails(C.fitted(c), m), "carried": "roof", "rail_fit": fit}


def _fit_under(site, room: str, frame, c: C.Crane, x0: float, v: float, half: float) -> float:
    """The greatest ``height`` of a hung crane: its rods reach what hangs lowest over its tracks, and its bridge keeps
    under all of the roof it sweeps."""
    ys = (v - c.span / 2.0, v + c.span / 2.0) if c.kind == "LIGHT" else (v,)
    x1 = x0 + float(c.length)
    under = min(site.ceiling(room, [frame.xy(a, y + d) for a in (x0, x1) for d in (-0.08, 0.08)]) for y in ys)
    whole = site.ceiling(room, [frame.xy(a, v + d) for a in (x0, x1) for d in (-half, half)])
    s = C.sizes(C.fitted(replace(c, height=4.0)))
    return L.height_under(replace(c, height=4.0), min(under, whole + (s.z_top - s.z_rt) - 0.03) - 0.002)


def _hook_at(c: C.Crane, height: float) -> float:
    """How high the hook goes with the tracks at ``height``; -1 where the crane is not made that low."""
    h = min(height, L.RANGES[c.kind]["height"][1])
    f = C.fitted(replace(c, height=h))
    return C.sizes(f).hook_high if f.height <= h + 1e-6 else -1.0


def _beside_lamps(site, rf, frame, u: float, v: float, length: float, lo: float, hi: float, ys=(0.0,)) -> float:
    """The place across nearest to ``v`` where no track (at ``ys`` from it) runs under a lamp of the room (``v`` where there
    is none)."""
    if rf.lamps not in ("highbay", "line"):
        return v
    a, b = (0.75, 0.06) if rf.lamps == "line" else (0.2, 0.2)
    if abs(frame.ux * rf.ux + frame.uy * rf.uy) < 0.5:   # (the track runs across the room, the lamps along it)
        a, b = b, a
    no = []
    for x, y in site.lamps(rf.id):
        lu, lv = frame.uv(x, y)
        if abs(lu - u) < length / 2.0 + a:
            no += [(lv - y - b - 0.2, lv - y + b + 0.2) for y in ys]
    tries = [v] + sorted((q for pair in no for q in pair if lo <= q <= hi), key=lambda q: abs(q - v))
    return next((q for q in tries if not any(m + 1e-6 < q < n - 1e-6 for m, n in no)), v)


def hook_remark(site, p, said: str, cid: str) -> None:
    """Task 0831b: a hook that stays under ``HOOK_LEAST`` is said, with what helps."""
    c = C.fitted(p.crane)
    s = C.sizes(c)
    if s.hook_high >= HOOK_LEAST - 1e-6:
        return
    lack = HOOK_LEAST - s.hook_high
    values = {"have": (s.hook_high, "distance")}
    ways = []
    free_up = 0.0
    if c.supports != "COLUMNS" and c.kind != "GANTRY_CASTORS":
        free_up = max(0.0, (p.rail_fit or c.height) - c.height)
    else:
        most = site.ceiling(p.room, [q for z in spaces(c) for q in _corners(p, z)]) if p.room else math.inf
        free_up = max(0.0, most - 0.1 - s.z_top)
    if free_up >= lack - 1e-6:
        values["up"] = (math.ceil((c.height + lack) * 20.0 - 1e-6) / 20.0, "distance")
        if values["up"][0] > c.height + free_up:
            values["up"] = (c.height + free_up, "distance")
        ways.append("put its track at {up}")
    else:
        if p.room:
            eaves = site.frames[p.room].eaves
            values["eaves"] = (math.ceil((eaves + lack - free_up) * 20.0 - 1e-6) / 20.0, "distance")
            ways.append("raise the eaves to {eaves}")

        def same_top(**ch):
            t = C.fitted(replace(c, **ch))
            h = L.height_under(t, s.z_top)
            t = C.fitted(replace(t, height=h))
            return abs(t.height - h) < 1e-6 and C.sizes(t).hook_high >= HOOK_LEAST - free_up - 1e-6
        if c.hoist == "CHAIN" and same_top(hoist="HAND"):
            ways.append("take the hand chain hoist")
        else:
            q = next((q for q in (1.0, 0.5, 0.25, 0.125) if q < c.capacity_t - 1e-6 and q >= L.RANGES[c.kind]["capacity_t"][0]
                      and same_top(capacity_t=q)), None)
            if q is not None:
                ways.append(f"take {q:g} t")
    text = f"The hook of {said[0].lower()}{said[1:]} goes only {{have}} high"
    text += f". {W._cap(ways[0])}{''.join(' or ' + w for w in ways[1:])}." if ways else "."
    p.problems.append(W.Problem("crane_hook_low", text, ("crane", cid), values, stops=False))


def _corners(p, zone) -> list:
    from . import workshop_stands as S
    return S._world(p.matrix, zone.outline)


# -------------------------------------------------------------------------------------------------------- putting one in

def _trial(ws, e: dict, site):
    from . import workshop_stands as S
    return S.plan_one(ws, e, set(), site)[0]


def _try_on(ws, e: dict, site, hoists=("CHAIN", "HAND")):
    """``e`` with the load and the hoist its height is good for: 1 t where the hook stays ``HOOK_GOOD`` high, else 0.5 t,
    then less, then by hand – the first whose hook goes ``HOOK_LEAST`` high, else the highest. (entry, ``Placed``)."""
    best = None
    ways = [(1.0, "CHAIN", HOOK_GOOD)] + [(q, h, HOOK_LEAST) for h in hoists for q in (0.5, 0.25)]
    ways += [(0.125, h, HOOK_LEAST) for h in hoists]
    for q, h, least in ways:
        t = {**e, "cranes": [{**_raw(e), "capacity_t": q, "hoist": h}]}
        p = _trial(ws, t, site)
        hook = C.sizes(C.fitted(p.crane)).hook_high if p.made else -1.0
        if p.made and hook >= least - 1e-6:
            return t, p
        if best is None or hook > best[0] + 1e-6:
            best = hook, t, p
    return best[1], best[2]


def in_room(ws, room: str, kind: str = "LIGHT") -> dict:
    """A small crane that fits itself in ``room``: hung under its roof, in a yard on its own frame; its load and hoist by the
    height there is; clear of the cranes that are there, or ``W.WorkshopError`` with the reason."""
    from . import workshop_runway as R
    from . import workshop_stands as S
    site = S.Site(ws)
    rf = site.frames.get(room)
    if rf is None:
        raise W.WorkshopError("This room cannot be worked out: see the workshop's problems.")
    if rf.roof == "open":
        return _in_yard(ws, room, kind, site, rf)
    e, p = _best_way(ws, S.new_entry(ws, kind, {"room": room}), site, rf)
    if not p.made:
        raise W.WorkshopError(p.problems[-1].sentence() if p.problems else "This crane does not fit in this room.")
    there = [q for q in R.plan(ws, site.frames) if q.made]
    if not _crosses(p, there):
        return e
    others = [b for q in there for b in S._bodies(q)]      # what the other cranes leave free: placed there by its numbers
    c = C.fitted(p.crane)
    z = p.matrix[2][3]
    low = min(k.z0 for k in spaces(c)) + z
    rect = free(site, rf, low, C.sizes(c).z_top + z, None, True, others)
    if rect is not None:
        t = {**e, **dict(zip("xy", (round(k, 4) for k in rf.xy((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2))))}
        a, b = rect[1] - rect[0], rect[3] - rect[2]
        if e.get("along") == "cross":
            a, b = b, a
        own = {"length": round(min(a - 0.05, L.LENGTH), 2)}
        if kind == "LIGHT":
            own["span"] = round(min(b - 2.0 * C.envelope(c).below - 0.02, 10.0), 2)
        if own["length"] > 1.0 and own.get("span", 1.2) >= 1.2:
            t = {**t, "cranes": [{**_raw(e), **own}]}
            q = _trial(ws, t, site)
            if q.made and not _crosses(q, there):
                return t
    raise W.WorkshopError(f"The cranes in {R._room_words(rf)} leave no place under its roof for a {L.NAMES[kind].lower()}: make "
                          f"one of them smaller, or take one that stands on the floor.")


def _best_way(ws, e: dict, site, rf):
    """``_try_on`` along the room, or across it where that spans the room better (wider than a light crane is made)."""
    got = _try_on(ws, e, site)
    if e["kind"] == "LIGHT" and (not got[1].made or any(x.code == "crane_wide" for x in got[1].problems)):
        other = _try_on(ws, {**e, "along": "cross"}, site)
        if other[1].made and not any(x.code == "crane_wide" for x in other[1].problems):
            return other
    return got


def _in_yard(ws, room, kind, site, rf) -> dict:
    from . import workshop_runway as R
    from . import workshop_stands as S
    start = L.START[kind]
    c = C.fitted(C.Crane(**{"kind": kind, **start, "supports": "COLUMNS"}))
    rect = free(site, rf, rf.level, rf.level + start["height"] + 1.0, None, True, _others(ws, site), True,
                lambda q: _filling(kind, rf, q, c) is not None)
    e = _filling(kind, rf, rect, c, YARD)
    if e is None:
        raise W.WorkshopError(f"{R._room_words(rf)} has no free place for a {L.NAMES[kind].lower()} on its own frame.")
    e = S.new_entry(ws, kind, e[1], **{**e[0], "supports": "COLUMNS"})
    return S.fit(ws, e, (), site)


def _others(ws, site) -> list:
    from . import workshop_runway as R
    from . import workshop_stands as S
    return [b for q in R.plan(ws, site.frames) if q.made for b in S._bodies(q)]


def _filling(kind: str, rf, rect, c: C.Crane, most=(10.0, 30.0)):
    """({"span", "length"}, {"x", "y", "turn"}) of a crane on its own frame that fills the free floor ``rect``, or None."""
    if rect is None:
        return None
    a, b = rect[1] - rect[0], rect[3] - rect[2]
    turn = math.degrees(math.atan2(rf.uy, rf.ux))
    if b > a:                                            # (its tracks along the longer side)
        a, b, turn = b, a, turn + 90.0
    env = C.envelope(c)
    side = env.below + env.above
    span = min(b - side - 0.05, most[0])
    length = min(a - (env.x1 - env.x0 - float(c.length)) - 0.05, most[1])
    if length < 1.5 or (kind == "LIGHT" and span < 1.2) or (kind == "MONORAIL" and b < side):
        return None
    x, y = rf.xy((rect[0] + rect[1]) / 2.0, (rect[2] + rect[3]) / 2.0)
    own = {"length": math.floor(length * 20.0 + 1e-6) / 20.0}
    if kind == "LIGHT":
        own["span"] = math.floor(span * 20.0 + 1e-6) / 20.0
    else:                                                # (its posts stand to one side of its track)
        t = math.radians(turn)
        d = (env.below - env.above) / 2.0
        x, y = x - math.sin(t) * d, y + math.cos(t) * d
    return own, {"x": round(x, 4), "y": round(y, 4), "turn": round(turn % 360.0, 4)}


def _crosses(p, there) -> bool:
    from . import workshop_stands as S
    mine = S._bodies(p)
    return any(S._meets(a, b) for q in there if q.id != p.id for a in mine for b in S._bodies(q))


def turn_at(site, x: float, y: float) -> float:
    """The way a crane on the floor starts out: along its room."""
    rf = site.frames.get(site.room_at(x, y))
    return 0.0 if rf is None else round(math.degrees(math.atan2(rf.uy, rf.ux)) % 360.0, 4)


_FRAMES = ((4.0, 6.0), (4.0, 4.0), (3.0, 4.0), (3.0, 3.0), (2.5, 3.0), (2.0, 2.5))
_ROLLS = ((3.0, 5.0, 1.0), (3.0, 4.0, 0.5), (2.5, 3.5, 0.5), (2.5, 3.0, 0.2), (2.0, 2.5, 0.1))


def ways(ws, e: dict, own: dict, typed, p, site):
    """The other shapes ``workshop_stands.fit`` tries for one put on the floor, the nicest first: (choices, place)."""
    if hung(e):
        return
    kind, t0 = e["kind"], float(e.get("turn", 0.0))

    def free_of(d):
        return {k: v for k, v in d.items() if k not in typed}
    if kind == "GANTRY_CASTORS":
        for span, length, aside in _ROLLS:
            for t in (0.0, 180.0, 90.0, 270.0):
                yield free_of({"span": span, "length": length, "aside": aside}), {"turn": (t0 + t) % 360.0}
        return
    sizes = _FRAMES if kind == "LIGHT" else tuple((0.0, n) for n in (6.0, 4.0, 3.0, 2.5))
    for span, length in sizes:
        d = {"length": length, **({"span": span} if kind == "LIGHT" else {})}
        for t in (0.0, 90.0) if kind == "LIGHT" else (0.0, 180.0, 90.0, 270.0):
            yield free_of(d), {"turn": (t0 + t) % 360.0}
    rf = site.frames.get(site.room_at(float(e["x"]), float(e["y"])))
    if rf is None or not p.made or set(typed) & {"span", "length"}:
        return
    c = C.fitted(p.crane)
    z = p.matrix[2][3]
    seen = []
    for at, way in (((float(e["x"]), float(e["y"])), True), (None, True), ((float(e["x"]), float(e["y"])), False)):
        got = _filling(kind, rf, free(site, rf, z, z + C.sizes(c).z_top, at, True, (), way,
                                      lambda q: _filling(kind, rf, q, c) is not None), c)
        if got is not None and got not in seen:          # last: moved to a free floor – round the click first – and filling it
            seen.append(got)
            yield got


def raised(e: dict, p, room: float) -> dict | None:
    """The choices of a crane that ``fit`` made lower for a bigger shape, its top up to ``room`` again."""
    c = C.fitted(p.crane)
    h = math.floor(min(L.START[e["kind"]]["height"], L.height_under(c, room)) * 100.0 + 1e-6) / 100.0
    return {**_raw(e), "height": h} if h > c.height + 0.005 else None


def on_supports(ws, e: dict, to: str) -> dict:
    """The entry ``e`` hung from the roof ("HALL") or on its own frame ("COLUMNS"). A frame takes over the place and the sizes
    it had; a hung one fits itself in the room it stands in."""
    from . import workshop_stands as S
    site = S.Site(ws)
    raw = {k: v for k, v in _raw(e).items() if k not in ROOM_SIZES + ("supports",)}
    keep = {k: v for k, v in e.items() if k not in ("room", "along", "x", "y", "turn", "cranes")}
    if to == "COLUMNS":
        if not hung(e):
            return e
        p = _trial(ws, e, site)
        if not p.made:                                   # (the roof cannot carry it there: into the middle of its room)
            rf = site.frames.get(e.get("room"))
            if rf is None:
                raise W.WorkshopError("This crane has no room any more: remove it, or bring its room back.")
            rect = free(site, rf, rf.level, rf.level + 2.5)
            at = rf.xy((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2) if rect else \
                rf.xy((rf.umin + rf.umax) / 2, (rf.vmin + rf.vmax) / 2)
            sizes = {k: L.START[e["kind"]][k] for k in ROOM_SIZES if k in L.START[e["kind"]]}
            turn = turn_at(site, *at)
        else:
            at, c = middle_of(p), p.crane
            sizes = {"length": round(float(c.length), 3), "height": min(round(float(c.height), 3), 4.0)}
            if e["kind"] == "LIGHT":
                sizes["span"] = round(float(c.span), 3)
            turn = math.degrees(math.atan2(p.matrix[1][0], p.matrix[0][0]))
        new = {**keep, "x": round(at[0], 4), "y": round(at[1], 4), "turn": round(turn % 360.0, 4),
               "cranes": [{**raw, **sizes, "supports": "COLUMNS"}]}
        return S.fit(ws, new, (), site)
    if hung(e):
        return e
    room = site.room_at(float(e["x"]), float(e["y"])) if S._num(e.get("x")) and S._num(e.get("y")) else ""
    rf = site.frames.get(room)
    if rf is None or rf.roof == "open":
        raise W.WorkshopError("There is no roof over this crane to hang it from.")
    t = math.radians(float(e.get("turn", 0.0)))
    new = {**keep, "room": room, "cranes": [raw]}
    if abs(math.cos(t) * rf.ux + math.sin(t) * rf.uy) < math.sqrt(0.5):
        new["along"] = "cross"
    p = _trial(ws, new, site)
    if not p.made:
        raise W.WorkshopError(p.problems[-1].sentence())
    return new
