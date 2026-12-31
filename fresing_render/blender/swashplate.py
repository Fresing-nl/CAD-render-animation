"""A helicopter's swashplate set up from five clicks (task 0857g): housing, mast, tilting ring, turning ring, one blade.

The numbers are ``core/swashplate.py``, the solver is the closed rings' (``loops.py``); here:

- **finding** (``find``): from the shapes alone, in the CAD pose – the ball the rings tilt on, the cylinders under the lower
  ring (``platforms.Finder``), the pitch links with the blade each one holds, the scissor links, what keeps the lower ring from
  turning. Each find is a row; what is not certain gets no tick and a reason;
- **making** (``set_up``): four joints of the user (``core.KEYS``: all blades, two tilts, the rotor), the joints a closed ring
  works out (a turn per blade, the scissor's two halves, the rings' turn), rods and cylinders with ball ends, and the ring's ties. So poses,
  steps, lead motions, Build and the queue need nothing new, and nothing runs while playing;
- **the sliders** (``set_value``): stop at the last place every link and cylinder reaches.

The text of one (``data``, and ``made`` = what it was made from). Points and directions are in the housing's own coordinates
as drawn; parts by their id:
{"rows": [row …], "extra": [ids the user added to the rows], "also": {body: [ids the user added]}, "move": {body: [ids of what moves]}, "front", "notes", "c": the point it
tilts about, "mast": [point, direction], "ring": the turning ring's own direction}; body = "mast", "tilt", "turn", "blade".
A row has "k", "name", "parts" (ids to show), "use", "why", "bad" (it cannot be ticked: something is missing) and by kind:
  BALL     "p"                                                       LEG   as a platform's leg (``platforms.py``)
  LINK     "rod", "on" [part of the ring, part of the blade], "p" [its two balls], "blade" (what moves), "hub", "axis"
  SCISSOR  the hub takes the turning ring along;   HOLD  the housing keeps the lower ring from turning – both: "upper", "lower"
           (what moves), "ground", "h1" / "h2" (the two hinges), "on" [part with the ball, part of the ring], "p", "r"
  PIN      "on" [part of the ring, part of the housing], "p", "seat", "along", "r": a pin in a slot keeps the ring from turning"""

from __future__ import annotations

import copy
import json
import math
import uuid

import bpy
import numpy as np
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import loops as L
from ..core import swashplate as S
from ..core.words import plural
from . import ball_pick, build, cylinders, joints, logic, loops, platforms as PL
from .props import _row_shows

TAG = "fr_swash"                    # on a joint's motion: "<uid>:<key>"
SAID: dict = {}                     # uid -> why its slider stopped (until the next one that does not)
PICKS = ("house", "mast", "tilt", "turn", "blade")
PICK_WORDS = {"house": "the housing", "mast": "the mast", "tilt": "the tilting ring", "turn": "the turning ring", "blade": "the blade"}
BODIES = ("mast", "tilt", "turn", "blade")
NEAR = 0.25                         # x the ring's size: how far round it its links are looked for
GONE = "A part you clicked is no longer in the model: click it again"
_uid, _label, _natural, _objects, _objs = PL._uid, PL._label, PL._natural, PL._objects, PL._objs


# ------------------------------------------------------------------------------------------------ the settings

def _slider(key: str) -> dict:
    def get(self):
        return get_value(self.id_data, self, key)

    def set_(self, value):
        set_value(self.id_data, self, key, value)
    return {"get": get, "set": set_, "options": {"SKIP_SAVE"}}


def _front_get(self):
    return list(S.FRONTS).index(draft(self)["front"])


def _front_set(self, value):
    d = draft(self)
    d["front"] = list(S.FRONTS)[value]
    self.data = _text(d)


def _renamed(self, _context):
    want = unique_name(self.id_data, self.name.strip() or "Swashplate", skip=self)
    if want != self.name:
        self["name"] = want


class FRSwashplate(bpy.types.PropertyGroup):
    """A swashplate (the text in ``data`` / ``made``: the module's docstring)."""
    name: StringProperty(name="Name", default="Swashplate", update=_renamed,
                         description="The swashplate's name. Its joints are called after it when they are made")
    uid: StringProperty(default="")
    house: PointerProperty(type=bpy.types.Object, description="The part that stands still under the rings")
    mast: PointerProperty(type=bpy.types.Object, description="The part that turns the rotor")
    tilt: PointerProperty(type=bpy.types.Object, description="The lower ring: it tilts and does not turn")
    turn: PointerProperty(type=bpy.types.Object, description="The upper ring: it turns with the rotor")
    blade: PointerProperty(type=bpy.types.Object, description="One blade, or the grip that holds it")
    ids: StringProperty(default="", description="The clicked parts' ids")
    data: StringProperty(default="", description="The swashplate's set-up: what was found, what rides along, its front")
    made: StringProperty(default="", description="The set-up its joints were made from; empty = not made yet")
    strokes: StringProperty(default="", description="The strokes its limits were worked out from")
    front: EnumProperty(
        name="Front", options={"SKIP_SAVE"}, get=_front_get, set=_front_set,
        description="Which way the helicopter's front looks in the model: Tilt back / forward puts that side up or down",
        items=[("+X", "+X", "The front looks along the model's X axis", "", 0),
               ("-X", "−X", "The front looks against the model's X axis", "", 1),
               ("+Y", "+Y", "The front looks along the model's Y axis", "", 2),
               ("-Y", "−Y", "The front looks against the model's Y axis", "", 3)])
    height: FloatProperty(name="All blades", unit="LENGTH", step=1, precision=3, **_slider("height"),
                          description="Raises and lowers both rings along the mast: every blade turns by the same angle "
                                      "(collective). It stops where the first link or cylinder reaches no further")
    tilt_y: FloatProperty(name="Tilt back / forward", subtype="ANGLE", step=50, precision=1, **_slider("tilt_y"),
                          description="Tilts the rings: plus puts the front down, minus puts it up. Each blade then turns up "
                                      "and down once per turn of the rotor (cyclic)")
    tilt_x: FloatProperty(name="Tilt left / right", subtype="ANGLE", step=50, precision=1, **_slider("tilt_x"),
                          description="Tilts the rings: plus puts the right side down, minus the left side. Each blade then "
                                      "turns up and down once per turn of the rotor (cyclic)")
    rotor: FloatProperty(name="Rotor", subtype="ANGLE", step=500, precision=1, **_slider("rotor"),
                         description="Turns the mast with the blades, the upper ring and the links. In an animation use a Run "
                                     "motor step on this joint")


SCENE_PROPS = {
    "swashplates": CollectionProperty(type=FRSwashplate),
    "swashplates_index": IntProperty(name="Swashplate", default=0, **_row_shows("swashplates", "swashplates_index"),
                                     description="Which swashplate the page shows"),
}


# ------------------------------------------------------------------------------------------------ the list

def swashplates(scene):
    return scene.fresing.swashplates


def active(scene):
    s = scene.fresing
    return s.swashplates[s.swashplates_index] if 0 <= s.swashplates_index < len(s.swashplates) else None


def by_uid(scene, uid: str):
    return next((i for i in swashplates(scene) if i.uid == uid), None)


def empty() -> dict:
    return {"rows": [], "also": {}, "extra": [], "move": {}, "front": "+X", "notes": [], "c": [0, 0, 0], "mast": [[0, 0, 0], [0, 0, 1]],
            "ring": [0, 0, 1]}


def _load(text: str) -> dict:
    try:
        d = json.loads(text) if text else {}
    except ValueError:
        d = {}
    return {**empty(), **d} if isinstance(d, dict) else empty()


_text = PL._text


def draft(item) -> dict:
    return _load(item.data)


def made(item) -> dict:
    return _load(item.made)


def is_made(item) -> bool:
    return bool(item.made)


def used(d: dict, *kinds) -> list:
    return [r for r in d["rows"] if r["use"] and r["k"] in kinds]


def _ids(r: dict) -> list:
    """Every part id of a row (what has to be there for it to work)."""
    return [u for k in ("parts", "b", "s", "rod", "blade", "upper", "lower", "on") for u in r.get(k, ())] + \
        [r[k] for k in ("hub", "ground") if r.get(k)]


def _numbers(r: dict) -> list:
    return [np.ravel(r[k]).astype(float) for k in ("p", "axis", "h1", "h2", "seat", "along") if r.get(k) and r["k"] != "LEG"]


def _core(d: dict) -> tuple:
    """What of a text the joints depend on, without the numbers."""
    return (tuple((r["k"], tuple(_ids(r))) for r in d["rows"] if r["use"]), d["front"],
            tuple(tuple(d["move"].get(b, ())) for b in ("ball", *BODIES)))


