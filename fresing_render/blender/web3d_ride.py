"""What the 3D page moves with the ship (task 0866a).

**The one rule.** *The page moves a thing – and of a wire, cable, hose or chain every point – with whatever carries it in
the app. What nothing carries stands still.* It is asked from the object itself (``carried``: the vessel's and the lifts'
constraints on it and on everything above it), never from its kind:

* a part under a model that goes with the ship rides; a part under nothing (a thing made in the app that stands in the
  world) stands still, like one marked Still;
* a wire, cable or hose is carried where it **touches** something: each wheel, fitting, clip, drum it lies on carries the
  piece lying on it, the seabed carries what lies on the seabed. Between two that move alike it goes with both; between
  two that do not (the ship and the quay, two vessels, a ship and a thing that floats, a stern and the seabed) it goes
  over from one to the other.

**Why the points need turning back.** The export reads the model on a still sea (``vessel_motion.at_rest``) and the page puts
its own ship motion on top. The shapes of drawn things do not come to rest with the model: they are what Build worked
out on the moving ship, and most of them are world coordinates (every hose and chain; a cable drawn in the app, which
has no parent). Sent as they are the page moved them with the ship a second time. So for every point

    X   = where the app has it at that moment, the ship moving  (``Ride.truth`` @ the point read at rest)
    p   = N^-1 · Gb^-1 · Σ w_e · G_e · A_e^-1 · X               (what goes into the file)

with ``A_e`` = what the ship (or a lift on it) adds to the place of carrier e at that moment (``added``), ``G_e`` = how the
page moves e's group at the page's same moment ("" with the ship, LEVEL, STILL; the identity on a page without vessel
motion), ``w_e`` = how much of the point e carries, ``b`` the group the node itself is in and N its place. On such a page the
thing then stands exactly as in the app. The page's ship goes on moving while the animation starts again, stands or follows
a slider; a thing with carriers in two groups then takes the weights along (``rw``) and ``fr_ride.js`` moves each point by the
difference – so it stays on its wheels *and* on the seabed at any moment, and with the page's vessel motion switched off.

A thing whose carriers are all its own (a CAD cable on the ship) needs nothing of this: its file is what it was.

Vessels that sail and things that float (task 0844b): with the page's tick each has groups of its own (``web3d_sail``) and stands
exactly as in the app; the seabed is the world's. Without it a vessel that sails stands still on the page: what lies on the seabed under it goes along with her
way (``_way``), only heave, roll and pitch are taken out. A bed that moves aft with the payout is the page's own bed's.
"""

from __future__ import annotations

import math

import numpy as np

from ..core import web3d_env as env
from ..core import web3d_ride as K
from . import build

GROUND = "ground"                            # the carrier "seabed / world" of a thing that also hangs on a ship


# ---------------------------------------------------------------------------
# what carries an object
# ---------------------------------------------------------------------------

def _cons(ob):
    """The vessel's and the lifts' constraints on ``ob`` itself, the last (outermost) first."""
    from . import vessel_motion as VM
    for con in reversed(ob.constraints):
        if con.type != "CHILD_OF" or con.target is None or con.name not in VM.ORDER:
            continue
        if con.name in VM.HANGS and con.mute:           # (the vessel's own are muted while the model is at rest)
            continue
        yield con


def _water(ob):
    """The constraint with which the water holds ``ob`` itself (task 0840b, ``floaters``), now or later, or None."""
    from . import floaters
    con = ob.constraints.get(floaters.CON)
    return con if con is not None and con.target is not None else None


def carried(ob) -> bool:
    """Something – a ship, a lift – carries ``ob``."""
    while ob is not None:
        if next(_cons(ob), None) is not None:
            return True
        ob = build.above(ob)
    return False


def _world(ob) -> np.ndarray:
    from . import logic
    return np.array(logic.world(ob), np.float64)


