"""The Outdoor tab's **Roads** step (task 0629c; brief ``tasks/0629-roads.md``): draw a road with a few clicks, change
its points, join a side road, pin a height. The numbers are ``core/roads.py``'s (``tasks/0629/ROADS-API.md``), the
ribbons and holes 0629b's (``maker_roads``); this file turns clicks into those calls. The page is ``ui_maker_roads.py``;
taking hold of a road's points in the view with no button first is ``maker_roads_view.py``.

**Drawing** (``fresing.road_draw``, the kind picked first – owner 14 Dec): a click per point; from the second click on
the road really stands on the ground, its banks cut and filled at every click. A first or last click on another road joins
it there (a last one ends the road). Enter ends the road and the tool stays for the next one; Backspace takes the last
point back; Esc drops the road, a second Esc stops. Picking another kind while drawing changes the road being drawn.

**Crossings and roundabouts** (task 0629d, ``core/road_junctions.py``): a road drawn or dragged over another one makes the
crossing by itself; a click on a crossing or roundabout ends the road on its middle. ``fresing.roundabout_draw`` puts a
roundabout down: a click for its middle (on a crossing, a T-junction or a road it snaps to them), a second one for its size.
They stand in the roads' list and are picked by the same setting (``road_pick``; names are the terrain's own, no two the
same).

**Motorways, bridges, interchanges** (task 0629e): a road drawn over a motorway passes over it on a bridge; a crossing's kind
"Bridge" does the same for two other roads. ``fresing.interchange_draw`` puts a shape of ``core/road_interchange.py`` down: a
click for its middle, a second one for its direction (on a motorway it takes that road's); the ground grows for it. Roads are
drawn on from its ends (``road_interchange.port_near``).

**Undo** (CLAUDE.md 8, task 0565): the tool changes the project on its own clicks and lets Ctrl+Z through, so a finished
road pushes ONE step and the tool has no ``UNDO`` flag; while a road is half drawn Ctrl+Z is swallowed (Backspace takes a
point back). A dropped road pushes a step too: its objects came and went after the last one.

**One plain function per change** (``draw``, ``extend``, ``shift``, ``delete_point``, ``toggle_pin``, ``set_kind``,
``set_kerb`` …): the tool, the view, the page, tests and the PC check run the very same code. Each is one change of the
ground; none pushes an undo step. A refusal is a ``TerrainError`` with a plain sentence and leaves everything as it was.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import road_interchange as I
from ..core import road_junctions as J
from ..core import road_look as RL
from ..core import roads as R
from ..core import terrain as T
from ..core.words import plural
from . import maker_roads as MR
from . import maker_terrain as MT
from . import maker_window
from . import ops_maker_water as OW
from . import units_fields

LET_GO = 3.0                     # m: a joined end pulled this far off the other road's corridor lets go of it
NEAR = 0.5                       # m: a click this near the last point is the same point
KERB_H, WALK = 0.12, 1.8         # m: what "Kerbs and pavements" puts on (the street kind's)
SHOULDER = 0.5                   # m: … and the shoulder a road without them needs at least
LIFT = 0.15                      # m the light form stands over the ground
WORDS = ("Click along the road · a click on another road joins it there · Enter ends it · Backspace: back · Esc stops")
MARKINGS = (("none", "None", "No lines on the road"),
            ("centre", "Centre line", "A dashed white line along the middle"),
            ("edges", "Edge lines", "A white line along both edges"),
            ("edges_centre", "Edges and centre", "Edge lines and a dashed centre line"))
TIPS = {"yard": "6 m wide, no lines and no kerb: a road on a site or a yard",
        "lane": "3.5 m wide, one lane for both ways, no lines",
        "road": "7 m wide with edge lines, a dashed centre line and gravel shoulders",
        "street": "6.5 m wide with kerbs, pavements and a dashed centre line",
        "track": "5 m wide, gravel painted into the ground",
        "farm": "3 m wide, two gravel wheel tracks with grass between them",
        "motorway": "26 m wide: two lanes and a hard shoulder each way, a green strip with a guard rail between them. Roads "
                    "drawn over it pass over on a bridge"}
ICONS = {"yard": "MESH_PLANE", "lane": "IPO_LINEAR", "road": "IPO_EASE_IN_OUT", "street": "SNAP_EDGE",
         "track": "FORCE_CURVE", "farm": "GP_MULTIFRAME_EDITING", "motorway": "ALIGN_JUSTIFY"}
FORM_TIPS = {"diamond": "An ordinary road passes over the motorway, with a roundabout on each side",
             "trumpet": "A motorway that ends on another one, with one loop",
             "cloverleaf": "Two motorways that cross, with four loops",
             "half_across": "An ordinary road over the motorway, with two loops opposite each other",
             "half_beside": "An ordinary road over the motorway, with both loops on one side of it",
             "flyovers": "Two motorways that cross, with two loops and two bridges over everything",
             "turbine": "Two motorways that cross: the left turns bend round the middle, one behind the other",
             "stack": "Two motorways that cross, their left turns on two more levels above each other",
             "y": "A motorway that ends on another one, without a loop",
             "lights": "An ordinary road over the motorway, with traffic lights: the narrowest one",
             "round": "One large roundabout over the motorway, or under it",
             "one_side": "An ordinary road over the motorway, with slip roads on one side of it only",
             "service": "A car park beside the motorway, with its own exit and entry"}
FORM_ICONS = {"diamond": "KEYFRAME", "trumpet": "CON_FOLLOWPATH", "cloverleaf": "PMARKER", "half_across": "MOD_SIMPLEDEFORM",
              "half_beside": "MOD_CURVE", "flyovers": "FORCE_MAGNETIC", "turbine": "FORCE_VORTEX", "stack": "PARTICLES",
              "y": "SORTBYEXT", "lights": "COLLAPSEMENU", "round": "MESH_CIRCLE", "one_side": "TRIA_RIGHT_BAR",
              "service": "HOME"}
FORMS = tuple(I.SHAPES)
FORM_ITEMS = [(k, I.SHAPES[k], FORM_TIPS[k], FORM_ICONS[k], n) for n, k in enumerate(FORMS)]
SPEEDS = tuple(sorted(I.SPEEDS))         # the page's list (props.FRMaker.interchange_speed)
KIND_ITEMS = [(k, R.KINDS[k].words, TIPS[k], ICONS[k], n) for n, k in enumerate(R.KIND_ORDER)]

SAID = {"text": "", "bad": False, "t": 0}        # the page's message row, and the terrain it was said about
# the light form drawn by maker_roads_view: a Road not on the terrain, and circles ((x, y, radius), …)
LIGHT = {"road": None, "dots": [], "bad": False, "rings": [], "lines": []}
_PROBLEMS: dict = {}

terrain = OW.terrain
_show = OW._show


# --------------------------------------------------------------------------------------------------------------------
# what is there, what is picked, what was said

def say(text: str, bad: bool = False, scene=None) -> None:
    t = terrain(scene if scene is not None else bpy.context.scene) if text else None
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad), t=id(t) if t is not None else 0)


def said(scene) -> tuple[str, bool]:
    """(the last change's words, red) while the terrain is the one they were said about."""
    t = terrain(scene) if SAID["text"] else None
    if t is None or id(t) != SAID["t"]:
        return "", False
    return SAID["text"], SAID["bad"]


def road(scene, rid: str):
    t = terrain(scene)
    r = t.stamp(rid) if t is not None and rid else None
    return r if isinstance(r, R.Road) else None


def picked(scene):
    """The picked road, or None (nothing picked, or it went: undo, Remove)."""
    return road(scene, scene.fresing.maker.road_pick)


def junction(scene, jid: str):
    t = terrain(scene)
    j = t.stamp(jid) if t is not None and jid else None
    return j if isinstance(j, J.Junction) else None


def picked_junction(scene):
    """The picked crossing or roundabout, or None."""
    return junction(scene, scene.fresing.maker.road_pick)


def interchange(scene, iid: str):
    t = terrain(scene)
    iv = t.stamp(iid) if t is not None and iid else None
    return iv if isinstance(iv, I.Interchange) else None


def picked_interchange(scene):
    """The picked interchange, or None."""
    return interchange(scene, scene.fresing.maker.road_pick)


def pick(scene, rid: str, point: int | None = None) -> None:
    """Pick a road (or a crossing, a roundabout), and its point (0 = the first; None: keep it on the same road, else the first)."""
    mk = scene.fresing.maker
    if mk.road_pick != rid:
        mk.road_pick = rid
        point = 0 if point is None else point
    if point is not None and mk.road_point != point + 1:
        mk.road_point = point + 1


def point_of(scene, r) -> int:
    """The picked road's point the page shows (0 = the first)."""
    return min(max(scene.fresing.maker.road_point - 1, 0), len(r.points) - 1)


def end_of(r, i: int):
    """0 for a road's start, 1 for its end, None for a point between them."""
    return 0 if i == 0 else (1 if i == len(r.points) - 1 else None)


def height_at(r, i: int) -> float:
    """The road's own height at its point ``i``."""
    return float(r.z_centre(np.array([float(r.line().knot_s[i])]))[0])


def label(r) -> str:
    """One row of the list: "Lane 1 · 64 m" and what its ends are joined to; "Crossing 1 · Street 1, Lane 1";
    "Roundabout 1 · 28 m · 4 arms"."""
    if isinstance(r, I.Interchange):
        return f"{r.id} · {I.SHAPES[r.form]}"
    if isinstance(r, J.Junction):
        ms = J.members(r._t, r) if r._t is not None else []
        if r.kind == "roundabout":
            n = sum(2 if 0 < i < len(rd.points) - 1 else 1 for rd, i in ms)
            return f"{r.id} · {_show(2 * r.radius)} · {plural(n, 'arm')}"
        return f"{r.id} · {', '.join(rd.id for rd, _i in ms)}"
    joined = [j for j in r.joins if j]
    if r.over:
        joined = [*joined, "bridge over " + " and ".join(r.over)]
        return f"{r.id} · {_show(r.line().length)} · " + " · ".join(([f"joins {' and '.join(joined[:-1])}"] if joined[1:]
                                                                    else []) + joined[-1:])
    return f"{r.id} · {_show(r.line().length)}" + (f" · joins {' and '.join(joined)}" if joined else "")


def pinned(scene, r, i: int) -> bool:
    """Has the road's point ``i`` a height of its own (on a crossing or roundabout: that one's)?"""
    j = J.at_point(terrain(scene), r.points[i])
    if j is not None:
        return not j.follow
    k = end_of(r, i)
    return i in dict(r.pins) and not (k is not None and r.joins[k])


def problems(scene, r) -> list:
    """The road's (or junction's) warnings in plain words (``core/roads.problems``), worked out once per change of the ground."""
    t = terrain(scene)
    if t is None or r is None:
        return []
    from . import maker_site
    more = maker_site.road_words(scene)                    # task 0834i: a building or a yard in its way
    key = (id(t), t.version, r.id)
    if _PROBLEMS.get("key") != key or _PROBLEMS.get("more") is not more:
        _PROBLEMS.clear()
        _PROBLEMS.update(key=key, more=more, words=(J if isinstance(r, J.Junction) else I if isinstance(r, I.Interchange) else R)
                         .problems(t, r) + [w for _s, i, w in more if i == r.id])
    return _PROBLEMS["words"]


def road_at(t, x: float, y: float, skip=()):
    """The road whose surface (carriageway and pavements) lies under (x, y), or None."""
    best = None
    for r in R.roads(t):
        if r.id in skip:
            continue
        _s, o, a, near = r.locate(np.array([float(x)]), np.array([float(y)]), far=r.edge + 1.0)
        if near[0] and a[0] <= 0.0 and abs(o[0]) <= r.edge and (best is None or abs(o[0]) < best[0]):
            best = (abs(float(o[0])), r)
    return best[1] if best else None


# --------------------------------------------------------------------------------------------------------------------
# the changes – one plain function each

def _need(scene):
    t = terrain(scene)
    if t is None:
        raise T.TerrainError("Make the terrain first (Outdoor > 1 Ground area)")
    return t


def _xy(p) -> tuple:
    return float(p[0]), float(p[1])


def draw(scene, kind: str, points, start: str = "", end: str = "") -> str:
    """A road of ``kind`` through ``points``; ``start`` / ``end`` = the roads its ends join. Where it crosses another
    road a crossing is made. Picked; returns its id."""
    _need(scene)
    pts, cid = [_xy(p) for p in points], MR.country(scene)
    look = RL.road_settings(cid, R.new(kind, pts)) if cid else {}
    r = MR.add(scene, kind, pts, cross=True, joins=(start, end), **look)
    pick(scene, r.id, 0)
    return r.id


def extend(scene, rid: str, xy, main: str = "") -> None:
    """One more point after a road's last; on the road ``main`` it joins that road there."""
    r = road(scene, rid)
    MR._change(scene, lambda t: R.move(t, rid, refit=True, cross=True, points=(*r.points, _xy(xy)),
                                       joins=(r.joins[0], main)), {rid} | ({main} if main else set()))


def snapshot(scene) -> dict:
    """Every road's, crossing's and roundabout's settings: what ``shift`` starts from and ``put_back`` brings back."""
    t = terrain(scene)
    return R.state(t) if t is not None else {}


def put_back(scene, snap: dict) -> None:
    """Every road and junction as in ``snap`` (a drag given up, a click taken back)."""
    MR._change(scene, lambda t: R.restore(t, snap), set(snap))


def _from(scene, snap: dict, fn, ids) -> object:
    """``fn(t)`` worked out from ``snap``, so a drag's way does not matter, only where it ends; the ground is worked out
    once. Refused: all is as in ``snap`` and the reason is raised. Returns ``fn``'s answer."""
    out = []

    def run(t):
        try:
            with R._change(t):
                R.restore(t, snap)
                return fn(t)
        except T.TerrainError as exc:
            R.restore(t, snap)
            out.append(exc)
    got = MR._change(scene, run, set(ids))
    if out:
        raise out[0]
    return got


def moved(t, was: dict, i: int, xy, new: bool = False) -> dict:
    """The settings of a road (``was``: its settings) with point ``i`` at ``xy`` – ``new``: a point put in before
    ``i``. An end dropped on another road joins it; a joined end slides along its road, and lets go of it when it is
    pulled more than ``LET_GO`` off it. An end dropped on a crossing or roundabout ends on its middle, and leaves it
    when it is pulled off."""
    xy = _xy(xy)
    pts, pins = list(was["points"]), dict(was["pins"])
    joins, ends = list(was["joins"]), list(was["ends"])
    if new:
        pts.insert(i, xy)
        pins = {(j + 1 if j >= i else j): z for j, z in pins.items()}
    else:
        pts[i] = xy
        k = 0 if i == 0 else (1 if i == len(pts) - 1 else None)
        on = J.over(t, *xy) if k is not None else None
        if on is not None:                               # task 0629d
            pts[i], joins[k], ends[k] = tuple(on.at), "", ()
            pins.pop(i, None)
        elif k is not None and I.port_near(t, *xy) is not None:        # task 0629e: on an interchange's end
            iv, n = I.port_near(t, *xy)
            pts[i], joins[k], ends[k] = iv.ports()[n].at, iv.id, ()
            pins.pop(i, None)
        elif k is not None:
            main = road_at(t, *xy, skip={was["id"]})
            old = t.stamp(joins[k]) if joins[k] else None
            if main is None and isinstance(old, R.Road):
                far = old.outer + LET_GO
                _s, o, a, near = old.locate(np.array([xy[0]]), np.array([xy[1]]), far=far + 1.0)
                if near[0] and a[0] <= 0.0 and abs(o[0]) <= far:
                    main = old
            if main is not None:
                joins[k] = main.id
            elif joins[k]:
                joins[k], ends[k] = "", ()
                pins.pop(i, None)
    return {**was, "points": tuple(pts), "pins": tuple(sorted(pins.items())), "joins": tuple(joins),
            "ends": tuple(ends)}


def shift(scene, rid: str, i: int, xy, new: bool = False, snap: dict | None = None) -> None:
    """Point ``i`` of a road to ``xy`` (``new``: a point put in there) – ``moved``'s rules; over another road it makes a
    crossing, and a crossing's own point takes the crossing along. ``snap``: the roads at a drag's start. Refused: every
    road is as in ``snap`` and the reason is raised."""
    _need(scene)
    snap = snap if snap is not None else snapshot(scene)
    was = snap[rid]

    def fn(t):
        j = None if new else J.at_point(t, was["points"][i])
        if j is not None and 0 < i < len(was["points"]) - 1:
            J.move(t, j.id, at=_xy(xy))
            return
        s = moved(t, was, i, xy, new)
        s.pop("id")
        R.move(t, rid, refit=True if s["joins"] != was["joins"] else None, cross=True, **s)
    _from(scene, snap, fn, {rid} | set(was["joins"]) - {""} | {k for k, v in snap.items() if rid in v.get("joins", ())})


# ---- crossings and roundabouts (task 0629d)

def snap_at(scene, xy) -> tuple:
    """Where a roundabout put down at ``xy`` goes: ((x, y), the roads that meet there, words). A crossing's middle, a
    T-junction's, a point on a road's middle line – else the place itself."""
    t = terrain(scene)
    p = _xy(xy)
    j = J.over(t, *p)
    if j is not None:
        return tuple(j.at), [r for r, _i in J.members(t, j)], j.id
    near = []
    for r in R.roads(t):
        for name, q in zip(r.joins, (r.points[0], r.points[-1])):
            main = road(scene, name)
            if main is not None and math.dist(q, p) < max(main.outer, r.outer) + 3.0:
                near.append((math.dist(q, p), main, r, q))
    main, side, q = min(near, key=lambda n: n[0])[1:] if near else (road_at(t, *p), None, p)
    if main is None:
        return p, [], ""
    s, _o, _a, _n = main.locate(np.array([q[0]]), np.array([q[1]]), far=1e9)
    at = tuple(float(v) for v in main.line().at(s)[0][0])
    knot = min(main.points[1:-1], key=lambda k: math.dist(k, at), default=None)
    if knot is not None and math.dist(knot, at) < J.NEAR_POINT:
        at = tuple(knot)
    return at, [main] + ([side] if side is not None else []), f"{main.id} and {side.id}" if side is not None else main.id


def size_for(rds, radius: float | None = None) -> dict:
    """A roundabout's radius and ring for the roads on it; ``radius``: the user's (kept inside what can be)."""
    out = J.roundabout_size(rds)
    if radius is not None:
        out["radius"] = float(min(max(radius, J.RADIUS_MIN), J.RADIUS_MAX))
        out["ring"] = float(max(min(out["ring"], out["radius"] - J.ISLAND_MIN), J.RING_MIN))
    return out


def place_roundabout(scene, xy, radius: float | None = None) -> str:
    """A roundabout with its middle at (or snapped near) ``xy``: a crossing or a T-junction there becomes one, a road
    there goes round it. ``radius`` None = a size for its roads. Picked; returns its id."""
    t = _need(scene)
    at, rds, _w = snap_at(scene, xy)
    old = J.at_point(t, at)
    if old is not None and old.kind == "roundabout":
        raise T.TerrainError(f"'{old.id}' is a roundabout already: pick it and change its size")
    j = MR.add_junction(scene, "roundabout", at, **size_for(rds, radius))
    pick(scene, j.id)
    return j.id


def change_junction(scene, jid: str, snap: dict | None = None, **settings) -> str:
    """A crossing's or roundabout's settings (``core/road_junctions.move``); ``snap`` as in ``shift``. Its name now –
    "Crossing 1" made a roundabout is "Roundabout 1"."""
    if snap is None:
        j = MR.change_junction(scene, jid, **settings)
    else:
        j = _from(scene, snap, lambda t: J.move(t, jid, **settings), {jid})
    if scene.fresing.maker.road_pick == jid != j.id:
        scene.fresing.maker.road_pick = j.id
    return j.id


def remove_junction(scene, jid: str) -> str:
    """A roundabout away; returns what is there now, in words."""
    at = tuple(junction(scene, jid).at)
    MR.remove_junction(scene, jid)
    now = J.at_point(terrain(scene), at)
    if scene.fresing.maker.road_pick == jid:
        scene.fresing.maker.road_pick = now.id if now is not None else ""
    return f"{jid} was removed" + (f": the roads cross there ({now.id})" if now is not None else "")


# ---- bridges and interchanges (task 0629e)

def make_bridge(scene, jid: str) -> str:
    """The crossing becomes a bridge; the road above is picked. Returns what to say."""
    up, down = MR.to_bridge(scene, jid)
    pick(scene, up, 0)
    return f"{up} passes over {down} on a bridge now"


def bridges_at(scene, r) -> list:
    """[(the road above, the road below)] of the bridges the road ``r`` has or lies under."""
    return [(r.id, d) for d in r.over] + [(o.id, r.id) for o in MR.roads(scene) if r.id in o.over]


def snap_middle(scene, xy, form: str = "") -> tuple:
    """Where an interchange put down at ``xy`` goes: (its middle, the motorway's direction there in degrees or None, that
    motorway's name)."""
    t = terrain(scene)
    on = I.under(t, *_xy(xy), far=12.0)
    if on is None:
        return _xy(xy), None, ""
    both = I.across(t, *_xy(xy))
    c, tg, _k = on[0].line().at(np.array([on[1]]))
    if both is not None and form not in (*I.THREE, *I.ALONE):        # (where another road crosses it: there)
        c, tg = np.array([both[4]]), both[0].line().at(np.array([both[1]]))[1]
    return (float(c[0, 0]), float(c[0, 1])), math.degrees(math.atan2(tg[0, 1], tg[0, 0])), on[0].id


def turn_to(scene, form: str, at, xy, along: float | None = None) -> float:
    """The direction (degrees) the mouse at ``xy`` asks for: along the motorway – for a trumpet towards the road that ends on
    it. On a motorway (``along``) only its own direction or the other way round."""
    drive = RL.COUNTRIES[MR.country(scene)].drive if MR.country(scene) else "right"
    a = math.degrees(math.atan2(xy[1] - at[1], xy[0] - at[0]))
    if form in I.THREE:
        a += -90.0 if drive == "right" else 90.0
    if along is not None:
        return (along if math.cos(math.radians(along - a)) >= 0 else along + 180.0) % 360.0
    return float(round(a) % 360)


def outline(form: str, at, turn: float, speed: int = 100, drive: str = "right", bigger: float = 1.0, **more) -> list:
    """The shape's edges as lines (x, y): worked out once per shape, then moved, turned and drawn ``bigger``."""
    key = (form, speed, drive, *sorted(more.items()))
    if _OUTLINE.get("key") != key:
        _OUTLINE.update(key=key, lines=I.Interchange(form=form, speed=speed, drive=drive, **more).layout().outline())
    c, s = bigger * math.cos(math.radians(turn)), bigger * math.sin(math.radians(turn))
    return [np.column_stack([at[0] + c * P[:, 0] - s * P[:, 1], at[1] + s * P[:, 0] + c * P[:, 1]])
            for P in _OUTLINE["lines"]]


_OUTLINE: dict = {}
SHAPED = ("angle", "size", "lanes", "lanes2", "width2", "top", "below", "up", "country")      # what its outline hangs on too


def outline_of(iv) -> dict:
    """``outline``'s words for an interchange."""
    return {"turn": iv.turn, "speed": iv.speed, "drive": iv.drive, **{k: getattr(iv, k) for k in SHAPED}}


def size_spot(iv) -> tuple:
    """Where the picked interchange's size is held in the view: on a slip road, where it stands furthest from both roads – near
    the middle, not out at the end of an entry, where the motorway's own dot is."""
    lay = iv.layout()
    a = [math.radians(iv.turn), math.radians(iv.turn + (90.0 if iv.form in I.ALONE else iv.angle))]
    best = None
    for s in lay.slips:
        x, y = s.xy[:, 0] - iv.at[0], s.xy[:, 1] - iv.at[1]
        off = [np.abs(x * math.sin(w) - y * math.cos(w)) for w in (a[:1] if iv.form in I.ALONE else a)]
        k = np.min(off, axis=0) - 0.05 * np.hypot(x, y)
        i = int(np.argmax(k))
        if best is None or k[i] > best[0] + 1e-6:
            best = k[i], float(s.xy[i, 0]), float(s.xy[i, 1]), float(s.h[i])
    _k, x, y, h = best
    return x, y, float(iv.plane(x, y)) + h


def place_interchange(scene, form: str, xy, turn: float = 0.0, speed: int = 100) -> tuple:
    """An interchange with its middle at ``xy`` (on a motorway: in its line). The ground is made larger where it needs it.
    Picked; returns (its id, what was done to the ground in words)."""
    t = _need(scene)
    cid = MR.country(scene)
    more = {"turn": float(turn) % 360.0, "speed": int(speed), "country": cid,
            "drive": RL.COUNTRIES[cid].drive if cid else "right"}
    iv, _on = I.planned(t, form, _xy(xy), **more)        # (refused before the ground is touched)
    b = iv.layout().box
    did = MT.make_room(scene, (b[0] - 8.0, b[1] - 8.0, b[2] + 8.0, b[3] + 8.0))
    if did:
        MR.write(scene)
    iv = MR.add_interchange(scene, form, _xy(xy), **more)
    pick(scene, iv.id)
    return iv.id, did


def change_interchange(scene, iid: str, snap: dict | None = None, **settings) -> str:
    """An interchange's settings (``core/road_interchange.move``); ``snap`` as in ``shift``. The ground is made larger where it
    needs it now; returns what was done to it in words."""
    did = ""
    if set(settings) & {"form", "speed", "turn", "at", *SHAPED}:
        b = I.trial(interchange(scene, iid), **settings).layout().box
        did = MT.make_room(scene, (b[0] - 8.0, b[1] - 8.0, b[2] + 8.0, b[3] + 8.0))
        if did:
            MR.write(scene)
    if snap is not None:
        _from(scene, snap, lambda t: I.move(t, iid, **settings), {iid})
    else:
        MR.change_interchange(scene, iid, **settings)
    return did


def remove_interchange(scene, iid: str) -> None:
    MR.remove_interchange(scene, iid)
    if scene.fresing.maker.road_pick == iid:
        scene.fresing.maker.road_pick = ""


def interchange_get(scene, setting: str, default):
    iv = picked_interchange(scene)
    if iv is None:
        return default
    if setting == "form":
        return FORMS.index(iv.form)
    if setting == "speed":
        return SPEEDS.index(iv.speed)
    if setting == "turn":
        return round(float(iv.turn), 2) % 360.0
    if setting in CHOICES:
        return CHOICES[setting].index(getattr(iv, setting))
    return float(iv.z) if setting == "height" else type(default)(getattr(iv, setting))


def interchange_set(scene, setting: str, value) -> None:
    iv = picked_interchange(scene)
    if iv is None or interchange_get(scene, setting, value) == value:
        return
    name, v = {"form": lambda: ("form", FORMS[int(value)]), "speed": lambda: ("speed", SPEEDS[int(value)]),
               "height": lambda: ("z", round(float(value), 3)), "follow": lambda: ("follow", bool(value)),
               "turn": lambda: ("turn", round(float(value), 3) % 360.0)}.get(setting, lambda: (
                   setting, CHOICES[setting][int(value)] if setting in CHOICES else value if isinstance(value, int)
                   else round(float(value), 4)))()
    if setting == "up" and v > 0.0:
        v = max(v, I.UP_MIN)                             # (0 = the country's rule; less than a lorry's height is no bridge)
    try:
        say(change_interchange(scene, iv.id, **{name: v}))
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


def _iv(setting, default):
    """A field of the picked interchange."""
    return {"get": lambda self: interchange_get(self.id_data, setting, default),
            "set": lambda self, value: interchange_set(self.id_data, setting, value)}


CHOICES = {k: tuple(v) for k, v in (("level", I.LEVELS), ("top", I.TOPS), ("below", I.Q.BELOW))}


def lanes_get(scene) -> int:
    r = picked(scene)
    return r.lanes // 2 if r is not None and r.kind == R.MOTORWAY else 2


def lanes_set(scene, n: int) -> None:
    r = picked(scene)
    if r is None or r.kind != R.MOTORWAY or lanes_get(scene) == n:
        return
    try:
        MR.set_lanes(scene, r.id, int(n))
        say("")
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


# the picked motorway interchange (the same list as the roads: ``road_pick`` holds its name)
MAKER_PROPS = {
    "interchange_form": EnumProperty(
        name="Shape", **_iv("form", 0),
        description="How the roads meet. Another shape keeps its middle and direction; the roads on its ends stay on them "
                    "where the shape has such an end",
        items=[(k.upper(), I.SHAPES[k], FORM_TIPS[k], n) for n, k in enumerate(FORMS)]),
    "interchange_speed": EnumProperty(
        name="Made for", **_iv("speed", 1),
        description="How fast the motorway is driven: faster needs longer exits and entries, wider bends and more ground",
        items=[("S80", "80 km/h", "Short exits and entries", 0), ("S100", "100 km/h", "Longer ones", 1),
               ("S120", "120 km/h", "The longest", 2)]),
    "interchange_turn": FloatProperty(
        name="Direction", min=0.0, max=360.0, precision=1, **_iv("turn", 0.0),
        description="The motorway's direction in degrees, anticlockwise from the view's X. The roads on its ends come "
                    "along"),
    "interchange_follow": BoolProperty(
        name="Follow the ground", **_iv("follow", True),
        description="Ticked: its height and slope are fitted to the ground again when you change the ground there. It goes "
                    "off when you type a height"),
    "interchange_height": units_fields.shown_in(FloatProperty(
        name="Height", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_iv("height", 0.0),
        description="The height of the ground in its middle, from which its roads go up or down. Typing one pins it there"),
        "distance"),
    "interchange_size": FloatProperty(
        name="Size", min=0.5, max=2.5, step=5, precision=2, **_iv("size", 1.0),
        description="How wide its bends are: 1 is what the speed, the angle and the heights ask for. Larger lies more easily; "
                    "smaller saves ground, and the message says when a bend or a slope is no longer allowed. In the view: drag "
                    "the dot on its slip road"),
    "interchange_angle": FloatProperty(
        name="Angle", min=30.0, max=150.0, precision=1, **_iv("angle", 90.0),
        description="The angle in degrees from the motorway to the other road. Put on two roads that cross, it takes theirs"),
    "interchange_level": EnumProperty(
        name="Height difference", **_iv("level", 0),
        description="Which road leaves the ground where they cross",
        items=[(k.upper(), w, tip, n) for n, (k, w, tip) in enumerate((
            ("auto", "As the ground asks", "The one that moves the least earth"),
            ("up", "One road goes up", "The lower road stays on the ground, the other one climbs over it"),
            ("down", "One road goes down", "The upper road stays on the ground, the other one dips under it in a cutting"),
            ("half", "Half up, half down", "One climbs half the height, the other one dips the other half")))]),
    "interchange_top": EnumProperty(
        name="On top", **_iv("top", 0),
        description="Which road passes over the other one",
        items=[("SECOND", "The other road on top", "The motorway passes under it", 0),
               ("MOTORWAY", "The motorway on top", "The other road passes under the motorway", 1)]),
    "interchange_below": EnumProperty(
        name="Room for", **_iv("below", 0),
        description="What passes under its bridges: how much height stays free there",
        items=[("ROAD", "A road below", "The country's own height for lorries", 0),
               ("RAIL", "A railway below", "7.4 m from the rails' tops to the bridge, for the overhead line", 1),
               ("WATER", "A waterway below", "Room for barges: 9.1 m", 2)]),
    "interchange_up": units_fields.shown_in(FloatProperty(
        name="Bridge height", min=0.0, max=14.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_iv("up", 0.0),
        description="From the lower road to the upper one where they cross. 0: worked out from the height that must stay free "
                    "and the thickness of the bridge"),
        "distance"),
    "interchange_lanes": IntProperty(
        name="Lanes each way", min=2, max=4, **_iv("lanes", 2),
        description="On the motorway. The motorway that goes on from its ends gets as many"),
    "interchange_lanes2": IntProperty(
        name="Lanes on the other", min=2, max=4, **_iv("lanes2", 2),
        description="Each way, on the second motorway. What goes on from its ends gets as many"),
    "interchange_width2": units_fields.shown_in(FloatProperty(
        name="Other road", min=5.0, max=20.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_iv("width2", 7.0),
        description="How wide the ordinary road over the motorway is. The road that goes on from its ends gets as wide"),
        "distance"),
    "motorway_lanes": IntProperty(
        name="Lanes each way", min=2, max=4, get=lambda self: lanes_get(self.id_data), set=lambda self, v: lanes_set(self.id_data, v),
        description="How many lanes the picked motorway has on each side. The interchanges it runs into get as many, and so does "
                    "the motorway behind them"),
}


def delete_point(scene, rid: str, i: int) -> None:
    MR.delete_point(scene, rid, i)


def toggle_pin(scene, rid: str, i: int) -> bool:
    """Pin the road's height at point ``i`` where it is now, or let it go again; returns whether it is pinned now."""
    r = road(scene, rid)
    if pinned(scene, r, i):
        MR.unpin(scene, rid, i)
        return False
    MR.pin(scene, rid, i, round(height_at(r, i), 3))
    return True


def set_kind(scene, rid: str, kind: str) -> None:
    """Another kind: its width, lines, kerbs, surface and slopes; the points, heights and joins stay."""
    MR.redress(scene, rid, **R.kind_settings(kind))


def set_kerb(scene, rid: str, on: bool) -> None:
    r = road(scene, rid)
    if on:
        MR.redress(scene, rid, kerb_h=KERB_H, walk=WALK)
    else:
        MR.redress(scene, rid, kerb_h=0.0, walk=0.0, shoulder=max(r.shoulder, SHOULDER))


COUNTRY_ORDER = ("", *RL.COUNTRIES)      # the page's Country list (props.FRMaker.road_country)


def set_country(scene, cid: str) -> str:
    """Every road, crossing and roundabout looks like the country's; returns what to say about it."""
    short = MR.set_country(scene, cid)
    return f"{_names(short)}: no room for all of it (cycle paths or wide corners)" if short else ""


def _names(ids) -> str:
    return " and ".join(ids) if len(ids) < 3 else plural(len(ids), "junction")


def town(scene, j) -> bool:
    """Has every road on the junction kerbs (cycle paths need them)?"""
    ms = J.members(terrain(scene), j)
    return bool(ms) and all(r.kerb_h > 0 for r, _i in ms)


def set_follow(scene, rid: str, on: bool) -> None:
    MR.change(scene, rid, refit=bool(on) or None, follow=bool(on))


def remove(scene, rid: str) -> None:
    MR.remove(scene, rid)
    if scene.fresing.maker.road_pick == rid:
        scene.fresing.maker.road_pick = ""


# --------------------------------------------------------------------------------------------------------------------
# the page's fields (props.FRMaker road_*): read from and written to the terrain's store, nothing kept twice

def field_get(scene, setting: str, default):
    if setting == "country":
        return COUNTRY_ORDER.index(MR.country(scene))
    r = picked(scene)
    if r is None:
        return default
    if setting == "kind":
        return R.KIND_ORDER.index(r.kind)
    if setting == "markings":
        return R.MARKINGS.index(r.markings)
    if setting == "kerb":
        return r.kerb_h > 0
    if setting == "height":
        return height_at(r, point_of(scene, r))
    return type(default)(getattr(r, setting))


def field_set(scene, setting: str, value) -> None:
    """A field changed on the page: the change, or its refusal on the message row. Blender pushes the undo step."""
    r = picked(scene)
    if (r is None and setting != "country") or field_get(scene, setting, value) == value:
        return
    try:
        if setting == "country":
            say(set_country(scene, COUNTRY_ORDER[int(value)]))
            maker_window.redraw()
            return
        if setting == "kind":
            set_kind(scene, r.id, R.KIND_ORDER[int(value)])
        elif setting == "markings":
            MR.change(scene, r.id, markings=R.MARKINGS[int(value)])
        elif setting == "kerb":
            set_kerb(scene, r.id, bool(value))
        elif setting == "cycle":
            MR.change(scene, r.id, cycle=bool(value))
        elif setting == "follow":
            set_follow(scene, r.id, bool(value))
        elif setting == "height":
            MR.pin(scene, r.id, point_of(scene, r), round(float(value), 3))
        else:
            MR.change(scene, r.id, **{setting: round(float(value), 4)})
        say("")
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


def junction_get(scene, setting: str, default):
    """The same for the picked crossing or roundabout (props.FRMaker junction_*)."""
    j = picked_junction(scene)
    if j is None:
        return default
    if setting == "kind":
        return J.KINDS.index(j.kind)
    if setting == "stops":
        return J.STOPS.index(j.stops)
    if setting == "size":
        return 2.0 * j.radius
    if setting == "height":
        return float(j.z)
    if setting == "plants":
        return j.planting != "none"
    return type(default)(getattr(j, setting))


def junction_set(scene, setting: str, value) -> None:
    j = picked_junction(scene)
    if j is None or junction_get(scene, setting, value) == value:
        return
    try:
        if setting == "kind" and int(value) == len(J.KINDS):
            say(make_bridge(scene, j.id))
            maker_window.redraw()
            return
        if setting == "kind":
            change_junction(scene, j.id, kind=J.KINDS[int(value)])
        elif setting == "stops":
            change_junction(scene, j.id, stops=J.STOPS[int(value)])
        elif setting == "size":
            change_junction(scene, j.id, radius=round(float(value) / 2.0, 4))
        elif setting == "height":
            change_junction(scene, j.id, z=round(float(value), 3))
        elif setting == "plants":
            change_junction(scene, j.id, planting="shrubs" if value else "none")
        elif isinstance(value, bool):
            change_junction(scene, j.id, **{setting: value})
        else:
            change_junction(scene, j.id, **{setting: round(float(value), 4)})
        say("")
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

def _refuse(op, exc) -> set:
    text = " ".join(str(exc).split()) or type(exc).__name__
    say(text, bad=True)
    op.report({"ERROR"}, text)
    maker_window.redraw()
    return {"CANCELLED"}


class _OnPicked:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def execute(self, context):
        try:
            say(self.work(context.scene, picked(context.scene)))
        except T.TerrainError as exc:
            return _refuse(self, exc)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_road_pick(bpy.types.Operator):
    """Picks this road, crossing or roundabout: its settings show under the list and its points show in the view. A click
    on it in the view does the same"""

    bl_idname = "fresing.road_pick"
    bl_label = "Pick a road"
    bl_options = {"REGISTER", "UNDO"}

    rid: StringProperty(name="Road", default="", options={"SKIP_SAVE", "HIDDEN"}, description="The road to pick")

    def execute(self, context):
        pick(context.scene, self.rid)
        say("")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_road_remove(_OnPicked, bpy.types.Operator):
    """Takes the picked road away: the ground comes back as it was under it. Side roads that joined it stay and end
    where they are. Ctrl+Z brings it back"""

    bl_idname = "fresing.road_remove"
    bl_label = "Remove the road"

    def work(self, scene, r) -> str:
        rid = r.id
        remove(scene, rid)
        return f"{rid} was removed"


class FRESING_OT_roundabout_remove(_OnPicked, bpy.types.Operator):
    """Takes the picked roundabout away. Its roads cross there again; roads that only ended on it end just before one
    another. Ctrl+Z brings it back"""

    bl_idname = "fresing.roundabout_remove"
    bl_label = "Remove the roundabout"

    @classmethod
    def poll(cls, context):
        j = picked_junction(context.scene) if context.scene is not None else None
        return j is not None and j.kind == "roundabout"

    def work(self, scene, _r) -> str:
        return remove_junction(scene, picked_junction(scene).id)


class FRESING_OT_interchange_remove(_OnPicked, bpy.types.Operator):
    """Takes the picked interchange away: the ground comes back as it was under it. A motorway that went on through it is one
    road again; the other roads stay and end where they are. Ctrl+Z brings it back"""

    bl_idname = "fresing.interchange_remove"
    bl_label = "Remove the interchange"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked_interchange(context.scene) is not None

    def work(self, scene, _r) -> str:
        iid = picked_interchange(scene).id
        remove_interchange(scene, iid)
        return f"{iid} was removed"


class FRESING_OT_road_bridge(_OnPicked, bpy.types.Operator):
    """Changes a bridge between two roads"""

    bl_idname = "fresing.road_bridge"
    bl_label = "Change the bridge"

    action: EnumProperty(name="What", options={"SKIP_SAVE", "HIDDEN"}, description="What to do with the bridge",
                         items=(("SWAP", "Swap", "The road below passes over the other one from now on"),
                                ("CROSSING", "Crossing", "The bridge goes: the two roads cross on the ground")))
    up: StringProperty(name="Road above", options={"SKIP_SAVE", "HIDDEN"}, description="The road on the bridge")
    down: StringProperty(name="Road below", options={"SKIP_SAVE", "HIDDEN"}, description="The road under the bridge")

    @classmethod
    def description(cls, context, properties):
        if properties.action == "SWAP":
            return (f"Turns the bridge round: {properties.down} passes over {properties.up} from now on. The ground follows. "
                    "Ctrl+Z turns it back")
        return "Takes the bridge away: the two roads cross on the ground, with a crossing. A motorway always keeps its bridge"

    def work(self, scene, _r) -> str:
        if self.action == "SWAP":
            MR.swap_bridge(scene, self.up, self.down)
            return f"{self.down} passes over {self.up} now"
        MR.to_crossing(scene, self.up, self.down)
        return f"{self.up} and {self.down} cross on the ground now"


class FRESING_OT_road_pin(_OnPicked, bpy.types.Operator):
    """Pins the road's height at this point where it is now, or lets it go again. A pinned point keeps its height when
    you change the ground; Follow the ground goes off. A right click on a point in the view does the same"""

    bl_idname = "fresing.road_pin"
    bl_label = "Pin the height"

    def work(self, scene, r) -> str:
        return pin_words(scene, r.id, point_of(scene, r))


class FRESING_OT_road_point_remove(_OnPicked, bpy.types.Operator):
    """Deletes this point: the road runs straight on from the point before it to the one after. X with the mouse over
    a point in the view does the same"""

    bl_idname = "fresing.road_point_remove"
    bl_label = "Delete the point"

    def work(self, scene, r) -> str:
        i = point_of(scene, r)
        delete_point(scene, r.id, i)
        return f"Point {i + 1} of {r.id} was deleted"


def pin_words(scene, rid: str, i: int) -> str:
    """``toggle_pin`` and what it did, in words."""
    had = road(scene, rid).follow
    if toggle_pin(scene, rid, i):
        return (f"Point {i + 1} is pinned at {_show(height_at(road(scene, rid), i))}"
                + (" – Follow the ground is off" if had and not road(scene, rid).follow else ""))
    return f"Point {i + 1} is free again"


class FRESING_MT_road_add(bpy.types.Menu):
    """The kinds of road: pick one, then click the road in the window's view"""

    bl_idname = "FRESING_MT_road_add"
    bl_label = "Add road"

    def draw(self, _context):
        for k, words, _tip, icon, _n in KIND_ITEMS:
            self.layout.operator("fresing.road_draw", text=words, icon=icon).kind = k


class FRESING_MT_interchange_add(bpy.types.Menu):
    """The shapes of a motorway interchange: pick one, then click its place in the window's view"""

    bl_idname = "FRESING_MT_interchange_add"
    bl_label = "Interchange"

    def draw(self, _context):
        self.layout.operator("fresing.interchange_fits", text="What fits here …", icon="VIEWZOOM").place = True
        for words, forms in (("Two motorways that cross", [k for k in FORMS if k not in (*I.SIDE_ROAD, *I.THREE, *I.ALONE)]),
                             ("A motorway that ends", I.THREE), ("A motorway and an ordinary road", I.SIDE_ROAD),
                             ("Beside the motorway", I.ALONE)):
            self.layout.separator()
            self.layout.label(text=words)
            for k in FORMS:
                if k in forms:
                    self.layout.operator("fresing.interchange_draw", text=I.SHAPES[k], icon=FORM_ICONS[k]).form = k


# --------------------------------------------------------------------------------------------------------------------
# drawing a road

def drawing():
    """The running Draw a road tool, or None."""
    op = OW._TOOL.get("op") if OW.running() else None
    return op if getattr(op, "bl_idname", "") in (FRESING_OT_road_draw.bl_idname, "FRESING_OT_road_draw") else None


def light(kind: str, points, bad: bool = False, base: dict | None = None) -> None:
    """The light form that follows the mouse: a road (not on the terrain) through ``points``."""
    LIGHT.update(road=None, bad=bad)
    if len(points) > 1:
        try:
            r = R.Road(**{**(base or {"id": "(light)", **R.kind_settings(kind)}), "points": tuple(map(_xy, points)),
                          "joins": ("", ""), "ends": ((), ()), "pins": ()})
            r.line()
            LIGHT["road"] = r
        except (ValueError, T.TerrainError):
            pass


def no_light() -> None:
    LIGHT.update(road=None, dots=[], bad=False, rings=[], lines=[])


class FRESING_OT_road_draw(OW._WaterTool, bpy.types.Operator):
    """Draws a road in the window's view: click along it, Enter ends it. The ground is cut and filled for it at every
    click. Start or end on another road to join it there"""

    bl_idname = "fresing.road_draw"
    bl_label = "Draw a road"
    bl_options = set()                   # no UNDO: every finished road pushes its own step (task 0565)

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, default="yard", options={"SKIP_SAVE"},
                       description="The kind of road: its width, lines, kerbs and surface. You can change them after")

    @classmethod
    def description(cls, context, properties):
        k = getattr(properties, "kind", "yard")
        return f"{TIPS.get(k, '')}. Then click along the road in the window's view; Enter ends it, Esc stops"

    def invoke(self, context, event):
        on = drawing()
        if on is not None and on is not self:            # another kind while drawing: the road being drawn gets it
            on.other_kind(context.scene, self.kind)
            return {"CANCELLED"}
        self._kind, self._pts, self._from, self._rid, self._made = self.kind, [], "", "", 0
        self._snaps = []                                 # the roads before each click that changed them
        OW._TOOL["kind"] = "ROAD"
        say("")
        no_light()
        return self.begin(context, WORDS)

    # ---- the road being drawn

    def other_kind(self, scene, kind: str) -> None:
        self._kind = kind
        if self._rid:
            try:
                set_kind(scene, self._rid, kind)
            except T.TerrainError as exc:
                self._bad(exc)
                return
        maker_window.say(f"{R.KINDS[kind].words} · {WORDS}")
        maker_window.redraw()

    def _bad(self, exc) -> None:
        text = " ".join(str(exc).split())
        say(text, bad=True)
        maker_window.say(text + (" · Backspace: back" if self._pts else "") + " · Esc stops", bad=True)
        maker_window.redraw()

    def _here(self, scene) -> bool:
        if self._rid and road(scene, self._rid) is None:
            self._rid, self._pts, self._snaps = "", [], []
        return bool(self._rid)

    def click(self, scene, p) -> None:
        """One click on the ground."""
        t = terrain(scene)
        if self._pts and math.dist(self._pts[-1], p) < NEAR:
            return
        on = J.over(t, *p)                               # task 0629d: on a crossing or roundabout = on its middle
        main = road_at(t, *p, skip={self._rid}) if on is None else None
        main = main.id if main is not None else ""
        port = I.port_near(t, *p) if on is None and not main else None
        if port is not None:                             # task 0629e: on an interchange's end
            p, main = tuple(port[0].ports()[port[1]].at), port[0].id
            if self._pts and math.dist(self._pts[-1], p) < NEAR:
                return
        if on is not None:
            p = tuple(on.at)
            if self._pts and math.dist(self._pts[-1], p) < NEAR:
                return
        if not self._pts:
            self._pts, self._from = [p], main
            at = on.id if on is not None else main
            maker_window.say((f"Starts on {at} · " if at else "") + WORDS)
            return
        snap = snapshot(scene)
        try:
            if self._rid:
                extend(scene, self._rid, p, main)
            else:
                self._rid = draw(scene, self._kind, (self._pts[0], p), self._from, main)
        except T.TerrainError as exc:
            self._bad(exc)
            return
        self._snaps.append(snap)
        self._pts.append(p)
        say("")
        if main or on is not None:
            self.done(scene)                             # it ends where it joins
            return
        maker_window.say(f"{len(self._pts)} points, {_show(road(scene, self._rid).line().length)} · {WORDS}")

    def done(self, scene) -> None:
        """The road is finished: picked, one undo step, the tool ready for the next one."""
        rid, self._rid, self._pts, self._from, self._snaps = self._rid, "", [], "", []
        no_light()
        if road(scene, rid) is None:
            return
        self._made += 1
        pick(scene, rid, 0)
        OW._push("Draw a road")
        words = problems(scene, road(scene, rid))
        say(f"Made: {label(road(scene, rid))}" + (f" – {words[0]}" if words else ""), bad=bool(words))
        maker_window.say(f"{rid} was made · click to draw another · Esc stops")
        maker_window.redraw()

    def back(self, scene) -> None:
        """Backspace: the last point goes; with two left the road goes and its first point stays."""
        if self._rid and self._snaps:                    # (as it was before the click: a crossing it made goes too)
            put_back(scene, self._snaps.pop())
            r = road(scene, self._rid)
            if r is None:
                self._rid = ""
            elif r.kind != self._kind:
                set_kind(scene, self._rid, self._kind)
        if self._pts:
            self._pts.pop()
        maker_window.say(WORDS)

    def drop(self, scene) -> None:
        """Esc: the road being drawn goes. Its objects came and went after the last undo step: one step (task 0565)."""
        if self._rid:
            put_back(scene, self._snaps[0])              # (crossings it made, and the points they put in, go too)
            OW._push("Road dropped")
        self._rid, self._pts, self._from, self._snaps = "", [], "", []
        maker_window.say("The road was dropped · " + WORDS)

    def _show_light(self, scene, mouse=None) -> None:
        t = terrain(scene)
        pts = list(self._pts) + ([mouse] if mouse is not None else [])
        light(self._kind, pts if mouse is not None else [])
        LIGHT["dots"] = OW._lifted(t, self._pts) if t is not None else []
        maker_window.redraw()

    def finish(self, how: str = "CANCELLED") -> set:
        no_light()
        return super().finish(how)

    def _stop(self, scene) -> set:
        if self._here(scene):                            # another tool, the window closed: a road that stands is kept
            self.done(scene)
        return self.finish("FINISHED" if self._made else "CANCELLED")

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or self._end_asked or terrain(scene) is None:
            return self._stop(scene)
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        self._here(scene)
        if OW._undo_key(event):
            if self._pts:
                maker_window.say("Backspace takes the last point back; Esc drops this road · " + WORDS)
                return {"RUNNING_MODAL"}
            say("")
            return {"PASS_THROUGH"}
        press = event.value == "PRESS"
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if not self._pts:
                return self.finish("FINISHED" if self._made else "CANCELLED")
            self.drop(scene)
            self._show_light(scene)
            return {"RUNNING_MODAL"}
        if event.type == "BACK_SPACE" and press:
            try:
                self.back(scene)
            except T.TerrainError as exc:
                self._bad(exc)
            self._show_light(scene)
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and press:
            if self._rid:
                self.done(scene)
            else:
                maker_window.say("A road needs 2 points · " + WORDS, bad=bool(self._pts))
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:                                    # the page, another area: the user's own clicks
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE" and press:
            self.click(scene, p)
        self._show_light(scene, p if self._pts else None)
        return {"RUNNING_MODAL"}