def _same(a: dict, b: dict) -> bool:
    """The same set-up on the same places?"""
    if _core(a) != _core(b):
        return False
    near = lambda p, q: np.abs(np.ravel(p).astype(float) - np.ravel(q).astype(float)).max() < 1e-5       # noqa: E731
    return near(a["c"], b["c"]) and near(a["mast"][1], b["mast"][1]) and near(a["ring"], b["ring"]) and all(
        near(x, y) for r, q in zip((r for r in a["rows"] if r["use"]), (r for r in b["rows"] if r["use"]))
        for x, y in zip(_numbers(r), _numbers(q)))


def is_stale(item) -> bool:
    return is_made(item) and not _same(draft(item), made(item))


def unique_name(scene, base: str, skip=None) -> str:
    names = {r.name for r in swashplates(scene) if skip is None or r != skip}
    n, out = 2, base
    while out in names:
        out, n = f"{base} {n}", n + 1
    return out


def picked(item) -> bool:
    return item is not None and all(getattr(item, k) is not None for k in PICKS)


# ------------------------------------------------------------------------------------------------ what belongs to one

def joints_of(scene, item) -> dict:
    """{key: joint}: ``core.KEYS`` and what the ring works out ("twist", "turn", "s0u", "s0l", "b0" …)."""
    out, head = {}, item.uid + ":"
    for j in scene.fresing.joints:
        t = j.motion.get(TAG) if j.motion is not None else None
        if t and str(t).startswith(head):
            out[str(t)[len(head):]] = j
    return out


def of_joint(scene, j):
    t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
    return by_uid(scene, t.partition(":")[0]) if t else None


def moved_objs(scene, item) -> list:
    if is_made(item):
        return [o for j in joints_of(scene, item).values() for o in joints.members(j)]
    return [o for o in (getattr(item, k) for k in PICKS[1:]) if o is not None]


def _cylinder(scene, by: dict, uids):
    for u in uids:
        c = cylinders.cylinder_of_object(scene, by[u]) if u in by else None
        if c is not None and cylinders.is_valid(c):
            return c
    return None


def rods_of(scene, item) -> list:
    """The pitch links and cylinders of its rows."""
    by = _objects(scene)
    got = [_cylinder(scene, by, r["rod"] if r["k"] == "LINK" else r["b"]) for r in used(made(item), "LINK", "LEG")]
    return [c for c in got if c is not None]


def problem(scene, item) -> str:
    """'' when its sliders work, else why not."""
    if not picked(item):
        return GONE if is_made(item) else "Not set up yet"
    if not is_made(item):
        return "Not set up yet"
    if is_stale(item):
        return "Changed: press Set it up again"
    have = joints_of(scene, item)
    gone = [k for k in S.KEYS if k not in have]
    if gone:
        return f"Its joint '{S.WORDS[gone[0]]}' is gone: press Set it up again"
    if len(rods_of(scene, item)) != len(used(made(item), "LINK", "LEG")):
        return "One of its links or cylinders is gone: press Set it up again"
    p = loops.plan(scene)
    if p.ring_of(have["height"].name) is None:
        return (p.problem or "Its closed ring is open") + ": press Set it up again"
    for k in S.KEYS:
        if loops.is_worked(have[k]):
            return f"'{have[k].name}' is worked out by its closed ring now: make it yours again in 4 Motion > Closed rings"
        if have[k].follows:
            return f"'{have[k].name}' follows '{have[k].follows}': move that joint"
    return ""


# ------------------------------------------------------------------------------------------------ finding the parts