def added(ob, rested: bool = True, kept: dict | None = None) -> np.ndarray:
    """What the ships and lifts add to ``ob``'s place now: its place in the app = ``added`` @ its place at rest. Each such
    constraint is a matrix in front (``vessel_motion.moved``); at rest the vessel's are muted, a lift's own (the hook the
    load hangs on) is not and is already in the place read. ``kept``: {name: matrix} of this moment."""
    from . import vessel_motion as VM
    if kept is not None and ob.name in kept:
        return kept[ob.name]
    moving, rest, x = np.eye(4), np.eye(4), ob
    while x is not None:
        held = _water(x)                    # (what floats goes with the water alone; muted while the model is at rest)
        if held is not None and held.influence > 0.5:
            if rested:
                moving = moving @ _world(held.target) @ np.linalg.inv(_world(x))
            break
        for con in _cons(x):
            t = _world(con.target)
            moving = moving @ (added(con.target, rested, kept) @ t)
            if not rested or con.name in VM.HANGS:
                rest = rest @ t
        x = build.above(x)
    out = moving @ np.linalg.inv(rest)
    if kept is not None:
        kept[ob.name] = out
    return out


def names(ob) -> tuple:
    """What moves ``ob`` (``vessel_motion.ride`` without a machine's own drive, which is in its place at rest too)."""
    out = []
    while ob is not None:
        out += [con.target.name for con in _cons(ob)]
        held = _water(ob)
        out += [held.target.name] if held is not None else []
        ob = build.above(ob)
    return tuple(out)


def floats(ob) -> bool:
    """The water holds ``ob`` or something it is on."""
    while ob is not None:
        if _water(ob) is not None:
            return True
        ob = build.above(ob)
    return False


def _pivot(scene, ob):
    """The point the ship under ``ob`` rolls and pitches about, where she was put (None: not known)."""
    from . import vessel_motion as VM
    rig = VM.rig_of(ob)
    if rig is None:
        return None
    try:
        from . import vessel_sail as VS
        uid = rig.get(VS.RIG)
        if uid:
            h = VS.hull(scene, VS.ship(scene, uid))
            return None if h is None else np.array(h.pivot, np.float64)
        p = VM.pivot(scene)
        return None if p is None else np.array(p, np.float64)
    except (AttributeError, TypeError, ValueError):
        return None


def _way(A: np.ndarray, pivot) -> np.ndarray:
    """Of a ship's whole motion only her way: where her pivot is in the plane, how far she has turned. A ship that lies
    at her place has none (exactly the identity)."""
    M = np.eye(4)
    if pivot is None:
        return M
    a = math.atan2(A[1, 0], A[0, 0])
    if abs(a) > 1e-6:
        c, s = math.cos(a), math.sin(a)
        M[:2, :2] = [[c, -s], [s, c]]
    d = (A[:3, :3] @ pivot + A[:3, 3] - M[:3, :3] @ pivot)[:2]
    if float(np.hypot(*d)) > 1e-5:
        M[:2, 3] = d
    return M


# ---------------------------------------------------------------------------
# one drawn thing
# ---------------------------------------------------------------------------

class Carrier:
    """One thing that carries a piece: ``ob`` (None = the ground), the page's group it is in, and what it is known by (two
    with the same ``key`` never move against each other because of a ship)."""

    def __init__(self, ob, group: str, key):
        self.ob, self.group, self.key = ob, group, key


class Touch:
    """Where a carrier holds the line: an end (``at`` = 0 / -1), a point on it, or a wheel (centre, axis, radius)."""

    def __init__(self, e: int, ob=None, at=None, point=None, axis=None, radius: float = 0.0, until: int = -1,
                 ground: int = -1):
        self.e, self.ob, self.at, self.point, self.axis, self.radius = e, ob, at, point, axis, radius
        self.until, self.ground = until, ground     # let go from frame ``until`` on: then the ground holds it


class Ride:
    """How one drawn object goes over into the page (see the top)."""

    def __init__(self, name: str, world: bool, own):
        self.name = name
        self.world = world                  # its points are world coordinates (else its own part's)
        self.own = own                      # the object whose ``added`` turns the points read at rest into the app's
        self.carriers: list = []            # (a chain's links share theirs)
        self.touches: list = []
        self.bed = None                     # (seabed z, waterline z, the ground's number): a cable into the sea
        self.sinks = 0.0                    # frames what was let go takes to lie on the seabed (Settles in)
        self.base = ""                      # the page's group of its node
        self.groups: list = []              # the other groups its points go with (weights in the file)
        self.flex = ""                      # a hose's or chain's name in the list
        self.shape = None                   # SHAPE between groups: what its node says to the page (``loose``)
        self.share = 0.5                    # RIGID: how far along the line it sits (0 = end A)
        self.cable = None                   # RIGID on a cable: that cable's Ride
        self.middle = None                  # … the middle of its own mesh
        self.frames: list = []              # RIGID, per frame: (carriers' moves, truth, the cable's line, its weights)
        self.line = self.w = None           # TUBE: its middle line (app, world) and weights as read last
        self.last = None                    # the page's shares of the points read last (n, groups)

    def number(self, ob, group: str, key) -> int:
        for k, c in enumerate(self.carriers):
            if c.key == key and c.group == group:
                return k
        self.carriers.append(Carrier(ob, group, key))
        return len(self.carriers) - 1

    def settle(self, vessel: bool) -> None:
        """The node's group and, on a page whose ship moves, the others."""
        found = []
        for c in self.carriers:
            if c.group not in found:
                found.append(c.group)
        self.base = "" if "" in found else found[0]
        self.groups = [g for g in found if g != self.base] if vessel else []