class FRESING_OT_roundabout_draw(OW._WaterTool, bpy.types.Operator):
    """Puts a roundabout down: click its middle in the window's view, move for its size, click again (Enter: a size that
    fits its roads). On a crossing, a side road's end or a road it snaps to it; on open ground, end roads on it later"""

    bl_idname = "fresing.roundabout_draw"
    bl_label = "Roundabout"
    bl_options = set()                   # no UNDO: the second click pushes its own step (task 0565)

    WORDS = "Click the roundabout's middle – on a crossing or a road it takes its place · Esc stops"
    SIZE = "Move for its size and click · Enter: a size that fits · Esc: another place"

    def invoke(self, context, event):
        self._at, self._made = None, 0
        OW._TOOL["kind"] = "ROUNDABOUT"
        say("")
        no_light()
        return self.begin(context, self.WORDS)

    def radius(self, p) -> float | None:
        """The size the mouse asks for; None close to the middle: one that fits."""
        d = math.dist(self._at, p)
        return None if d < 3.0 else round(2.0 * min(max(d, J.RADIUS_MIN), J.RADIUS_MAX)) / 2.0

    def _show_light(self, scene, p) -> None:
        LIGHT.update(road=None, dots=[], bad=False, rings=[])
        t = terrain(scene)
        if p is not None and t is not None:
            at, rds, name = snap_at(scene, p if self._at is None else self._at)
            size = size_for(rds, None if self._at is None else self.radius(p))
            LIGHT["rings"] = [(*at, size["radius"]), (*at, size["radius"] - size["ring"])]
            LIGHT["dots"] = OW._lifted(t, [at])
            if self._at is None:
                maker_window.say((f"On {name} · " if name else "") + self.WORDS)
            else:
                maker_window.say(f"{_show(2 * size['radius'])} across · {self.SIZE}")
        maker_window.redraw()

    def put(self, scene, radius) -> bool:
        """The roundabout, one undo step; False: refused in words, the middle is asked for again."""
        try:
            jid = place_roundabout(scene, self._at, radius)
        except T.TerrainError as exc:
            say(str(exc), bad=True)
            maker_window.say(" ".join(str(exc).split()) + " · click another middle or size · Esc stops", bad=True)
            maker_window.redraw()
            return False
        finally:
            self._at = None
            no_light()
        self._made += 1
        OW._push("Place a roundabout")
        words = problems(scene, junction(scene, jid))
        say(f"Made: {label(junction(scene, jid))}" + (f" – {words[0]}" if words else ""), bad=bool(words))
        maker_window.say(f"{jid} was made · {self.WORDS}")
        maker_window.redraw()
        return True

    def finish(self, how: str = "CANCELLED") -> set:
        no_light()
        return super().finish(how)

    def modal(self, context, event):
        scene = context.scene
        done = "FINISHED" if self._made else "CANCELLED"
        if self.gone() or self._end_asked or terrain(scene) is None:
            return self.finish(done)
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if OW._undo_key(event):
            if self._at is None:
                say("")
                return {"PASS_THROUGH"}
            return {"RUNNING_MODAL"}
        press = event.value == "PRESS"
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if self._at is None:
                return self.finish(done)
            self._at = None
            no_light()
            maker_window.say(self.WORDS)
            maker_window.redraw()
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and press:
            if self._at is not None:
                self.put(scene, None)
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:                                    # the page, another area: the user's own clicks
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE":
            if not press:
                return {"RUNNING_MODAL"}
            if self._at is not None:
                self.put(scene, self.radius(p))
                return {"RUNNING_MODAL"}
            self._at = snap_at(scene, p)[0]
        self._show_light(scene, p)
        return {"RUNNING_MODAL"}