class Look:
    """One look at the shown parts. World coordinates of the CAD pose."""

    def __init__(self, scene, item, old: dict):
        self.scene, self.item, self.old = scene, item, old
        self.F = F = PL.Finder(scene, item.house, item.tilt)
        self.pick = {k: getattr(item, k) for k in PICKS}
        by = self.by = _objects(scene)
        self.also = {b: [u for u in old["also"].get(b, ()) if u in by] for b in BODIES}
        others = lambda k: {o.name for n, o in self.pick.items() if n != k}                             # noqa: E731
        self.side = {k: set(F.parts(F.climb(o, others(k)))) for k, o in self.pick.items()}
        for b, us in self.also.items():
            for u in us:
                self.side[b] |= F.parts(by[u])
        self.auto: list = []                                       # what the hub's links showed to turn with the mast
        self.notes: list = []
        self.mast = self._mast()
        self.z = self.mast[1]

    # -- shapes
    def lines(self, ob) -> list:
        """The part's different round lines: rows (point, direction, radius)."""
        axes = np.asarray(ob.data.get("fr_axes", ()), float).reshape(-1, 7)
        ln = PL._axis_lines(ob)
        return S.distinct(np.hstack((ln, axes[:, 6:7] * ball_pick._scale(logic.world(ob))))) if len(ln) else []

    def meets(self, a, b, p, d) -> bool:
        """Do the two parts overlap along the line?"""
        (a0, a1), (b0, b1) = ((float(t.min()), float(t.max())) for t in ((PL._points(o) - p) @ d for o in (a, b)))
        return a1 > b0 - 1e-4 and b1 > a0 - 1e-4

    def on_line(self, ob, p, d, never) -> list:
        """The other parts with a round face on this line, beside ``ob`` on it."""
        return [w for w in self.F.on_line(p, d) if w != ob and w.name not in never
                and any(S.same_line(p, d, v[:3], v[3:6]) for v in self.lines(w)) and self.meets(ob, w, p, d)]

    def _mast(self) -> tuple:
        """(a point, the direction) of the line the mast turns about."""
        P = self.pick
        best = None
        for ln in self.lines(P["mast"]):
            n = sum(any(S.same_line(ln[:3], ln[3:6], v[:3], v[3:6]) for v in self.lines(P[k])) for k in ("house", "tilt", "turn"))
            if n and (best is None or (n, ln[6]) > best[0]):
                best = (n, ln[6]), ln
        if best is None:
            raise RuntimeError(f"'{_label(P['mast'])}' has no round face on one line with the housing or the rings: click the shaft "
                               "that turns the rotor")
        p, d = best[1][:3], S.unit(best[1][3:6])
        up = PL._middle(P["blade"]) - PL._middle(P["house"])
        if (d[2] if abs(d[2]) > 0.1 else d @ up) < 0:                       # up; a mast that lies: from the housing to the blades
            d = -d
        return p, d

    # -- the rows
    def row(self, k: str, name: str, parts, why: str = "", bad: bool = False, **more) -> dict:
        return {"k": k, "name": name, "parts": [_uid(o) for o in parts], "use": not why, "why": why, "bad": bad, **more}

    def balls_in(self, side: str) -> list:
        """[(part, its ball, the part of ``side`` it sits in, in a socket of its own size)]"""
        F = self.F
        lo, hi = (np.array(v, float) for v in build.world_bounds([self.pick[side]]))
        pad = NEAR * float(np.linalg.norm(hi - lo))
        lo, hi = lo - pad, hi + pad
        extra = {n for u in self.old.get("extra", ()) if u in self.by for n in F.parts(self.by[u])}
        out, taken = [], {o.name for o in self.pick.values()}
        for i, x in enumerate(F.shown.obs):
            if x.name in taken or not (x.name in extra or np.all((F.shown.lo[i] <= hi) & (F.shown.hi[i] >= lo))):
                continue
            for ball in F.balls_of(x):
                if x.name not in extra and (np.any(ball.centre < lo) or np.any(ball.centre > hi)):
                    continue
                if S.off(ball.centre, *self.mast)[0] < 1e-3:                          # the ball the rings tilt on
                    continue
                sock, own = F.seat(ball, [x])
                if sock is not None and sock != x and sock.name in self.side[side]:
                    out.append((x, ball, sock, own))
        return out

    def centre(self) -> dict:
        """The ball the lower ring tilts on."""
        F, ring = self.F, self.pick["tilt"]
        for b in sorted(F.balls_of(ring), key=lambda b: -b.radius):
            p = np.asarray(b.centre, float)
            if S.off(p, *self.mast)[0] > 1e-3:
                continue
            for o in F.shown.at(p, [ring], movers=True):
                if ball_pick.B.partner(p, b.radius, F.balls_of(o)) >= 0:
                    fixed = next((k for k in ("house", "mast") if o.name in self.side[k]), "")
                    if fixed:
                        self.notes.append(f"The ball the rings tilt on belongs to {PICK_WORDS[fixed]}: it stays where it is while "
                                          "All blades moves the rings")
                    self.ball = None if fixed else o
                    return self.row("BALL", _label(o), [o], p=p)
        for u in self.old.get("extra", ()):                       # a ball part the user clicked, with nothing round it that fits
            for part in ball_pick.parts_of([self.by[u]]) if u in self.by else ():
                for b in F.balls_of(part):
                    if S.off(b.centre, *self.mast)[0] < 1e-3:
                        self.ball = part
                        return self.row("BALL", _label(part), [part], p=np.asarray(b.centre, float))
        self.ball = None
        p = S.foot(*self.mast, PL._middle(ring))
        return self.row("BALL", "The middle of the lower ring", [ring],
                        "No ball was found inside the lower ring: it tilts about its own middle, on the mast's line", True, p=p)

    def scissor(self, x, ball, sock, k: str) -> dict | None:
        """The two hinged links from a ball in a ring to the hub (SCISSOR) or the housing (HOLD)."""
        ground = "mast" if k == "SCISSOR" else "house"
        never = {self.pick["tilt"].name, self.pick["turn"].name, sock.name}
        p, best = np.asarray(ball.centre, float), None
        for a in self.lines(x):
            if S.off(p, a[:3], a[3:6])[0] < ball.radius:                             # its own round shank
                continue
            for w in self.on_line(x, a[:3], a[3:6], never):
                if w.name in self.side[ground] and w != self.pick[ground] and not self._swings(w, x, a, never):
                    continue
                for b in self.lines(w):
                    if S.same_line(a[:3], a[3:6], b[:3], b[3:6]) or abs(a[3:6] @ b[3:6]) < 0.999:
                        continue
                    for g in self.on_line(w, b[:3], b[3:6], never | {x.name}):
                        sure = g.name in self.side[ground]
                        turns = any(S.same_line(*self.mast, v[:3], v[3:6]) for v in self.lines(g))
                        if best is None or (sure, turns) > best[0]:
                            best = (sure, turns), a, b, w, g
        if best is None:
            return None
        (sure, turns), a, b, w, g = best
        why = "" if sure or (turns and k == "SCISSOR") else (
            f"It hinges on '{_label(g)}', which is not known to " + ("turn with the mast" if k == "SCISSOR" else "stand still"))
        if turns and not sure and k == "SCISSOR":
            self.takes_along(g)
        mid = lambda ln: S.foot(ln[:3], ln[3:6], p)                                                    # noqa: E731
        return self.row(k, f"{_label(w)} + {_label(x)}", [w, x], why, parts_=[w, x], ground=_uid(g), on=[_uid(x), _uid(sock)], p=p,
                        h1=[mid(b), b[3:6]], h2=[mid(a), a[3:6]], r=float(ball.radius))

    def _swings(self, w, x, a, never) -> bool:
        """Has ``w`` a second hinge beside the one it shares with ``x``? (It is drawn in the ground's own sub-assembly.)"""
        return any(not S.same_line(a[:3], a[3:6], b[:3], b[3:6]) and abs(a[3:6] @ b[3:6]) > 0.999
                   and self.on_line(w, b[:3], b[3:6], never | {x.name}) for b in self.lines(w))

    def takes_along(self, ob) -> None:
        """``ob`` turns with the mast."""
        if ob.name not in self.side["mast"]:
            self.auto.append(ob)
            self.side["mast"] |= self.F.parts(ob)

    def pin(self) -> dict | None:
        """A pin or ball of the lower ring between two flat faces of something that stands still."""
        F, z = self.F, self.z
        moving = self.side["turn"] | self.side["mast"] | self.side["blade"] | self.side["tilt"] | self.taken
        for ring in [self.pick["tilt"]] + [o for o in F.shown.obs if o.name in self.side["tilt"] and o != self.pick["tilt"]]:
            spots = [(np.asarray(b.centre, float), b.radius) for b in F.balls_of(ring) if S.off(b.centre, *self.mast)[0] > 1e-3]
            for ln in self.lines(ring):
                if abs(ln[3:6] @ z) < 0.1 and S.apart(ln[:3], ln[3:6], *self.mast) < 0.5 * ln[6] + 1e-3:
                    t = (PL._points(ring) - ln[:3]) @ ln[3:6]
                    spots += [(ln[:3] + ln[3:6] * e, ln[6]) for e in (float(t.min()) + ln[6], float(t.max()) - ln[6])]
            for p, r in spots:
                for o in F.shown.at(p, [ring], reach=2 * r, movers=True):
                    if o.name in moving:
                        continue
                    sides = S.slot_side(p, r, self.triangles(o), z)
                    if S.in_slot(sides):
                        why = "" if o.name in self.side["house"] or F._same_mover(o, self.pick["house"]) else \
                            f"Its slot is in '{_label(o)}', which is not known to stand still"
                        return self.row("PIN", f"Pin in the slot of '{_label(o)}'", [ring, o], why, on=[_uid(ring), _uid(o)], p=p,
                                        seat=sides[0][0], along=sides[0][1], r=float(r))
        return None

    def triangles(self, ob) -> np.ndarray:
        me = ob.data
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", lv)
        return PL._points(ob)[lv].reshape(-1, 3, 3) if len(lv) == 3 * len(me.polygons) else np.zeros((0, 3, 3))

    # -- the blades
    def blades(self, links: list) -> list:
        """The rows of the pitch links with the blade each one holds: ``links`` = [(rod objects, part of the ring, its ball,
        the other part, its ball)]."""
        F, B = self.F, self.pick["blade"]
        never = {self.pick[k].name for k in ("house", "mast", "tilt", "turn")} | self.side["mast"] | self.taken
        horns = {g[3].name for g in links}
        tops = [F.climb(g[3], (never | horns) - {g[3].name}) for g in links]
        parts = [set(F.parts(t)) for t in tops]
        axes = [self.feather(p, set().union(*(q for q in parts if q is not p)) | self.taken) for p in parts]
        R = S.frame(self.z, self.old["front"])
        angle = [S.azimuth(g[4], self.mast[0], R) for g in links]
        # the clicked blade: the one whose own parts hold it, else the one it points along
        first = next((i for i, p in enumerate(parts) if B.name in p), -1)
        extra = [self.by[u] for u in self.also["blade"]]
        if first < 0 and links:
            v = PL._middle(B) - self.mast[0]
            out = [(a[1] if a is not None else np.zeros(3)) @ v for a in axes]
            first = int(np.argmax(out))
            extra.insert(0, F.climb(B, never | set().union(*parts)))
        order = sorted(range(len(links)), key=lambda i: (angle[i] - angle[first]) % (2 * math.pi - 1e-6))
        rows = []
        for n, i in enumerate(order):
            objs, on, p, horn, q = links[i]
            why, bad = "", False
            move = [tops[i]]
            for e in extra:
                got = [e] if i == first else self.same_ones(e, angle[i] - angle[first])
                move += [o for o in got if o.name not in parts[i]]
                if not got:
                    why = f"The same part as '{_label(e)}' was not found at this blade"
            a = axes[i]
            if a is None:
                a = self.feather({o.name for m in move for o in ball_pick.parts_of([m])}, self.taken)
            if horn.name in self.side["house"]:
                why, bad = f"Its other ball sits in the housing's '{_label(horn)}', not in a blade", True
            elif a is None:
                why, bad = f"'{_label(horn)}' shares no round line with the hub: nothing says what this blade turns about", True
            elif a[3]:
                why = why or a[3]
            rows.append(self.row("LINK", _label(objs[0]), objs, why, bad, rod=[_uid(o) for o in objs], on=[_uid(on), _uid(horn)],
                                 p=[p, q], blade=[_uid(o) for o in move], n=n + 1,
                                 hub=_uid(a[2]) if a is not None else "", axis=[a[0], a[1]] if a is not None else []))
        k = S.missing_blades(angle)
        if k:
            self.notes.append(f"{plural(k, 'blade')} more would fit in the round, but no pitch link with two balls was found there")
        return rows

    def feather(self, names: set, never: set):
        """The line a blade turns about: (its point nearest to the mast, the direction outwards, the part of the hub it turns in,
        why it is not certain) or None."""
        best = None
        obs = [self.scene.objects[n] for n in sorted(names)]
        for ob in obs:
            for ln in self.lines(ob):
                p, d = ln[:3], ln[3:6]
                if abs(d @ self.z) > 0.5:
                    continue
                for w in self.on_line(ob, p, d, names | never):
                    sure = w.name in self.side["mast"]
                    turns = any(S.same_line(*self.mast, v[:3], v[3:6]) for v in self.lines(w))
                    key = (not sure, not turns, round(S.apart(p, d, *self.mast), 4), -ln[6])
                    if best is None or key < best[0]:
                        best = key, p, d, w
        if best is None:
            return None
        (loose, stands, *_k), p, d, w = best
        mid = np.mean([PL._middle(o) for o in obs], axis=0)
        n = np.cross(d, self.z)                                        # the point nearest to the mast's line
        n2 = np.cross(self.z, n)
        o = p + d * float(((self.mast[0] - p) @ n2) / (d @ n2))
        d = d if d @ (mid - self.mast[0]) >= 0 else -d
        why = ""
        if loose and not stands:
            self.takes_along(w)
        elif loose:
            why = f"It turns in '{_label(w)}', which is not known to turn with the mast. If it does: add it on step 2"
        return o, d, w, why

    def same_ones(self, ob, angle: float) -> list:
        """The parts that are ``ob`` turned round the mast by ``angle``; [] when one of them is missing."""
        F = self.F
        M = S.round_mast(self.mast[0], self.z, angle)
        out = []
        for part in ball_pick.parts_of([ob]):
            pts = PL._points(part) @ M[:3, :3].T + M[:3, 3]
            lo, hi = pts.min(0), pts.max(0)
            tol = 5e-4 + 0.01 * float(np.linalg.norm(hi - lo))
            hit = np.nonzero(np.all((np.abs(F.shown.lo - lo) < tol) & (np.abs(F.shown.hi - hi) < tol), axis=1))[0]
            if not len(hit):
                return []
            out.append(F.shown.obs[min(hit, key=lambda i: float(np.abs(F.shown.lo[i] - lo).sum() + np.abs(F.shown.hi[i] - hi).sum()))])
        return out

    # -- all of it
    def all(self) -> dict:
        F, P = self.F, self.pick
        rows = [self.centre()]
        self.taken: set = set(F.parts(self.ball)) if self.ball is not None else set()      # the parts of what was found
        legs, seen = [], set()
        hinged = []
        for x, ball, sock, own in self.balls_in("tilt"):
            g = F.leg(x, ball, sock, own)
            if g is None:
                hinged.append((x, ball, sock, "HOLD"))
            elif frozenset((g["x"].name, g["w"].name)) not in seen:
                seen.add(frozenset((g["x"].name, g["w"].name)))
                legs.append(g)
        self.taken |= {o.name for g in legs for o in (g["x"], g["w"])}
        links, seen = [], set()
        for x, ball, sock, _own in self.balls_in("turn"):
            objs, ends = ball_pick.rod_ends(self.scene, x, F.shown)
            if objs is None:
                hinged.append((x, ball, sock, "SCISSOR"))
                continue
            key = frozenset(o.name for o in objs)
            other = [e for e in ends if e[2].name not in self.side["turn"]]
            if key in seen or len(other) != 1:
                continue
            seen.add(key)
            mine = next(e for e in ends if e is not other[0])
            links.append((objs, mine[2], np.asarray(mine[0], float), other[0][2], np.asarray(other[0][0], float)))
        self.taken |= {n for g in links for o in g[0] for n in F.parts(o)}
        swings: list = []
        for h in hinged:
            r = self.scissor(*h)
            if r is not None and not any({o.name for o in r["parts_"]} & {o.name for o in q["parts_"]} for q in swings):
                swings.append(r)
        self.taken |= {o.name for r in swings for o in r["parts_"]}
        rows += [dict(F.write(g, ({o.name for g in legs for o in (g["sock"], g["foot"])} | self.taken
                                  | {o.name for o in P.values()}) - {g["x"].name, g["w"].name}), k="LEG", bad=False) for g in legs]
        for r in rows[1:]:
            r["parts"] = r["b"] + r["r"] + r["s"]
        rows += self.blades(links)
        for r in swings:                                               # each half with the bolts and bushes of its sub-assembly
            w, x = r.pop("parts_")
            known = (self.taken | self.side["mast"] | {o.name for o in P.values()} | {self.by[u].name for u in (r["ground"], *r["on"])})
            r["upper"], r["lower"] = [_uid(F.climb(w, known - {w.name}))], [_uid(F.climb(x, known - {x.name}))]
        keep = [r for r in swings if r["k"] == "HOLD"]
        pin = self.pin()
        if pin is not None:
            keep.append(pin)
        if pin is not None and any(r["use"] for r in keep[:-1]):
            pin["use"], pin["why"] = False, "One is enough: the scissor link keeps the ring from turning already"
        rows += [r for r in swings if r["k"] == "SCISSOR"] + keep
        if not any(r["k"] == "SCISSOR" for r in rows):
            self.notes.append("No scissor link was found between the mast and the upper ring: the ring simply turns with the rotor")
        if not keep:
            self.notes.append("Nothing was found that keeps the lower ring from turning (a pin in a slot, a scissor link): it is "
                              "simply kept from turning")
        return self.finish(rows)

    def finish(self, rows: list) -> dict:
        """The text: names, ticks the user changed, what moves, everything in the housing's own coordinates."""
        F, P = self.F, self.pick
        order = {"BALL": 0, "LEG": 1, "LINK": 2, "SCISSOR": 3, "HOLD": 4, "PIN": 5}
        rows.sort(key=lambda r: (order[r["k"]], r.get("n", 0), _natural(r["name"])))
        was = {(r["k"], frozenset(r["parts"])): r for r in self.old["rows"]}
        W = logic.world(P["house"]).inverted()
        turn = W.to_3x3().normalized()
        pt = lambda p: [round(float(v), 9) for v in W @ Vector(p)]                                      # noqa: E731
        way = lambda d: [round(float(v), 12) for v in (turn @ Vector(d)).normalized()]                  # noqa: E731
        for r in rows:
            r.pop("n", None)
            o = was.get((r["k"], frozenset(r["parts"])))
            if o is not None:
                r["mine"] = o.get("mine", False)
                r["use"] = o["use"] and not r["bad"] if o["why"] == r["why"] else r["use"]
            elif not r["use"] and not r["bad"] and any(self.F.parts(self.by[u]) & {n for q in r["parts"] for n in self.F.parts(
                    self.by[q])} for u in self.old.get("extra", ()) if u in self.by):
                r["use"] = True                                        # the user clicked it: it is the one
            if r["k"] == "LINK":
                r["p"] = [pt(p) for p in r["p"]]
                r["axis"] = [pt(r["axis"][0]), way(r["axis"][1])] if r["axis"] else []
            elif r["k"] != "LEG":
                r["p"] = pt(r["p"])
            for k in ("h1", "h2"):
                if k in r:
                    r[k] = [pt(r[k][0]), way(r[k][1])]
            if r["k"] == "PIN":
                r["seat"], r["along"] = pt(r["seat"]), way(r["along"])
        known = {self.by[u].name for r in rows for u in _ids(r) if u in self.by} | {o.name for o in P.values()} | self.taken
        move = {}
        for b in ("tilt", "turn", "mast"):
            objs = [F.climb(P[b], known - {P[b].name} - (set(o.name for o in self.auto) if b == "mast" else set())
                            - {self.by[u].name for u in self.also[b]})]
            if b == "mast":
                objs += [F.climb(o, known - {o.name}) for o in self.auto]
            objs += [self.by[u] for u in self.also[b]]
            for r in rows:                                             # a bracket of its own that a ball or hinge sits in
                if b in ("tilt", "turn") and r["k"] in (("LEG", "HOLD") if b == "tilt" else ("LINK", "SCISSOR")):
                    objs.append(self.by[r["on"][0 if r["k"] == "LINK" else 1]])
                elif b == "mast" and r["use"] and r["k"] in ("LINK", "SCISSOR"):
                    objs.append(self.by[r["hub"] if r["k"] == "LINK" else r["ground"]])
            out: list = []
            for o in objs:
                if not any(o == q or joints._is_cad_ancestor(q, o) for q in out):
                    out = [q for q in out if not joints._is_cad_ancestor(o, q)] + [o]
            move[b] = [_uid(o) for o in out]
        move["ball"] = [] if self.ball is None else [_uid(F.climb(self.ball, known - {self.ball.name}))]
        ring = next((v[3:6] for v in self.lines(P["turn"]) if any(
            S.same_line(v[:3], v[3:6], q[:3], q[3:6]) for q in self.lines(P["tilt"])) and abs(v[3:6] @ self.z) > 0.8), self.z)
        ring = ring if ring @ self.z > 0 else -ring
        c = next(r["p"] for r in rows if r["k"] == "BALL")
        return dict(self.old, rows=rows, move=move, also=self.also, notes=self.notes, c=c, ring=way(ring),
                    mast=[pt(self.mast[0]), way(self.z)])