class Rides:
    """Every drawn object of an export whose place on the page needs the rule's sums."""

    def __init__(self, job):
        from . import vessel_motion, web3d_env
        self.job, self.scene = job, job.scene
        self.items: dict = {}
        self.vessel = None                  # the page's vessel motion (``st["vessel"]``) or None
        self.sail = job._sail               # task 0844b: vessels that sail, things that float (web3d_sail.Sail) or None
        self.modes = web3d_env.vessel_modes(self.scene) if vessel_motion.effective(self.scene) and not self.sail else {}
        self._groups: dict = {}
        self._kept: dict = {}
        self._frame = None
        self._pivots: dict = {}

    # -- the page's side
    def on_page(self, block, animated: bool) -> None:
        """``block`` = the page's vessel motion; its clock: the second the page starts at (as ``web3d_env.block``)."""
        from . import web3d, web3d_env
        self.vessel = block
        sc = self.scene
        self.start = web3d_env._seconds(sc, sc.frame_start if web3d.include_animation(sc) else sc.frame_current)
        self.animated = animated
        if self.sail is not None:
            self.sail.on_page(block, self.start)

    def group_of(self, ob) -> str:
        """The page's group a thing goes in: "" with the ship, LEVEL, STILL (nothing carries it, or it is marked)."""
        if ob is None:
            return "STILL"
        if self.sail is not None:
            return self.sail.group_of(ob)
        if ob.name not in self._groups:
            g, x = None, ob
            while x is not None and g is None:
                g = self.modes.get(x.name)
                x = build.above(x)
            self._groups[ob.name] = g if g is not None else ("" if carried(ob) else "STILL")
        return self._groups[ob.name]

    def _page(self, group: str, frame: int) -> np.ndarray:
        if self.sail is not None:
            return self.sail.matrix(group)
        if self.vessel is None:
            return np.eye(4)
        sc = self.scene
        t = self.start + ((frame - sc.frame_start) * sc.render.fps_base / sc.render.fps if self.animated else 0.0)
        return env.vessel_matrix(self.vessel, t, group)

    # -- finding what needs it
    def find(self, drawn) -> None:
        sc = self.scene
        for it in getattr(sc.fresing, "cables", []):
            if it.part is not None and it.part.name in drawn.items:
                self._cable(it, drawn)
        for it in getattr(sc.fresing, "flex", []):
            self._flex(it, drawn)

    def _carrier(self, r: Ride, ob) -> int:
        if ob is None or not names(ob):
            return r.number(None, "STILL", ())
        return r.number(ob, self.group_of(ob), names(ob))

    def _ground(self, r: Ride) -> int:
        """The seabed (and what a cable was let go on): under a ship that lies still on the page it goes with her way."""
        if self.sail is not None:
            return r.number(None, "STILL", ())
        under = next((c.ob for c in r.carriers if c.ob is not None and names(c.ob) and not floats(c.ob)),
                     None)
        return r.number(under, "STILL", (GROUND,) if under is not None else ())

    def _cable(self, it, drawn) -> None:
        from . import paths, paths_sea, surroundings
        sc = self.scene
        r = Ride(it.part.name, False, it.part)
        late = []
        for c in paths._wheels(it):
            if c.carrier is None or not paths._alive(sc, c.carrier):
                continue
            t = Touch(self._carrier(r, c.carrier), c.carrier, point=np.array(c.centre, float), axis=np.array(c.axis, float),
                      radius=paths.radius_of(it, c), until=int(c.let_go_frame))
            late += [t] if t.until >= 0 else []
            r.touches.append(t)
        for _k, c in paths.grip_contacts(sc, it):
            r.touches.append(Touch(self._carrier(r, c.carrier), c.carrier, point=np.array(c.centre, float)))
        for key, at in (("a", 0), ("b", -1)):
            ob = getattr(it, key + "_part")
            if getattr(it, key + "_kind") not in ("FIXED", "SPOOL") or getattr(it, key + "_free_end") or \
                    ob is None or not paths._alive(sc, ob):
                continue
            t = Touch(self._carrier(r, ob), ob, at=at, until=int(getattr(it, key + "_let_go_frame")))
            late += [t] if t.until >= 0 else []
            r.touches.append(t)
        if not r.carriers:                  # nothing holds it (two free ends): it goes with its own part
            self._carrier(r, it.part)
        if it.b_kind == "SEA":
            water, bed = surroundings.waterline(sc), surroundings.seabed_z(sc)
            if water is not None:
                bed = water + paths_sea.bottom_z(sc, it)
            r.sinks = float(getattr(it, "sea_settle", 0.0)) * sc.render.fps / sc.render.fps_base
            if water is not None and bed is not None:
                r.bed = (float(bed), float(water), self._ground(r))
        for t in late:
            t.ground = self._ground(r)
        r.settle(self.vessel is not None)
        if len(r.carriers) > 1 or r.carriers[0].key != names(it.part):      # (else it goes just as its part does)
            self.items[r.name] = r
        for rider in it.riders:             # what is fitted on it goes with the piece it sits on
            for p in rider.parts:
                if not rider.enabled or p.part is None or p.part.name not in drawn.items:
                    continue
                if r.name not in self.items and names(p.part) == names(it.part):
                    continue
                q = Ride(p.part.name, False, it.part)
                q.cable, q.carriers, q.base, q.groups = r, r.carriers, r.base, r.groups
                q.middle = _middle(p.part)
                self.items[q.name] = q

    def _flex(self, it, drawn) -> None:
        from . import flex
        sc = self.scene
        # (a link's share is its place in the whole chain, also when others of it are hidden)
        row = [r.obj for r in it.links if r.obj is not None] if it.kind == "CHAIN" else []
        links = [ob for ob in row if ob.name in drawn.items]
        mine = links or ([it.part] if it.part is not None and it.part.name in drawn.items else [])
        ends = [ob if ob is not None and flex._alive(sc, ob) else None for ob in (it.a_part, it.b_part)]
        if not mine:
            return
        one = Ride(mine[0].name, True, None)
        for end, at in zip(ends, (0, -1)):
            if end is not None:
                one.touches.append(Touch(self._carrier(one, end), end, at=at))
        if not one.carriers:
            self._carrier(one, mine[0])
        for c in it.clips if it.kind == "HOSE" else ():
            if not c.via and c.part is not None and flex._alive(sc, c.part):
                one.touches.insert(0, Touch(self._carrier(one, c.part), c.part, point=np.array(c.point, float)))
        one.settle(self.vessel is not None)
        for ob in mine:
            r = Ride(ob.name, True, None)
            r.flex = it.name
            r.carriers, r.touches, r.base, r.groups = one.carriers, one.touches, one.base, one.groups
            r.share = row.index(ob) / max(len(row) - 1, 1) if links else 0.5
            self.items[r.name] = r

    # -- the sums at one moment
    def at(self, frame: int) -> None:
        self._frame = int(frame)
        self._kept, self._turned = {}, {}
        if self.sail is not None:
            self.sail.read(self._frame, self._kept)

    def _added(self, c: Carrier) -> np.ndarray:
        if c.ob is None:
            return np.eye(4)
        A = added(c.ob, kept=self._kept)
        if c.key == (GROUND,):
            if c.ob.name not in self._pivots:
                self._pivots[c.ob.name] = _pivot(self.scene, c.ob)
            return _way(A, self._pivots[c.ob.name])
        return A

    def truth(self, r: Ride) -> np.ndarray:
        """What turns a point as Blender draws it now (the model at rest) into where the app has it."""
        return np.eye(4) if r.world or r.own is None else added(r.own, kept=self._kept)

    def _moves(self, r: Ride) -> np.ndarray:
        """(carriers, 4, 4): X -> the node's group, for a point each of them carries."""
        key = id(r.carriers)
        if key not in self._turned:
            back = np.linalg.inv(self._page(r.base, self._frame))
            self._turned[key] = np.stack([back @ self._page(c.group, self._frame) @ np.linalg.inv(self._added(c))
                                          for c in r.carriers])
        return self._turned[key]

    def _weights(self, r: Ride, X: np.ndarray) -> np.ndarray:
        """(points, carriers): how much of each point of the line ``X`` (app, world) each carrier holds."""
        n = len(X)
        if len(r.carriers) == 1:
            return np.ones((n, 1))
        # what has just been let go sinks: it goes over from the ship to the ground while it does, not at one frame
        gone = [self._frame - t.until for t in r.touches if t.until >= 0 and t.ground >= 0 and self._frame >= t.until]
        if gone and r.sinks > 0.0 and min(gone) < r.sinks:
            u = min(gone) / r.sinks
            u = u * u * (3.0 - 2.0 * u)
            return (1.0 - u) * self._shared(r, X, min(gone)) + u * self._shared(r, X, -1)
        return self._shared(r, X, -1)

    def _shared(self, r: Ride, X: np.ndarray, newest: int) -> np.ndarray:
        """``_weights`` with what was let go lying on the ground; ``newest``: … but what was let go that many frames ago."""
        n = len(X)
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
        held = []                           # (from, to, carrier) in points of the line
        for t in r.touches:
            still = t.until < 0 or t.ground < 0 or self._frame < t.until or self._frame - t.until == newest
            e = t.e if still else t.ground
            if t.at is not None:
                k = 0 if t.at == 0 else n - 1
                held.append((k, k, e))
                continue
            W = added(t.ob, kept=self._kept) @ _world(t.ob)
            got = K.touching(X, W[:3, :3] @ t.point + W[:3, 3], None if t.axis is None else W[:3, :3] @ t.axis, t.radius)
            if got is not None:
                held.append((*got, e))
        w = K.spread(s, held, len(r.carriers))
        if r.bed is not None:
            bed, water, g = r.bed
            ship = [h for h in held if h[2] != g]
            w = K.into_sea(w, X[:, 2], max((h[1] for h in ship), default=0), bed, water, g)
        return w

    def shares(self, r: Ride, w: np.ndarray) -> np.ndarray:
        """(points, groups): the carriers' weights, summed per page group other than the node's own."""
        return np.stack([w[:, [k for k, c in enumerate(r.carriers) if c.group == g]].sum(axis=1) for g in r.groups],
                        axis=1) if r.groups else np.zeros((len(w), 0))

    def rings(self, ob, co: np.ndarray, count: int, dg) -> np.ndarray:
        """A tube's points (``count`` rings, its own coordinates, as drawn now) as the file takes them."""
        r = self.items[ob.name]
        N = np.array(ob.evaluated_get(dg).matrix_world, np.float64)
        T = self.truth(r) @ N
        X = (co @ T[:3, :3].T + T[:3, 3]).reshape(count, -1, 3)
        r.line = X.mean(axis=1)
        w = r.w = self._weights(r, r.line)
        r.last = self.shares(r, w)
        M = np.linalg.inv(N) @ self._moves(r)
        out = np.einsum("ne,eij,nkj->nki", w, M[:, :3, :3], X) + np.einsum("ne,ei->ni", w, M[:, :3, 3])[:, None]
        return out.reshape(-1, 3)

    def loose(self, ob, co: np.ndarray, dg) -> np.ndarray:
        """The points of any other shape (a chain the app draws as one mesh): each by the spot of the chain's line of pins it
        is at – the first link is its bracket's, the last link the other's, from one to the other along the links."""
        r = self.items[ob.name]
        N = np.array(ob.evaluated_get(dg).matrix_world, np.float64)
        T = self.truth(r) @ N
        X = co @ T[:3, :3].T + T[:3, 3]
        M = self._moves(r)
        line, lw = self._pins(r)
        w = K.along(X, line, lw)

        def go(p, by):
            return np.einsum("ne,eij,nj->ni", by, M[:, :3, :3], p) + np.einsum("ne,ei->ni", by, M[:, :3, 3])
        if r.groups:                        # the page moves it on: the line and its shares go along (web/fr_ride.js)
            sc = self.scene
            t = (self._frame - sc.frame_start) * sc.render.fps_base / sc.render.fps if self.animated else 0.0
            r.shape = {"rg": list(r.groups), "rb": r.base, "t": round(t, 6),
                       "line": [round(float(v), 5) for v in go(line, lw).ravel()],
                       "lw": [round(float(v), 5) for v in self.shares(r, lw).ravel()]}
        back = np.linalg.inv(N)
        return go(X, w) @ back[:3, :3].T + back[:3, 3]

    def _pins(self, r: Ride) -> tuple:
        """(the line of a chain's pins in the world as the app has it, (pins, carriers) weights)."""
        from . import flex
        ends = [t for t in r.touches if t.at is not None]
        it = next((x for x in self.scene.fresing.flex if x.name == r.flex), None)
        line = flex.pins_now(self.scene, it) if it is not None and it.kind == "CHAIN" else np.zeros((0, 3))
        if len(line) < 2 and it is not None and len(ends) > 1:                # (no pins: straight from end to end)
            line = np.array([(added(t.ob, kept=self._kept) @ _world(t.ob) @ np.array([*p, 1.0]))[:3]
                             for t, p in ((ends[0], it.a_point), (ends[-1], it.b_point))])
        if len(line) < 2:
            line = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
        n = len(line)
        w = np.zeros((n, len(r.carriers)))
        if len(r.carriers) == 1 or len(ends) < 2:
            w[:, ends[0].e if ends else 0] = 1.0
        else:
            u = np.clip((np.arange(n) - 1.0) / max(n - 3.0, 1.0), 0.0, 1.0) if n > 3 else np.arange(n) / (n - 1.0)
            w[:, ends[0].e] += 1.0 - u
            w[:, ends[-1].e] += u
        return line, w

    # -- parts that move as one piece (chain links, what is fitted on a cable)
    def _now(self, r: Ride) -> tuple:
        c = r.cable
        return self._moves(r), self.truth(r), None if c is None else c.line, None if c is None else c.w

    def _turn(self, r: Ride, now: tuple, place: np.ndarray) -> tuple:
        """(the place for the file, the page's shares) from its place as drawn (the model at rest)."""
        M, truth, line, lw = now
        X = truth @ place
        if len(r.carriers) == 1:
            return M[0] @ X, np.zeros(0)
        w = np.zeros(len(r.carriers))
        if r.cable is not None:
            if line is None:
                w[0] = 1.0
            else:
                w = lw[int(np.argmin(np.linalg.norm(line - (X[:3, :3] @ r.middle + X[:3, 3]), axis=1)))]
        else:
            ends = [t.e for t in r.touches if t.at is not None] or [0]
            w[ends[0]] += 1.0 - r.share
            w[ends[-1]] += r.share
        return K.stiff(np.einsum("e,eij->ij", w, M)) @ X, self.shares(r, w[None])[0]

    def rigid(self, ob, place) -> np.ndarray:
        """The place for the file of such a part at the moment set."""
        r = self.items[ob.name]
        out, r.last = self._turn(r, self._now(r), np.array(place, np.float64))
        return out

    def note(self, names_: list) -> None:
        """This frame's sums for those parts, kept for ``track``."""
        for n in names_:
            r = self.items[n]
            r.frames.append(self._now(r))

    def track(self, name: str, places: np.ndarray) -> tuple:
        """((F, 4, 4) places for the file, (F, groups) shares) from the places as drawn at every frame noted."""
        r = self.items[name]
        got = [self._turn(r, now, np.asarray(p, np.float64)) for now, p in zip(r.frames, places)]
        r.frames = []
        return np.stack([g[0] for g in got]), np.stack([g[1] for g in got])


def _middle(ob) -> np.ndarray:
    """The middle of an object's own mesh (its coordinates)."""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return 0.5 * (co.min(axis=0) + co.max(axis=0)).astype(np.float64)


# ---------------------------------------------------------------------------
# around the export
# ---------------------------------------------------------------------------

class held:
    """While an export reads the model at rest: hoses and cables are not worked out anew for the ship that lies still
    (a project without a built animation solves them live). They stay the app's shapes of the moment, as built ones do."""

    def __enter__(self):
        from . import flex, paths
        flex._STATE["busy"] += 1
        paths._STATE["busy"] += 1
        return self

    def __exit__(self, *_exc):
        from . import flex, paths
        flex._STATE["busy"] -= 1
        paths._STATE["busy"] -= 1
        return False