class FRESING_OT_interchange_draw(OW._WaterTool, bpy.types.Operator):
    """Puts a motorway interchange down"""

    bl_idname = "fresing.interchange_draw"
    bl_label = "Interchange"
    bl_options = set()                   # no UNDO: the last click pushes its own step (task 0565)

    form: EnumProperty(name="Shape", items=FORM_ITEMS, default="diamond", options={"SKIP_SAVE"},
                       description="How the roads meet. You can change it after")

    @classmethod
    def description(cls, context, properties):
        f = getattr(properties, "form", "diamond")
        return (f"{FORM_TIPS[f]}. Then click its middle in the window's view – on a motorway it takes its place in that "
                "road – and once more for its direction. The ground is made larger for it where it is too small")

    def words(self) -> str:
        return f"{I.SHAPES[self._form]} · click its middle – on a motorway it goes into that road · Esc stops"

    def way(self) -> str:
        return ("Move to the side the road that ends comes from" if self._form in I.THREE else
                "Move for the motorway's direction") + " and click · Esc: another place"

    def invoke(self, context, event):
        self._form, self._at, self._along, self._made = self.form, None, None, 0
        OW._TOOL["kind"] = "INTERCHANGE"
        say("")
        no_light()
        return self.begin(context, self.words())

    def _show_light(self, scene, p) -> None:
        no_light()
        if p is not None:
            at, along, name = snap_middle(scene, p, self._form) if self._at is None else (self._at, self._along, "")
            if self._at is None:
                turn = along if along is not None else 0.0
                maker_window.say((f"On {name} · " if name else "") + self.words())
            else:
                turn = turn_to(scene, self._form, at, p, along)
                maker_window.say(f"{turn:.0f}° · {self.way()}")
            cid = MR.country(scene)
            LIGHT["lines"] = outline(self._form, at, turn, drive=RL.COUNTRIES[cid].drive if cid else "right")
            LIGHT["dots"] = OW._lifted(terrain(scene), [at])
        maker_window.redraw()

    def put(self, scene, turn: float) -> bool:
        """The interchange, one undo step; False: refused in words, the middle is asked for again."""
        maker_window.say("Making it …")
        try:
            iid, did = place_interchange(scene, self._form, self._at, turn)
        except T.TerrainError as exc:
            say(str(exc), bad=True)
            maker_window.say(" ".join(str(exc).split()) + " · click another place · Esc stops", bad=True)
            maker_window.redraw()
            return False
        finally:
            self._at = self._along = None
            no_light()
        self._made += 1
        OW._push("Place an interchange")
        words = problems(scene, interchange(scene, iid))
        say(f"Made: {label(interchange(scene, iid))}" + (f". {did}" if did else "") + (f" – {words[0]}" if words else ""),
            bad=bool(words))
        if did:
            from . import ops_maker_terrain
            ops_maker_terrain.frame_on_terrain(scene)
        maker_window.say(f"{iid} was made · Add road draws on from its ends · {self.words()}")
        maker_window.redraw()
        return True

    def finish(self, how: str = "CANCELLED") -> set:
        no_light()
        return super().finish(how)

    def modal(self, context, event):
        scene = context.scene
        done = "FINISHED" if self._made else "CANCELLED"
        if self.gone() or self._end_asked or terrain(scene) is None:
            return self.finish(done)
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if OW._undo_key(event):
            if self._at is None:
                say("")
                return {"PASS_THROUGH"}
            return {"RUNNING_MODAL"}
        press = event.value == "PRESS"
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if self._at is None:
                return self.finish(done)
            self._at = self._along = None
            no_light()
            maker_window.say(self.words())
            maker_window.redraw()
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:                                    # the page, another area: the user's own clicks
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE":
            if not press:
                return {"RUNNING_MODAL"}
            if self._at is None:
                self._at, self._along, _name = snap_middle(scene, p, self._form)
                if self._along is not None and self._form not in I.THREE:      # (the same both ways round)
                    self.put(scene, self._along)
                    return {"RUNNING_MODAL"}
            elif math.dist(self._at, p) >= 1.0:
                self.put(scene, turn_to(scene, self._form, self._at, p, self._along))
                return {"RUNNING_MODAL"}
        self._show_light(scene, p)
        return {"RUNNING_MODAL"}