def _check_picks(scene, item) -> None:
    seen = {}
    for k in PICKS:
        o = getattr(item, k)
        if o.get(build.PROP_KIND) != "part":
            raise RuntimeError(f"'{_label(o)}' is a sub-assembly: click one part of it")
        if o.name in seen:
            raise RuntimeError(f"'{_label(o)}' is {PICK_WORDS[seen[o.name]]} already: click another part for {PICK_WORDS[k]}")
        seen[o.name] = k


def find(scene, item) -> dict:
    """Look for all that belongs to the five clicked parts; writes the draft. Ticks the user changed stay."""
    from . import vessel_motion
    if not picked(item):
        raise RuntimeError(GONE)
    _check_picks(scene, item)
    uid = item.uid
    with vessel_motion.at_rest(scene), joints.cad_pose(scene):
        d = Look(scene, by_uid(scene, uid), draft(item)).all()
    by_uid(scene, uid).data = _text(d)
    return d


# ------------------------------------------------------------------------------------------------ the clicks

def pick(scene, item, what: str, obs):
    """The clicked part is ``what`` (one of ``PICKS``). A new swashplate when ``item`` is None. With all five known the rest
    is looked for at once."""
    obs = [o for o in obs if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if len(obs) != 1:
        raise RuntimeError("Click one part in the main window first, then press the button" if not obs else
                           f"Click only one part: {PICK_WORDS[what]}")
    if item is not None and is_made(item):
        raise RuntimeError(f"'{item.name}' is set up already: remove its set-up first, or set up another swashplate")
    ob = obs[0]
    if ob.get(build.PROP_KIND) != "part":
        raise RuntimeError(f"'{_label(ob)}' is a sub-assembly: click one part of it")
    for k in PICKS:
        if k != what and item is not None and getattr(item, k) == ob:
            raise RuntimeError(f"'{_label(ob)}' is {PICK_WORDS[k]} already: click another part for {PICK_WORDS[what]}")
    if item is None:
        s = scene.fresing
        item = s.swashplates.add()
        item.uid = uuid.uuid4().hex[:10]
        item["name"] = unique_name(scene, "Swashplate", skip=item)
        s.swashplates_index = len(s.swashplates) - 1
    setattr(item, what, ob)
    ids = _ids_of(item)
    ids[what] = _uid(ob)
    item.ids = _text(ids)
    if picked(item):
        find(scene, item)
    return item


def _ids_of(item) -> dict:
    try:
        return json.loads(item.ids) if item.ids else {}
    except ValueError:
        return {}


def add_clicked(scene, item, obs) -> str:
    """A link, cylinder or ball the search did not show joins the list. RuntimeError in words: then nothing changed."""
    parts = ball_pick.parts_of(obs)
    if not parts:
        raise RuntimeError("Click the pitch link, scissor link, cylinder or ball in the main window first")
    was, d = item.data, draft(item)
    names = {p.name for p in parts}
    by = _objects(scene)

    def holds(r) -> bool:
        return bool(names & {o.name for o in ball_pick.parts_of([by[u] for u in r["parts"] if u in by])})
    d["extra"] = d["extra"] + [_uid(p) for p in parts if _uid(p) not in d["extra"]]
    for r in d["rows"]:
        if holds(r) and not r["bad"]:
            r["use"] = True
    item.data = _text(d)
    try:
        new = find(scene, item)
    except RuntimeError:
        item.data = was
        raise
    got = next((r for r in new["rows"] if holds(r) and r["k"] not in ("PIN",)), None)
    if got is None or got["bad"]:
        item.data = was
        raise RuntimeError(got["why"] if got is not None else
                           f"'{_label(parts[0])}' has no ball that sits in one of the two rings: it cannot be one of its links")
    return got["name"]


def also(scene, item, body: str, obs) -> None:
    """These parts belong to the mast, a ring or the clicked blade too."""
    d = draft(item)
    if not obs:
        raise RuntimeError("Click the parts in the main window first")
    by = _objects(scene)
    held = {o.name for r in d["rows"] for o in ball_pick.parts_of([by[u] for u in (*r["parts"], *r.get("blade", ())) if u in by])}
    held |= {getattr(item, k).name for k in PICKS}
    for o in obs:
        if build.logical_parent(o) is None or {p.name for p in ball_pick.parts_of([o])} & held:
            raise RuntimeError(f"'{_label(o)}' has its place in the swashplate already, or holds a part that has one")
    mine = d["also"].setdefault(body, [])
    new = [_uid(o) for o in obs if _uid(o) not in mine]
    if not new:
        raise RuntimeError("These parts are in the list already")
    for b in d["also"]:
        d["also"][b] = [u for u in d["also"][b] if u not in new]
    d["also"][body] += new
    was, item.data = item.data, _text(d)
    try:
        find(scene, item)
    except RuntimeError:
        item.data = was
        raise


def not_also(scene, item, uid: str) -> None:
    d = draft(item)
    d["also"] = {b: [u for u in us if u != uid] for b, us in d["also"].items()}
    item.data = _text(d)
    find(scene, item)


def use(item, index: int, on: bool) -> None:
    d = draft(item)
    if 0 <= index < len(d["rows"]):
        r = d["rows"][index]
        if on and r["bad"]:
            raise RuntimeError(r["why"])
        r["use"] = bool(on)
        item.data = _text(d)


def notes(scene, item) -> list:
    """[(text, whether it stops Set it up)] for the last page."""
    if not picked(item):
        return [(GONE, True)]
    d = draft(item)
    if not d["rows"]:
        return [("Press Find them again", True)]
    by = _objects(scene)
    out = []
    links = used(d, "LINK")
    bad = S.count_problem(len(links))
    if bad:
        out.append((bad, True))
    if any(u not in by for r in d["rows"] if r["use"] for u in _ids(r)):
        out.append(("A part of the list is no longer in the model: press Find them again", True))
    legs = used(d, "LEG")
    if len(legs) not in (0, 3):
        out.append((f"{plural(len(legs), 'cylinder')} under the ring: with three they set its height and its two tilts. The sliders "
                    "move the ring, the cylinders follow", False))
    if not legs:
        out.append(("No cylinders under the lower ring: the sliders move the ring directly", False))
    own = {j.name for j in joints_of(scene, item).values()}
    for u in [u for us in d["move"].values() for u in us] + [u for r in used(d, "LINK", "SCISSOR", "HOLD")
                                                             for k in ("blade", "upper", "lower") for u in r.get(k, ())]:
        j = joints.joint_of_object(scene, by[u]) if u in by else None
        if j is not None and j.name not in own:
            out.append((f"'{_label(by[u])}' moves with the joint '{j.name}': remove that joint first, the swashplate gets its "
                        "own", True))
    c, z = np.array(d["c"], float), np.array(d["mast"][1], float)
    for kind in ("SCISSOR", "HOLD"):
        two = used(d, kind)
        apart = max((abs(float((np.subtract(a["p"], c) - np.subtract(two[0]["p"], c) * np.sign(
            float(np.cross(z, np.subtract(a["p"], c)) @ np.cross(z, np.subtract(two[0]["p"], c))) or 1.0)) @ z))
                     for a in two[1:]), default=0.0) * math.sin(math.radians(10))
        if apart > 1e-4:
            out.append((f"'{two[1]['name']}' is one scissor link more than the ring needs. At 10° of tilt its ball leaves its "
                        f"socket by about {S.mm(apart)}: the real machine has play there, or it is drawn off", False))
    for r in links:
        have = _cylinder(scene, by, r["rod"])
        if have is not None and not have.one_part:
            out.append((f"'{have.name}' is a cylinder: remove it in 4 Motion > Cylinders, a pitch link keeps its length", True))
    return out + [(t, False) for t in d["notes"]]


# ------------------------------------------------------------------------------------------------ making it

def set_up(scene, item):
    """Make its rods, cylinders, joints and closed ring from the draft; made before: the joints are made again, names and
    values kept. RuntimeError in words – then no half set-up stays."""
    from . import animation, vessel_motion
    bad = [t for t, stops in notes(scene, item) if stops]
    if bad:
        raise RuntimeError(bad[0])
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid = item.uid
    before = made(item) if is_made(item) else None
    js = joints_of(scene, item)
    names, stood = {k: j.name for k, j in js.items()}, {k: joints.get_value(js[k]) for k in S.KEYS if k in js}
    d = copy.deepcopy(draft(item))
    with vessel_motion.at_rest(scene):
        if before is not None:
            _drop(scene, item, keep=d)
            _own(before, d)
        new: list = []
        try:
            _make(scene, by_uid(scene, uid), d, names, new)
        except Exception as exc:  # noqa: BLE001 - whatever stops it, no half set-up stays
            item = by_uid(scene, uid)
            item.made = _text(d)
            _drop(scene, item)
            for n in new:
                if cylinders.find(scene, n) is not None:
                    cylinders.remove(scene, cylinders.find(scene, n))
            by_uid(scene, uid).made = ""
            loops.refresh_all(scene)
            raise RuntimeError(f"The swashplate could not be set up: {exc}") from exc
    item = by_uid(scene, uid)
    item.data = item.made = _text(d)
    SAID.pop(uid, None)
    _set_limits(scene, item)
    joints._update(scene)
    for k, v in stood.items():
        set_value(scene, item, k, v)
    SAID.pop(uid, None)
    joints._update(scene)
    vessel_motion.changed(scene) if len(scene.fresing.flex) or len(scene.fresing.cables) else vessel_motion.sync(scene)
    return by_uid(scene, uid)


def _own(before: dict, d: dict) -> None:
    """Which rods and cylinders the app made stays known when it is set up again."""
    mine = {u for r in before["rows"] if r.get("mine") for u in r["parts"]}
    for r in d["rows"]:
        if r["k"] in ("LINK", "LEG") and mine & set(r["parts"]):
            r["mine"] = r["use"]


def _make(scene, item, d: dict, names: dict, new: list) -> None:
    by = _objects(scene)
    PL._make_cylinders(scene, {"legs": used(d, "LEG")}, new)
    W = logic.world(item.house)
    turned = W.to_3x3().normalized()
    pt, way = (lambda p: W @ Vector(p)), (lambda v: (turned @ Vector(v)).normalized())
    objs = lambda us: [by[u] for u in us if u in by]                                                  # noqa: E731
    with joints.cad_pose(scene):
        for r in used(d, "LINK"):
            if _cylinder(scene, by, r["rod"]) is None:
                c, _n = cylinders.create_rod(scene, objs(r["rod"]), *((pt(p), by[u]) for p, u in zip(r["p"], r["on"])),
                                             name=r["name"])
                r["mine"] = True
                new.append(c.name)
    joints._update(scene)
    name, uid = item.name, item.uid
    links, scissors, holds, pins = (used(d, k) for k in ("LINK", "SCISSOR", "HOLD", "PIN"))
    c, z = pt(d["c"]), way(d["mast"][1])
    R = S.frame(z, d["front"])
    x, y = Vector(R[:, 0]), Vector(R[:, 1])
    house = item.house
    moves = {b: objs(us) for b, us in d["move"].items()}
    marks, ends = {}, []

    def joint(key, kind, what, at, d_, on, words, worked=False):
        j = joints.create(scene, kind, what, at, d_, base=on, ref=on, stack=False, allow_empty=True,
                          name=names.get(key) or f"{name} {words}")
        j.motion[TAG] = f"{uid}:{key}"
        if worked:
            marks[j.name] = loops.WORKED
        return j.name, j.motion
    touched = [house, *(o for us in moves.values() for o in us)] + [o for r in links + scissors + holds for k in
                                                                   ("blade", "upper", "lower") for o in objs(r.get(k, ()))]
    kept = bool(holds or pins)
    with joints._batch(scene, objs=touched):
        _n, on = joint("height", "SLIDE", moves["ball"], c, z, house, S.WORDS["height"])
        _n, on = joint("tilt_x", "ROTATE", [], c, x, on, S.WORDS["tilt_x"])
        _n, on = joint("tilt_y", "ROTATE", [] if kept else moves["tilt"], c, y, on, S.WORDS["tilt_y"])
        if kept:
            _n, on = joint("twist", "ROTATE", moves["tilt"], c, z, on, "lower ring", True)
        turn, _m = joint("turn", "ROTATE", moves["turn"], c, way(d["ring"]), on, "upper ring", bool(scissors))
        rotor, hub = joint("rotor", "ROTATE", moves["mast"], c, z, house, S.WORDS["rotor"])
        for n, (r, base) in enumerate([(r, hub) for r in scissors] + [(r, house) for r in holds]):
            word = f"scissor {n + 1}" if len(scissors) + len(holds) > 1 else "scissor"
            _n, up = joint(f"s{n}u", "ROTATE", objs(r["upper"]), pt(r["h1"][0]), way(r["h1"][1]), base, f"{word} upper", True)
            joint(f"s{n}l", "ROTATE", objs(r["lower"]), pt(r["h2"][0]), way(r["h2"][1]), up, f"{word} lower", True)
            ends.append((r, word, n not in (0, len(scissors))))
        for n, r in enumerate(links):
            b, _m = joint(f"b{n}", "ROTATE", objs(r["blade"]), pt(r["axis"][0]), way(r["axis"][1]), hub, f"blade {n + 1}", True)
            j = joints.find(scene, b)
            joints._set_raw(j, use_limits=True, rot_min=-S.MOST_BLADE, rot_max=S.MOST_BLADE)
            joints.apply_limits(j, 10.0, clamp=False)
    joints._update(scene)
    joints.set_motor(scene, joints.find(scene, rotor), True)
    if not scissors:
        joints.set_follows(scene, joints.find(scene, turn), rotor, ratio=1.0, offset_value=0.0)
    ties = []

    def tie(kind, r, words, a, b, seat, along, size):
        A, B = logic.world(by[a]), logic.world(by[b])
        ties.append({"kind": kind, "name": f"{name} {words}", "a": a, "b": b, "rod": "", "point": tuple(A.inverted() @ pt(r["p"])),
                     "seat": tuple(B.inverted() @ seat), "along": tuple((B.to_3x3().inverted() @ along).normalized()), "size": size})
    with joints.cad_pose(scene):
        for r in links:
            rod = _cylinder(scene, by, r["rod"]).name
            ties.append({"kind": "ROD", "name": rod, "rod": rod})
        for r, word, again in ends:
            low, ring = r["on"]
            p, h = pt(r["p"]), way(r["h2"][1])
            if not again:
                tie("BALL", r, f"{word} ball", low, ring, p, h, r["r"])
                continue
            q = Vector(np.cross(h, z)).normalized()                     # a second one goes along: the first holds the ring
            for k, w in enumerate((q, h.cross(q))):
                tie("SLOT", r, f"{word} ball {'ab'[k]}", ring, low, p, w, r["r"])
        for r in pins[:1]:
            tie("SLOT", r, "pin", *r["on"], pt(r["seat"]), way(r["along"]), r["r"])
    said = loops.rebuild_from_specs(scene, {"ties": ties, "marks": marks}, by)
    if loops.plan(scene).ring_of(joints_of(scene, item)["height"].name) is None:
        raise RuntimeError(loops.plan(scene).problem or "; ".join(said) or "its closed ring does not close")


def _pairs(d: dict) -> set:
    return {frozenset(r["on"]) for r in d["rows"] if r["k"] in ("SCISSOR", "HOLD", "PIN")}


def _drop(scene, item, keep: dict | None = None) -> None:
    """Its ties, joints, and the rods and cylinders the app made for it (but those that ``keep`` uses)."""
    d, s, by = made(item), scene.fresing, _objects(scene)
    js = [j.name for j in joints_of(scene, item).values()]
    rods = {c.name for r in d["rows"] if r["k"] == "LINK" for c in [_cylinder(scene, by, r["rod"])] if c is not None}
    pairs = _pairs(d)
    gone = [i for i, t in enumerate(s.loops) if (t.rod in rods if t.kind == "ROD" else t.a is not None and t.b is not None
                                                 and frozenset((_uid(t.a), _uid(t.b))) in pairs)]
    for i in reversed(gone):
        s.loops.remove(i)
    s.loops_index = max(0, min(s.loops_index, len(s.loops) - 1))
    loops._settle_marks(scene)
    if js:
        joints.remove_many(scene, js)
    still = {u for r in used(keep, "LINK", "LEG") for u in r["parts"]} if keep is not None else set()
    for r in d["rows"]:
        if r.get("mine") and not still & set(r["parts"]):
            c = _cylinder(scene, _objects(scene), r["rod"] if r["k"] == "LINK" else r["b"])
            if c is not None:
                cylinders.remove(scene, c)


def take_off(scene, item) -> None:
    """Its closed ring, joints, the rods and cylinders the app made for it and its row go; the parts stand as drawn again."""
    from . import animation, vessel_motion
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid = item.uid
    if is_made(item):
        _drop(scene, item)
    _forget(scene, uid)
    loops.refresh_all(scene)
    vessel_motion.sync(scene)


def _forget(scene, uid: str) -> None:
    s = scene.fresing
    s.swashplates.remove(next(i for i, r in enumerate(s.swashplates) if r.uid == uid))
    s.swashplates_index = max(0, min(s.swashplates_index, len(s.swashplates) - 1))
    SAID.pop(uid, None)
    _STOPS.pop(uid, None)


# ------------------------------------------------------------------------------------------------ the sliders

_STOPS: dict = {}                   # uid -> (what it was asked from, where that stopped, why): a drag past the end asks again and again
TURNS = 12                          # a height or tilt is good when the rotor turns once round with it


class Machine:
    """The made swashplate's numbers: its solver (the closed ring's own) and its cylinders. ``reset`` when done."""

    def __init__(self, scene, item):
        self.item, self.lp = item, None
        js = joints_of(scene, item)
        self.name = {k: j.name for k, j in js.items()}
        ring = loops.plan(scene).ring_of(self.name["height"]) if "height" in js else None
        if ring is None or any(k not in js for k in S.KEYS):
            return
        self.lp = ring.lp
        self.now = {k: joints.get_value(j) for k, j in js.items() if j.name in ring.joints}
        self.other = {n: joints.get_value(scene.fresing.joints[n]) for n in ring.joints if n not in self.name.values()}
        d, rest, by = made(item), loops.Rest(), _objects(scene)
        self.on = self.name.get("twist") or self.name["tilt_y"]
        legs = [r for r in used(d, "LEG") if all(u in by for u in r["on"])]
        at = lambda k: np.array([rest.of(by[r["on"][k]]) @ Vector(r["p"][k]) for r in legs]).reshape(-1, 3)   # noqa: E731
        self.A, self.B = at(0), at(1)
        cs = [_cylinder(scene, by, r["b"]) for r in legs]
        self.legs = [c.name if c is not None else r["name"] for c, r in zip(cs, legs)]
        self.closed = np.array([c.closed_length if c is not None else 0.0 for c in cs])
        self.full = np.array([c.full_stroke if c is not None else 1e3 for c in cs])

    def __bool__(self):
        return self.lp is not None

    def stand(self) -> None:
        """The solver stands where the scene does."""
        at = {**{self.name[k]: v for k, v in self.now.items()}, **self.other}
        if self.lp.values() == at:
            return
        try:
            self.lp.put(at)
        except (L.Unreachable, L.SetupError):
            self.lp.reset()
            self.ask(self.now)

    def ask(self, want: dict) -> None:
        """Go there (``Unreachable`` where it cannot)."""
        if "rotor" in want and self.name["turn"] in self.lp.given:
            want = dict(want, turn=want["rotor"])
        self.lp.solve({self.name[k]: v for k, v in want.items() if self.name[k] in self.lp.given})

    def past(self) -> np.ndarray:
        """How far each cylinder is past its stroke."""
        if not len(self.A):
            return np.zeros(0)
        return S.over(S.lengths(self.A, self.B, *self.lp.places()[self.on]), self.closed, self.full)

    def stop(self, key: str, want: float, turns: int = TURNS, steps: int = 1, halve: int = 11) -> tuple:
        """(the last value on the way to ``want`` that every link and cylinder reaches, the words why it stopped or "")."""
        self.stand()
        start = self.lp.values()
        why = [""]
        if key == "rotor":
            try:
                a = self.now[key]
                n = max(1, math.ceil(abs(want - a) / 50.0))
                for k in range(1, n + 1):
                    self.ask({key: a + (want - a) * k / n})
                return want, ""
            except (L.Unreachable, L.SetupError) as exc:
                return self.lp.values()[self.name[key]], S.stop_words(getattr(exc, "why", ""), getattr(exc, "name", ""), 0.0)
        room = max(S.TOL, float(np.abs(self.past()).max(initial=0.0)) + 1e-9)
        psi = self.now["rotor"]

        def ok(v) -> bool:
            try:
                self.ask({key: v})
                out = np.abs(self.past())
                if out.max(initial=0.0) > room:
                    why[0] = S.stop_words("stroke", self.legs[int(out.argmax())], 0.0)
                    return False
                here = self.lp.values()
                for k in range(1, turns):
                    self.ask({"rotor": psi + 2 * math.pi * k / turns})
                self.lp.put(here)
                return True
            except (L.Unreachable, L.SetupError) as exc:
                why[0] = S.stop_words(getattr(exc, "why", ""), getattr(exc, "name", ""), 0.0)
                return False
            finally:
                self.back(start)
        got = S.last_good(ok, self.now[key], want, steps, halve)
        self.back(start)
        return got, why[0] if got != want else ""

    def back(self, values: dict) -> None:
        try:
            self.lp.put(values)
        except (L.Unreachable, L.SetupError):
            self.lp.reset()

    def key(self) -> tuple:
        return (tuple(sorted((k, round(v, 7)) for k, v in self.now.items() if k in S.KEYS)), tuple(self.closed), tuple(self.full))


def _set_limits(scene, item) -> None:
    """How far each slider ever goes: the height by itself, the tilts at the height that lets them go furthest."""
    M = Machine(scene, item)
    if not M:
        return
    js = joints_of(scene, item)
    far = max((float(np.linalg.norm(np.subtract(r["p"][0], made(item)["c"]))) for r in used(made(item), "LINK")), default=0.1)
    zero = {k: 0.0 for k in M.now}
    M.now = dict(zero)
    lo, hi = (M.stop("height", v, 1)[0] for v in (-far, far))
    PL._set_limits(scene, js["height"], lo, hi)
    out = {k: [0.0, 0.0] for k in ("tilt_x", "tilt_y")}
    for h in (0.0, 0.5 * lo, 0.5 * hi, 0.5 * (lo + hi)):
        M.now = dict(zero)
        M.stand()
        try:
            M.ask({"height": h})
        except (L.Unreachable, L.SetupError):
            continue
        at = M.lp.values()
        M.now = {k: at[n] for k, n in M.name.items() if n in at}
        for k, ends in out.items():
            if ends[0] > -S.MOST_TILT:
                ends[0] = min(ends[0], M.stop(k, -S.MOST_TILT, 8, 2, 8)[0])
            if ends[1] < S.MOST_TILT:
                ends[1] = max(ends[1], M.stop(k, S.MOST_TILT, 8, 2, 8)[0])
    for k, ends in out.items():
        PL._set_limits(scene, js[k], *ends)
    M.lp.reset()
    item.strokes = _text([M.closed.tolist(), M.full.tolist()])


def set_value(scene, item, key: str, want: float) -> float:
    """A slider: the value, or the last one every link and cylinder reaches."""
    j = joints_of(scene, item).get(key)
    if j is None or j.follows or loops.is_worked(j):
        return 0.0
    M = Machine(scene, item)
    if not M:
        return joints.set_value(j, want)
    if item.strokes and item.strokes != _text([M.closed.tolist(), M.full.tolist()]):     # a stroke was typed since
        _set_limits(scene, item)
        M = Machine(scene, item)
    want = float(want)
    asked = joints.clamp(j, want)
    up = want > M.now[key]
    kept = _STOPS.get(item.uid)
    if kept is not None and kept[0] == (key, up, M.key()) and (asked >= kept[1] if up else asked <= kept[1]):
        v, why = kept[1], kept[2]
    else:
        v, why = M.stop(key, asked)
    if not why and abs(asked - want) > 1e-9:                                    # its limit: say which part that is
        _v, why = M.stop(key, want + (1e-3 if up else -1e-3), steps=1, halve=0)
        why = why or "Stops here: this is as far as the slider goes"
    _STOPS.pop(item.uid, None)
    SAID.pop(item.uid, None)
    if why:
        SAID[item.uid] = why
    v = joints.set_value(j, v)
    loops.refresh_all(scene)
    if why:
        _STOPS[item.uid] = ((key, up, Machine(scene, item).key()), v, why)
    return v


def get_value(scene, item, key: str) -> float:
    j = joints_of(scene, item).get(key)
    return joints.get_value(j) if j is not None else 0.0


def values(scene, item) -> dict:
    return {k: get_value(scene, item, k) for k in S.KEYS}


def back_to_start(scene, item) -> None:
    js = joints_of(scene, item)
    for k in S.KEYS:
        if k in js and not js[k].follows and not loops.is_worked(js[k]):
            joints.set_value(js[k], 0.0)
    loops.refresh_all(scene)
    SAID.pop(item.uid, None)
    _STOPS.pop(item.uid, None)


def reach_now(scene, j):
    """(least, most) value of one of its sliders from where it stands now – None for any other joint (Review's test move)."""
    item = of_joint(scene, j)
    key = str(j.motion[TAG]).partition(":")[2] if item is not None else ""
    if key not in S.KEYS or key == "rotor" or j.follows:
        return None
    M = Machine(scene, item)
    if not M:
        return None
    lo, hi = joints.limits(j)
    v = M.now[key]
    return min(v, M.stop(key, lo)[0]), max(v, M.stop(key, hi)[0])


def blade_angles(scene, item) -> list:
    """How far each blade has turned from the drawing, plus = its link pushed it up (radians)."""
    js, d, out = joints_of(scene, item), made(item), []
    z = np.array(d["mast"][1])
    for n, r in enumerate(used(d, "LINK")):
        if f"b{n}" in js:
            up = float(np.cross(r["axis"][1], np.subtract(r["p"][1], r["axis"][0])) @ z)
            out.append(joints.get_value(js[f"b{n}"]) * (1.0 if up >= 0 else -1.0))
    return out


def margin(scene, item) -> tuple:
    """(how far the cylinder nearest to an end of its stroke still can go – m, below 0: past it –, its name) or (None, "")."""
    best = None
    for c in rods_of(scene, item):
        if c.one_part:
            continue
        out = cylinders.length_now(c) - c.closed_length
        m = min(out, c.full_stroke - out)
        if best is None or m < best[0]:
            best = (m, c.name)
    return best or (None, "")


def state_words(scene, item) -> tuple:
    """(text, whether it is a problem): the rows under the sliders, always there."""
    why = problem(scene, item)
    if why:
        return why, True
    m, name = margin(scene, item)
    if m is not None and m < -4 * S.TOL:
        return f"'{name}' is {S.mm(-m)} past the end of its stroke", True
    if item.uid in SAID:
        return SAID[item.uid], False
    if m is None:
        return "Every link reaches", False
    return f"Nearest to its end: '{name}', {S.mm(max(0.0, m))} left", False


def blade_words(scene, item) -> str:
    a = [math.degrees(v) for v in blade_angles(scene, item)] if is_made(item) else []
    if not a:
        return "Blades: –"
    lo, hi = min(a), max(a)
    w = lambda v: f"{v:+.1f}°".replace("-", "−") if abs(v) >= 0.05 else "0.0°"                        # noqa: E731
    return f"Blades turned {w(lo)}" + (f" to {w(hi)}" if hi - lo >= 0.05 else "")


# ------------------------------------------------------------------------------------------------ copies, removal, update

def _part_ids(item) -> set:
    d = made(item) if is_made(item) else draft(item)
    return {u for r in d["rows"] if r["use"] for u in _ids(r)} | {u for us in d["move"].values() for u in us} | \
        {_uid(getattr(item, k)) for k in PICKS if getattr(item, k) is not None}


def _mapped(d: dict, to) -> dict:
    """The text with other part ids (``to(id)`` -> id or None: gone); a row that lost a part goes."""
    out = copy.deepcopy(d)
    rows = []
    for r in out["rows"]:
        whole = True
        for k in ("parts", "b", "r", "s", "rod", "blade", "upper", "lower", "on"):
            if isinstance(r.get(k), list):
                new = [to(u) for u in r[k]]
                whole = whole and all(new)
                r[k] = [u for u in new if u]
        for k in ("hub", "ground"):
            if r.get(k):
                r[k] = to(r[k]) or ""
                whole = whole and bool(r[k])
        if whole:
            rows.append(r)
    out["rows"] = rows
    for k in ("move", "also"):
        out[k] = {b: [n for n in (to(u) for u in us) if n] for b, us in out[k].items()}
    out["extra"] = [n for n in (to(u) for u in out["extra"]) if n]
    return out


def for_copy(scene, names: set, joint_names: list, left: list) -> list:
    """The swashplates whose parts are all among the copied objects ``names``, as plain data; the joints of any other one
    stay behind."""
    out = []
    by = _objects(scene) if len(swashplates(scene)) else {}
    for item in swashplates(scene):
        if not is_made(item) or not picked(item):
            continue
        mine = [j.name for j in joints_of(scene, item).values()]
        obs = {by[u].name for u in _part_ids(item) if u in by}
        if obs <= names and not problem(scene, item):
            joint_names += [n for n in mine if n not in joint_names]
            out.append({"uid": item.uid, "name": item.name, "ids": {k: _uid(getattr(item, k)) for k in PICKS}, "data": item.data,
                        "made": item.made, "strokes": item.strokes})
        elif obs & names - {item.house.name}:
            joint_names[:] = [n for n in joint_names if n not in mine]
            left.append(f"Swashplate '{item.name}' is only partly in the copy: its sliders stay behind")
    return out


def copy_to(scene, one: list, uids: dict, by_uid_new: dict, names_j: dict) -> None:
    for r in one:
        obs = {k: by_uid_new.get(uids.get(u, "")) for k, u in r["ids"].items()}
        if any(o is None for o in obs.values()):
            continue
        s = scene.fresing
        item = s.swashplates.add()
        item.uid = uuid.uuid4().hex[:10]
        item["name"] = unique_name(scene, r["name"], skip=item)
        for k, o in obs.items():
            setattr(item, k, o)
        item.ids = _text({k: _uid(o) for k, o in obs.items()})
        item.strokes = r["strokes"]
        for key in ("data", "made"):
            item[key] = _text(_mapped(_load(r[key]), uids.get))
        for n in names_j.values():
            j = joints.find(scene, n)
            t = str(j.motion.get(TAG) or "") if j is not None and j.motion is not None else ""
            if t.startswith(r["uid"] + ":"):
                j.motion[TAG] = f"{item.uid}:{t.partition(':')[2]}"
        s.swashplates_index = len(s.swashplates) - 1


def going(scene, names: set) -> list:
    """The swashplates that lose one of their parts with the objects ``names`` (a Remove)."""
    by = _objects(scene) if len(swashplates(scene)) else {}
    return [i for i in swashplates(scene) if {by[u].name for u in _part_ids(i) if u in by} & names]


def after_model_update(scene, by_uid_new: dict, mapping: dict) -> list[str]:
    """Every swashplate finds its parts again; one whose places changed is set up again where they are now. (Its joints, rods and
    closed ring were built again by their own modules before this.)"""
    out: list = []
    for uid in [i.uid for i in swashplates(scene)]:
        name = by_uid(scene, uid).name
        try:
            out += _update_one(scene, by_uid(scene, uid), by_uid_new, mapping)
        except Exception as exc:  # noqa: BLE001 - a model update never stops at a swashplate
            out.append(f"Swashplate '{name}' could not be fitted to the new model: {exc}. Look at it in the Set-up window")
    return out


def _update_one(scene, item, by_uid_new, mapping) -> list[str]:
    from . import vessel_motion
    here, uid, name, ids = _objects(scene), item.uid, item.name, _ids_of(item)
    olds = {u for d in (draft(item), made(item)) for r in d["rows"] for u in _ids(r)} | set(ids.values())
    if all(u in here and u not in mapping for u in olds) and not any(u in by_uid_new for u in olds) and picked(item):
        return []                                                       # another model was updated

    def to(u):
        n = str(mapping.get(u, u))
        return n if n in here else None
    for k in PICKS:
        ob = here.get(to(ids[k]) or "") if k in ids else None
        if ob is None and k in ids:
            if is_made(item):
                item.made = _text(_mapped(made(item), to))
                _drop(scene, item)
            _forget(scene, uid)
            return [f"Swashplate '{name}' removed: {PICK_WORDS[k]} is no longer in the model"]
        if ob is not None:
            setattr(item, k, ob)
            ids[k] = _uid(ob)
    item.ids = _text(ids)
    d, m = _mapped(draft(item), to), _mapped(made(item), to)
    item.data = _text(d)
    if not is_made(item):
        return []
    was = {k: len(used(made(item), k)) for k in ("LINK", "LEG", "SCISSOR", "HOLD", "PIN")}
    item.made = _text(m)
    with vessel_motion.at_rest(scene), joints.cad_pose(scene):
        new = Look(scene, by_uid(scene, uid), m).all()
    item = by_uid(scene, uid)
    lost = [f"{was[k] - len(used(new, k))} of its {w}" for k, w in (("LINK", "blades"), ("LEG", "cylinders")) if len(used(new, k)) < was[k]]
    if _same(new, m) and not lost and not problem_of_ring(scene, item):
        return []
    values_ = values(scene, item)
    for r in new["rows"]:
        r["mine"] = any(q.get("mine") and set(q["parts"]) & set(r["parts"]) for q in m["rows"])
    item.data = _text(new)
    item = set_up(scene, item)
    for k in S.KEYS:
        set_value(scene, item, k, values_[k])
    SAID.pop(uid, None)
    return [f"Swashplate '{name}': " + (f"{' and '.join(lost)} no longer found in the model; the rest is set up again" if lost else
                                        "its balls or hinges moved: it is set up again where they are now")]


def problem_of_ring(scene, item) -> bool:
    j = joints_of(scene, item).get("height")
    return j is None or loops.plan(scene).ring_of(j.name) is None or len(rods_of(scene, item)) != len(used(made(item), "LINK", "LEG"))


# ------------------------------------------------------------------------------------------------ the test model

TEST = {"house": "HOUSING", "mast": "ROTOR.HUB", "tilt": "SWASH.FIXED RING", "turn": "SWASH.TURNING RING", "blade": "BLADE.1"}


def example(scene, parts: dict | None = None, name: str = "Swashplate"):
    """``test_swashplate.step`` as the buttons set it up (tour, PC check, tests, guide)."""
    scene.fresing.swashplates_index = -1
    item = None
    for k in PICKS:
        item = pick(scene, item, k, [ball_pick._named(scene, (parts or TEST)[k])])
    item.name = name
    return set_up(scene, item)


ANIM = "Collective and cyclic"


def set_up_test(scene):
    """The test model set up from its five clicks, with an animation (not built): the rotor turns, all blades up, the rings tilt
    forward and to the right, back. Shared by the tour, the PC check, the tests and the guide."""
    item = example(scene)
    js = {k: j.name for k, j in joints_of(scene, item).items() if k in S.KEYS}
    s = scene.fresing
    a = s.animations.add()
    a.name, a.fps = ANIM, "25"
    s.animations_index = len(s.animations) - 1
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.speed_rpm = "MOTOR", js["rotor"], 0.0, 6.0, "LINEAR", 20.0
    deg = math.radians
    for key, start, to in (("height", 0.0, 0.03), ("tilt_y", 1.0, deg(7)), ("tilt_x", 2.0, deg(6)), ("tilt_y", 3.0, deg(-5)),
                           ("tilt_x", 4.0, 0.0), ("tilt_y", 5.0, 0.0), ("height", 5.0, 0.0)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", js[key], start, 1.0
        if key == "height":
            b.to_dist = to
        else:
            b.to_angle = to
    return a