# --------------------------------------------------------------------------------------------------------------------
# the Map view

MAP_COLOURS = {"yard": (0.75, 0.75, 0.78), "lane": (0.95, 0.85, 0.45), "road": (1.0, 0.62, 0.2),
               "street": (0.96, 0.96, 0.96), "track": (0.80, 0.62, 0.42), "farm": (0.68, 0.80, 0.42),
               "motorway": (0.42, 0.66, 0.95)}
_MAP: dict = {}


def edge_lines(r, step: float = 1.0) -> tuple:
    """(left edge, right edge) of a road's surface: (n, 2) points about ``step`` m apart along it."""
    L = r.line().length
    s = np.linspace(0.0, L, max(2, int(L / step) + 1))
    return r.place(s, np.full(s.shape, r.edge)), r.place(s, np.full(s.shape, -r.edge))


ISLAND = (0.42, 0.58, 0.34)              # a roundabout's island on the Map


def junction_shapes(t) -> list:
    """The crossings and roundabouts over the roads, in the same form (two lines with the fill between them): the
    carriageway round its middle in its first road's colour, a roundabout's island green."""
    out = []
    for j in J.junctions(t):
        P = J.outline(j)
        if P is None:
            continue
        ms = J.members(t, j)
        P = np.vstack([P, P[:1]])
        col = MAP_COLOURS[ms[0][0].kind] if ms else MAP_COLOURS["road"]
        out.append((col, P, np.repeat([list(j.at)], len(P), axis=0)))
        if j.kind == "roundabout":
            k = np.linspace(0.0, 2.0 * math.pi, 49)
            r = j.radius - j.ring
            C = np.column_stack([j.at[0] + r * np.cos(k), j.at[1] + r * np.sin(k)])
            out.append((ISLAND, C, np.repeat([list(j.at)], len(C), axis=0)))
    return out


def map_shapes(scene) -> list:
    """[(kind's colour, left edge, right edge)] of every road, then the crossings and roundabouts; worked out once per
    change of the ground."""
    t = terrain(scene)
    if t is None:
        return []
    key = (id(t), t.version)
    if _MAP.get("key") != key:
        _MAP.clear()
        _MAP.update(key=key, shapes=[(MAP_COLOURS[r.kind], *edge_lines(r)) for r in R.roads(t)]
                    + junction_shapes(t) + [(MAP_COLOURS["motorway"], *e) for iv in I.interchanges(t)
                                            for e in iv.layout().shapes()])
    return _MAP["shapes"]


def draw_map(scene) -> None:
    """The roads over the Map's picture (called by ``maker_map.draw_view``): filled in their kind's colour, both edges
    drawn dark."""
    shapes = map_shapes(scene)
    if not shapes:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    vp = gpu.state.viewport_get()
    line.uniform_float("viewportSize", (vp[2], vp[3]))
    for col, a, b in shapes:
        strip = [(float(x), float(y), 0.0) for pq in zip(a, b) for x, y in pq]
        flat.uniform_float("color", (*col, 0.85))
        batch_for_shader(flat, "TRI_STRIP", {"pos": strip}).draw(flat)
        line.uniform_float("lineWidth", 1.5)
        line.uniform_float("color", (0.05, 0.05, 0.05, 1.0))
        for e in (a, b):
            batch_for_shader(line, "LINE_STRIP", {"pos": [(float(x), float(y), 0.0) for x, y in e]}).draw(line)
    gpu.state.blend_set("NONE")


CLASSES = (FRESING_OT_road_pick, FRESING_OT_road_remove, FRESING_OT_road_pin, FRESING_OT_road_point_remove,
           FRESING_OT_road_draw, FRESING_MT_road_add, FRESING_OT_roundabout_draw, FRESING_OT_roundabout_remove,
           FRESING_OT_interchange_draw, FRESING_OT_interchange_remove, FRESING_MT_interchange_add, FRESING_OT_road_bridge)
