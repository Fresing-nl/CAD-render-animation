"""The ship's six rows C11 – C16 in 8 Lifting plan (task 0858e): a crane that stands on a vessel in the sea of the scene.

* ``stand``: does the crane move with a vessel, and which one. On land, on a quay, with Vessel motion off: None, and nothing
  of this module shows.
* ``Look``: what the crane, its load and the sea give for the sums (``core/lifting_ship``) – read once, no frame is set. The
  ship lies where she was put for ten minutes that count and ten before them; the film's length plays no part.
* ``live_rows``: the pose shown, once it stands still. ``along``: the worst moment of the built path, a generator (the check's
  operator runs it in slices, a script to its end).
* ``sheet``: the sea, the winch and the typed limits in words for the plan sheet, and what the rows leave out.

What stops a row from being green is said in its words, with the field that brings the number (``ENTER``). The sums'
own rules: ``tasks/0858/SHIP-API.md``.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace

import bpy
import numpy as np
from bpy.props import FloatProperty

from ..core import lifting as core
from ..core import lifting_frame as LF
from ..core import lifting_path as P
from ..core import lifting_reach as LR
from ..core import lifting_ship as K
from ..core import lifting_ship_path as SP
from ..core import units, units_text as ut
from . import joints, lifting
from . import winch_sea as WS

IDS = SP.IDS
STILL_FOR = 0.3                      # s: the pose shown is worked out once it stood this long (as the clearance)
SAME_SEA = 0.05                      # m: a wave height typed this near the sea's is the sea's
PLUMB = 0.1                          # degrees: more than this, and the crane does not stand upright as the ship lies still
HANGS = 0.3                          # m: a load this near over something stands on it, or is lifted off it
WORKING, NOT_YET = "being worked out", "not looked at yet: Check along the path again"
STATS = {"live": 0, "decks": 0}      # what was really worked out (tests)


def _changed(self, context) -> None:
    from . import lifting_path
    lifting_path.forget_live()


CRANE_PROPS = {
    "sea_allowed": FloatProperty(
        name="Hook may move", default=0.0, min=0.0, soft_max=5.0, precision=2, unit="LENGTH", update=_changed,
        description="How far the hook may still go up and down in this lift, each way from its middle. "
                    "The row Left at the hook compares with it. 0 = not entered: that row stays grey"),
    "sea_daf": FloatProperty(
        name="Dynamic factor", default=0.0, min=0.0, soft_max=3.0, precision=2, update=_changed,
        description="The factor (DAF) your engineer planned the slings and shackles with, for example 1.30: the load may weigh "
                    "so many times its weight for a moment. The row Peak weight compares with it. 0 = not entered: that "
                    "row stays grey"),
    "sea_stiffness": FloatProperty(
        name="Crane and rope give", default=0.0, min=0.0, soft_max=10000.0, precision=0, update=_changed,
        description="How stiff the crane and its rope are together at the hook, in tonnes per metre, from the crane's maker. "
                    "It is needed when the load is lifted off something that moves otherwise than the crane. 0 = not entered"),
}

AT = "Equipment > Limits at sea"
WINCH = "Equipment > Winch and leads"
ENTER = {                            # check id -> (what K calls it, the sentence that says where to type it)
    "C11": (("a chart for this set-up", f"Enter the crane's chart for a wave height with Set up this crane."),),
    "C12": (("lead limit", f"Enter the crane's off-lead and side-lead limits under {WINCH}."),),
    "C13": (("winch's", f"Enter the winch's numbers under {WINCH}."),),
    "C14": (("the motion this lift allows", f"Enter the motion the hook may still make under {AT}."),
            ("winch's", f"Enter the winch's numbers under {WINCH}."), ("passive unit's", f"Enter the unit's numbers under {WINCH}."),
            ("the deck the load stands on", "Pick the deck at Winch at sea > Holds still against.")),
    "C15": (("dynamic factor (DAF)", f"Enter the dynamic factor of the slings under {AT}."),
            ("stiffness", f"Enter how much crane and rope give under {AT}."),
            ("winch's", f"Enter the winch's numbers under {WINCH}."), ("passive unit's", f"Enter the unit's numbers under {WINCH}.")),
}


# =====================================================================================================================
# the crane, her ship and the sea
# =====================================================================================================================

@dataclass
class Stand:
    """The crane on her ship: ``ship`` the vessel of the list (None: the scene's one vessel), ``how`` "" or "LEVEL", ``why``
    why her motion is not known for the sums ('' = it is)."""
    joint: object
    ship: object
    rig: object
    how: str = ""
    why: str = ""

    @property
    def uid(self) -> str:
        return self.ship.uid if self.ship is not None else ""


def stand(scene, crane) -> Stand | None:
    """How the crane goes along with a vessel; None: it stands still, or the sea does."""
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if crane is None or crane.root is None or not VM.effective(scene):
        return None
    j = WS.hoist(scene, crane)
    if j is None:
        return None
    rig, how = WS._stands(j)
    if rig is None:
        return Stand(j, None, None, "", how) if how and how not in ("STILL", "LEVEL") else None
    if how == "STILL":
        return None
    sh = WS._ship_of_rig(scene, rig)
    why = how if how not in ("", "LEVEL") else ""
    if not why and len(VS.ships(scene)) and (sh is None or VS.hull(scene, sh) is None):
        why = "goes with no vessel of the list"
    return Stand(j, sh, rig, how if how == "LEVEL" else "", why)


def shared(scene, load) -> bool:
    """The load hangs on several cranes: that lift has its own check (task 0858f)."""
    from . import lifting_multi as ML
    return load is not None and ML.of_load(scene, load) is not None


@dataclass
class Sea:
    """The sea of the scene for one ship: its name, Hs (m, as drawn), where the waves come from as she lies, how much of the
    motion the scene shows (1 = all)."""
    name: str
    hs: float
    waves: str
    strength: float

    @property
    def words(self) -> str:
        return f"{self.name}, Hs {ut.dist(self.hs, 1)}, {self.waves}"


def sea(scene, ship=None) -> Sea:
    from ..core import vessel_motion as MV
    from . import sea_settings
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    s, v = scene.fresing, VM.settings(scene)
    rows = VS._sea(scene)[0]
    hs = 4.0 * math.sqrt(sum(float(r[0]) ** 2 for r in rows) / 2.0)
    deg = VM.waves_from(scene)[1] if VM.spec(s) is not None else MV.HEADING_DEG.get(v.heading, 45.0)
    if ship is not None:
        h = VS.hull(scene, ship)
        deg += math.degrees(h.psi) - VM._bow(s)                 # (the scene's Waves from is told from the deck's own bow)
    deg = (deg + 180.0) % 360.0 - 180.0
    kind = MV.heading_of_deg(deg)
    side = "" if abs(abs(deg) - 90.0) >= 89.0 else " from starboard" if deg > 0 else " from port"
    waves = MV.HEADINGS[kind][0].lower() + side if kind else f"waves {ut.angle(abs(deg))} off the bow{side}"
    return Sea(sea_settings.title(scene), hs, waves, float(v.strength) / 100.0)


_DECKS: dict = {}                    # key -> (K.Deck, turn0, origin): numbers only


_PIVOT: dict = {}                    # what the hull is made from -> the point she turns about


def _pivot(scene):
    """``vessel_motion.pivot`` of the scene's own vessel, kept: it builds the deck's hull each time (8 ms), and a redraw asks."""
    from . import ship, surroundings
    from . import vessel_motion as VM
    s, v, root, at = scene.fresing, VM.settings(scene), surroundings.root_object(), VM._sea_object()
    if root is None or at is None:
        return VM.pivot(scene)
    f = lambda x: tuple(round(float(c), 6) for c in x)                                                   # noqa: E731
    place = lambda ob: f(c for row in (*ob.matrix_basis, *ob.matrix_parent_inverse) for c in row)        # noqa: E731
    key = (scene.name, v.pivot_mode, f(v.pivot), s.background, root.get("fr_kind"), f(root.get("fr_min", ())), f(root.get("fr_max", ())),
           place(root), place(at), at.parent == root, s.env_detail, round(float(s.water_level), 6), s.env_look, repr(ship.current(s)))
    if key not in _PIVOT:
        while len(_PIVOT) >= 6:
            _PIVOT.pop(next(iter(_PIVOT)))
        _PIVOT[key] = tuple(VM.pivot(scene))
    return _PIVOT[key]


def _hull_key(scene, sh) -> tuple:
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if sh is None:
        return tuple(round(float(x), 5) for x in _pivot(scene))
    h = VS.hull(scene, sh)
    return (sh.uid, round(h.psi, 6), round(h.length, 4), round(h.beam, 4), round(float(sh.roll_period), 4),
            *(round(float(x), 5) for x in (*h.pivot, *h.mid)))


def deck_of(scene, sh, how: str = "") -> tuple:
    """(``lifting_ship.Deck`` over the ten minutes that count and ten before them, her turn, her origin): a place p as she
    lies still is turn.T @ (p − origin) on her."""
    from . import vessel_motion as VM
    key = (VM.motion_key(scene, seabed=False), _hull_key(scene, sh), how, SP.STEP)
    got = _DECKS.get(key)
    if got is None:
        start = int(round(K.LEAD / SP.STEP))
        t = SP.STEP * (np.arange(start + int(round(K.STRETCH / SP.STEP)) + 1) - start)
        ride = WS._own_level(WS._ride(scene, sh, t, False), how)
        d = ride.deck
        while len(_DECKS) >= 6:
            _DECKS.pop(next(iter(_DECKS)))
        got = _DECKS[key] = K.Deck(t, d.o, d.R, start, bool(d.moves)), np.asarray(ride.turn0, float), np.asarray(ride.origin, float)
        STATS["decks"] += 1
    return got


# =====================================================================================================================
# what the load stands on
# =====================================================================================================================

@dataclass
class Thing:
    """What a load stands on or a winch holds against. ``kind``: OWN (goes with the crane's own ship), SHIP (another vessel),
    STILL (a quay, the ground, the seabed), ADRIFT (moves in a way that is not known here)."""
    kind: str
    name: str
    ship: object = None

    def same(self, other) -> bool:
        return other is not None and self.kind == other.kind and (
            self.kind != "SHIP" or self.ship.uid == other.ship.uid)


def thing(scene, st: Stand, ob) -> Thing:
    from . import build
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if ob is None:
        return Thing("STILL", "the ground")
    name = str(ob.get(build.PROP_NAME, ob.name))
    if WS._floats(ob):
        return Thing("ADRIFT", name)
    if len(VS.ships(scene)):
        sh = VS.ship_of(scene, ob)
        if sh is None or VS.hull(scene, sh) is None:
            return Thing("STILL", name)
        return Thing("OWN", name) if sh.uid == st.uid else Thing("SHIP", sh.name, sh)
    if VM.rig_of(ob) is not None and VM.surface_mode(scene, ob) != "STILL":
        return Thing("OWN", name)
    return Thing("STILL", name)


@dataclass
class End:
    """One end of the lift: ``which`` "take" / "put", what the load stands on there, the hook's place (world, at rest)."""
    which: str
    on: Thing
    xy: tuple
    free: float


def ends(scene, st: Stand, crane, load, anim) -> list | None:
    """The two ends of a proposed lift; None: it is not known what the load stands on (an animation of the user's own, a lift
    of another crane or load)."""
    from . import lifting_landing as LD
    d = LD.ground_of(anim)
    if not d or d.get("crane") != crane.name or load is None or d.get("load") != load.name:
        return None
    out = []
    for k in ("take", "put"):
        e = d.get(k)
        if e is None:
            continue
        ob = LD._support(scene, e.get("on"))
        if e.get("on") and ob is None:
            out.append(End(k, Thing("ADRIFT", str(e["on"].get("name", "what it stood on"))), tuple(e["xy"]), float(e["free"])))
        else:
            out.append(End(k, thing(scene, st, ob), tuple(e["xy"]), float(e["free"])))
    return out


# =====================================================================================================================
# the lift for the sums
# =====================================================================================================================

class Look:
    """What every pose of the lift shares. ``lift(values, tip, hook, …)`` is one pose; ``row(result)`` a row of the plan with
    what this module knows beside the sums."""

    def __init__(self, scene, crane, load, st: Stand):
        from . import lifting_deck as LDK
        from . import lifting_hook_choice as HC
        from . import lifting_path as LP
        from . import lifting_rig as RG
        from . import vessel_motion as VM
        from . import vessel_sail as VS
        self.scene, self.crane, self.load, self.stand = scene, crane, load, st
        self.deck, self.turn, self.origin = deck_of(scene, st.ship, st.how)
        self.sea = sea(scene, st.ship)
        ck = LP.checks(scene, crane, load, clearance=False)
        from . import cable_lift, lifting_landing
        # The ship's motion is checked with the load free, even if Check starts on the bed.
        free = lifting_landing.clipped(scene, crane)
        ck = LP.at_frame(scene, crane, load, ck, free(scene.frame_current))
        self.plan, self.charts, self.rig = ck.plan, list(ck.charts or ()), lifting.rig_of(crane)
        self.setup = lifting.setup(scene, crane)
        self.limits = ck.plan.limits
        self.winch, self.unit = WS.numbers_of(crane)
        off, side = LDK.leads_of(crane)
        r = lambda v, d=6: round(float(v), d) or None                                                    # noqa: E731
        self.daf = r(crane.sea_daf)
        typed = r(crane.hs, 4)
        self.typed_low = typed is not None and typed < self.sea.hs - SAME_SEA
        self.hs = typed if typed is not None and not self.typed_low else self.sea.hs
        near = min(LR.wave_heights(self.charts), key=lambda h: abs(h - self.hs), default=None)
        if near is not None and abs(near - self.hs) <= SAME_SEA:     # (the sea's 1.02 m is read in the chart for 1.0 m)
            self.hs = near
        self.hs = round(self.hs, 2) if near == self.hs else math.ceil(self.hs * 100.0 - 1e-6) / 100.0
        with VM.at_rest(scene):
            _tip, hook, _axis = WS._pose(scene, st.joint)
            self.root = np.array(crane.root.matrix_world, float)
            cog = lifting.cog_world(load) if load is not None else None
            self.hung = bool(cog is not None and load.rig_state == "HUNG" and load.hung_on == crane.name)
            if self.hung:
                S = RG.to_still(load)
                cog = (S @ np.r_[np.asarray(cog, float), 1.0])[:3]
                self.below = max(float(hook[2] - cog[2]), 0.0)
                low = LP.load_bottom(load)
                self.bottom = self.below if low is None else max(float(hook[2] - low), self.below)
            else:
                self.below = self.bottom = 0.0
        self._sets: dict = {}
        self.floor: dict = {}                                   # check id -> the least its colour may be
        self.more: dict = {c: [] for c in IDS}                  # … -> sentences behind its words
        if cable_lift.load_key(scene, crane):
            self._grey(IDS, "The ship's checks leave out changes in the length of cable on the hook.")
        # the winch: what it does, and why it does not
        self.mode = WS.core.MODE_KEYS[crane.sea_mode]
        self.holds = None                                       # the Thing it holds still against (None: the seabed)
        gone = WS.core.missing(self.mode, self.winch, self.unit) if self.mode != K.OFF else []
        why = WS.state(scene, crane, st.joint) if not gone else ""
        if self.mode != K.OFF and crane.sea_on and not why:
            other, name, _w = WS.against(scene, crane, st.joint)
            self.holds = Thing("SHIP", name, other) if other is not None else Thing("STILL", name)
        if self.mode == K.TENSION and self.holds is None and not why:
            why = "Constant tension needs the deck the load stands on: pick it at Holds still against"
        if HC.in_use(crane):
            self.mode = K.OFF
            self._grey(("C13", "C14"), "The hook is fixed to the boom's end: no winch holds it.")
        elif why and self.mode != K.OFF:
            self.mode = K.OFF
            self._grey(("C13", "C14"), why.rstrip(".") + ": looked at as with Winch at sea on Off.")
        elif self.mode == K.OFF:
            self.more["C13"].append("Pick a mode at Equipment > Winch at sea to look at the winch.")
        # the sea of the scene against what is looked at
        if self.sea.strength < 0.995:
            self._grey(IDS, f"Vessel motion is on {self.sea.strength * 100:.0f} % of this sea's: set its strength to 100 %.")
        if self.typed_low:
            self.more["C11"].append(f"Waves, Hs is entered as {ut.dist(crane.hs, 1)}, the sea of the scene has "
                                    f"{ut.dist(self.sea.hs, 1)}: the sea's counts.")
        elif typed is not None and typed > self.sea.hs + SAME_SEA:
            self.more["C11"].append(f"Read for the {ut.dist(typed, 1)} entered at Waves, Hs; the sea of the scene has "
                                    f"{ut.dist(self.sea.hs, 1)}.")
        sails = [v for v in (st.ship, self.holds.ship if self.holds is not None else None) if v is not None]
        if any(VS.has_line(v) for v in sails):
            self._grey(IDS, "She sails in the film: these numbers are for her lying where she was put; under way the waves meet "
                            "her otherwise.")
        if not self.hung:
            self.more["C16"].append("The load does not hang on this hook yet: the rope is taken to the hook only.")
            self._grey(("C12", "C15", "C16"), "")
        up = self.root[:3, :3] @ np.asarray(self.rig.up, float)
        tilt = math.degrees(math.atan2(math.hypot(up[0], up[1]), up[2]))
        if tilt > PLUMB:                                        # (list, trim, a pedestal that leans: the sums take an upright crane)
            self._grey(("C11", "C12"), f"The crane stands {ut.deg(tilt, 1)} out of plumb while the ship lies still: that is not in "
                                       "the lean and the lever arm.")
        if self._heave_unit():
            self._say("C14", "That is the hook, above the passive heave unit in the gear.")
            self._grey(("C15",), "The gear has a passive heave unit: how the load moves under it is not worked out.")
        self.lead = (off, side)
        self.base = dict(load=float(self.plan.load_kg) * max(float(self.plan.contingency), 0.0), rigging=float(self.plan.rigging_kg),
                         hook_block=float(self.plan.hook_block_kg), mode=self.mode, winch=self.winch, unit=self.unit,
                         stiffness=(float(crane.sea_stiffness) * 1000.0 * K.G) or None, hs=round(self.hs, 4), off_limit=off,
                         side_limit=side, allowed=r(crane.sea_allowed), daf=max(self.daf, 1.0) if self.daf else None)
        self.pick_ups: list = []                                # words on lifting off, for the sheet

    def _grey(self, ids, why: str) -> None:
        for c in ids:
            self.floor[c] = core.NOT_CHECKED
            if why and why not in self.more[c]:
                self.more[c].append(why)

    def _heave_unit(self) -> bool:
        from . import lifting_inhook as IH
        try:
            return self.load is not None and IH.heave_unit(self.scene, self.load)[0] is not None
        except ValueError:                                      # (its numbers do not go together: it is there)
            return True

    # -- one pose ------------------------------------------------------------------------------------------------------
    def on_ship(self, p) -> np.ndarray:
        return self.turn.T @ (np.asarray(p, float) - self.origin)

    def world(self, p_mm) -> np.ndarray:
        return (self.root @ np.r_[np.asarray(p_mm, float) / 1000.0, 1.0])[:3]

    def _foot(self, vals, tip) -> np.ndarray:
        rig = self.rig
        if getattr(rig, "frame", False):                        # an A-frame turns about its hinges, it does not slew
            hinge = self.world(rig.hinge)
            out = self.root[:3, :3] @ np.asarray(rig.out, float)
            out = out / np.linalg.norm(out)
            across = np.cross([0.0, 0.0, 1.0], out)
            q = hinge + across * float((tip - hinge) @ across)  # (straight behind the sheave: it has no side of its own)
            if float((tip - q)[:2] @ out[:2]) < 0.5:
                q = q - out * (0.5 - float((tip - q)[:2] @ out[:2]))
            return q
        c, f = self.world(rig.slew_centre(vals)), self.world(rig.point(rig.role["luff"], vals))
        return np.array([c[0], c[1], f[2]])

    def _charts_at(self, vals) -> list:
        """The charts of the one set-up crane use is read from, for every wave height the crane has them for."""
        rig = self.rig
        if getattr(rig, "frame", False):
            tilt, out = rig.boom_angle(vals), []
            key = ("tilt", round(tilt, 3))
            if key not in self._sets:
                for t in self.charts:
                    got = LF.rated([t], tilt, bool(self.setup.get("moving", True)), t.hs)
                    cfg = {} if t.hs is None else {"hs": float(t.hs)}
                    out.append(core.Chart([0.001, 1000.0], [got.capacity or None] * 2, cfg))      # (one load at any radius)
                self._sets[key] = out
            return self._sets[key]
        boom, jib = rig.boom_length(vals), rig.jib_length()
        key = (round(boom, 4), jib)
        if key not in self._sets:
            c, _note = LR.chart_for(self.charts, boom, {k: v for k, v in self.setup.items() if k != "hs"}, jib)
            rest = lambda q: {k: v for k, v in q.config.items() if k != "hs"}                            # noqa: E731
            self._sets[key] = [] if c is None else [q for q in self.charts if rest(q) == rest(c)]
        return self._sets[key]

    def lift(self, vals, tip, hook, hoisting: float = 0.0, against: tuple | None = None, stands: bool = True) -> K.Lift:
        """``tip``, ``hook``: world, as the ship lies still. ``against``: (deck, turn, origin) of what the load stands on –
        or, ``stands`` False, of what the winch follows while the load hangs free."""
        rope = float(np.linalg.norm(np.asarray(tip) - hook)) + self.below
        at = None
        if against is not None:
            deck, turn, origin = against
            under = np.array([tip[0], tip[1], hook[2] - self.bottom])
            at = tuple((turn.T @ (under - origin)).tolist())
        return K.Lift(tip=tuple(self.on_ship(tip).tolist()), foot=tuple(self.on_ship(self._foot(vals, tip)).tolist()),
                      rope=max(rope, 0.1), hoisting=float(hoisting), against=None if against is None else against[0], at=at,
                      stands=bool(stands),
                      charts=self._charts_at(vals), **self.base)

    # -- against what --------------------------------------------------------------------------------------------------
    def deck_under(self, on: Thing) -> tuple:
        if on.kind == "SHIP":
            return deck_of(self.scene, on.ship)
        return self._quay

    @property
    def _quay(self) -> tuple:
        got = getattr(self, "_fixed", None)
        if got is None:
            got = self._fixed = K.fixed(self.deck), np.eye(3), np.zeros(3)
        return got

    def main(self) -> tuple | None:
        """What the hook is held against through the whole lift."""
        return None if self.holds is None or self.mode == K.OFF else self.deck_under(self.holds)

    def at_end(self, end: End | None) -> tuple | None:
        """What the load is lifted off (or set down on) at this end, when that is to be looked at beside the free lift; what
        cannot be judged there is said and made grey."""
        if end is None:
            return None
        on, verb = end.on, "stands on" if end.which == "take" else "comes down on"
        follows = self.mode in (K.ACTIVE, K.TENSION)
        # (without a chart for wave heights the weight for a moment is in Chart at sea too)
        blind = ("C14", "C15") if LR.wave_heights(self.charts) else ("C11", "C14", "C15")
        if on.kind == "OWN":
            if self.mode != K.OFF:
                self._grey(blind, f"The load {verb} the crane's own ship: with the winch on {K.MODES[self.mode]} the hook moves "
                                  "against her deck as the boom's end does. That moment is not looked at: these numbers are for "
                                  "the load hanging free of her.")
            return None
        if on.kind == "ADRIFT":
            self._grey(("C12", *blind), f"The load {verb} {on.name}, whose motion is not known here.")
            return None
        from . import vessel_sail as VS
        if on.kind == "SHIP" and VS.has_line(on.ship):
            self._grey(("C12", *blind), f"The load {verb} {on.name}, which sails in the film: how she moves under way is not "
                                        "looked at.")
            return None
        if self.mode != K.OFF and on.same(self.holds):
            self._say("C15", f"The load {verb} {on.name}: the pull at that moment is in it.")
            return self.main()
        if follows and (on.kind == "SHIP" or self.holds is not None):
            self._grey(("C12", *blind), f"The load {verb} {on.name}, but the winch holds the hook still against "
                                       f"{self.holds.name if self.holds is not None else WS.SEABED}: pick {on.name} at Holds still "
                                       "against, or look at that end by itself.")
            return None
        self._say("C15", f"The load {verb} {on.name}: the pull at that moment is in it.")
        return self.deck_under(on)

    def _say(self, cid: str, text: str) -> None:
        if text not in self.more[cid]:
            self.more[cid].append(text)

    # -- a row ---------------------------------------------------------------------------------------------------------
    def row(self, r: core.Result, t: float | None = None) -> P.Row:
        more = list(self.more[r.check])
        text = r.message.lower()
        if r.status == core.NOT_CHECKED or "not entered" in text:
            more += [say for what, say in ENTER.get(r.check, ()) if what.lower() in text]
        out = SP.row_of(r, self.limits, t, more, self.floor.get(r.check))
        if r.check == "C11" and not out.value and out.status == core.RED:
            out.value = "no chart"
        if r.check == "C11" and getattr(self.rig, "frame", False):
            self._frame_words(r, out, more)
        return out

    def _frame_words(self, r, out: P.Row, more) -> None:
        """An A-frame is rated by its tilt, not by a radius."""
        if r.use is None or not r.limit:
            head = f"No load at this tilt in waves of {ut.dist(self.hs, 1)}" if r.status == core.RED else \
                "The A-frame has no load per tilt angle"
            out.limit = "no load" if r.status == core.RED else ""
        elif r.details.get("hs_column") is not None:
            head = f"A-frame at {r.use * 100:.0f} % of its load at this tilt in waves of {ut.dist(self.hs, 1)}"
        else:
            head = f"A-frame at {r.use * 100:.0f} % of its load at this tilt in still water, with the weight for a moment"
        words = "" if out.status != r.status else f" – {r.words.lower()}"
        out.words = " ".join([f"{head}{words}.", *[str(x) for x in (*r.notes, *more) if x]])

    def how(self, r: core.Result, n: K.Numbers, lift: K.Lift) -> str:
        return SP.how(r, n, lift, frame=bool(getattr(self.rig, "frame", False)))


# =====================================================================================================================
# the film
# =====================================================================================================================

@dataclass
class Film:
    """The built lift: where the rope's top and the hook are at frame 1 … (as the ship lies still, without what the winch
    pays out against the waves), and the hook's own speed along the rope (m/s)."""
    tips: np.ndarray
    hooks: np.ndarray
    speed: np.ndarray

    def end_speed(self, f: int) -> float:
        """The hoist's speed as the load is lifted off (or set down) at frame ``f``: the fastest while the hook is within
        ``HANGS`` of its height there."""
        i = min(max(int(f) - 1, 0), len(self.speed) - 1)
        near = np.abs(self.hooks[:, 2] - self.hooks[i, 2]) <= HANGS
        far = np.flatnonzero(~near)
        a = far[far < i].max() + 1 if (far < i).any() else 0
        b = far[far > i].min() if (far > i).any() else len(near)
        return float(self.speed[a:b].max())


def film(scene, st: Stand, frames: int) -> Film:
    with WS.slack(scene):                                       # (without what the winch pays out against the waves)
        tips, hooks, _axes = WS._film_places(scene, [st.joint], frames)[st.joint.name]
    fps = scene.render.fps / scene.render.fps_base
    long_ = np.linalg.norm(tips - hooks, axis=1)
    return Film(tips, hooks, np.abs(np.gradient(long_)) * fps if len(long_) > 1 else np.zeros(len(long_)))


_FILM: dict = {"key": None, "film": None}


def film_kept(scene, st: Stand, crane, frames: int, root) -> Film:
    """``film`` for the pose shown: kept as long as the crane's keys and its place are the same (reading it takes 0.2 s)."""
    from . import lifting_path as LP
    key = (scene.name, st.joint.name, st.uid, frames, LP.keys_print(scene, crane), tuple(np.round(np.ravel(root), 5)),
           scene.render.fps, scene.render.fps_base, round(float(st.joint.swing_top), 5))
    if _FILM["key"] != key:
        _FILM.update(key=None, film=film(scene, st, frames))
        _FILM["key"] = key
    return _FILM["film"]


def film_key(scene, crane, load) -> tuple:
    """The frame, while the lift's film is built: the hoist's speed counts in the pose shown too. () on land."""
    from . import lifting_path as LP
    if stand(scene, crane) is None:
        return ()
    anim = LP.path_anim(scene)
    built = anim is not None and scene.fresing.anim_baked == anim.name
    return (int(round(scene.frame_current)) if built else None, *load_key(scene, crane, load))


def load_key(scene, crane, load) -> tuple:
    """The centre of gravity in the load's own frame (its marker can be moved by hand); () on land."""
    if load is None or stand(scene, crane) is None:
        return ()
    mk = load.marker
    if mk is not None and mk.name in bpy.data.objects:
        own = mk.matrix_basis if mk.parent is None else mk.matrix_parent_inverse @ mk.matrix_basis
        return (tuple(round(float(x), 5) for x in own.translation),)
    return (tuple(round(float(x), 5) for x in load.cog_local),)


def beneath(scene, st: Stand, load) -> tuple | None:
    """(how far the load hangs above what is under it, that Thing – None: open water, nothing), as the ships lie still."""
    from . import lifting_rig as RG
    from . import surroundings, swing
    from . import vessel_motion as VM
    with VM.at_rest(scene):
        ignore = RG.ignored(scene, load) | swing._water(scene)
        others = RG.on_other_hooks(scene, ignore)               # (another crane's load counts where it hangs still: task 0928)
        gap = RG.ground_gap(scene, load, base=(RG.load_points(load, rest=True), ignore, others))
        if gap is None:
            return None
        x, y, z = gap["at"]
        top = RG.hit_below(scene, (x, y), z + max(-gap["gap"], 0.0) + 0.05, ignore,
                           RG.Hanging(scene, others) if others else None)
        if top is not None and z - top[0] <= gap["gap"] + 0.01:
            return float(gap["gap"]), thing(scene, st, top[1])
        if surroundings.waterline(scene) is not None:
            return math.inf, None
        return float(gap["gap"]), thing(scene, st, None)


# =====================================================================================================================
# the crane use's own row
# =====================================================================================================================

def crane_use_at_sea(row: P.Row, scene, crane, st: Stand | None) -> P.Row:
    """C1 on a ship: its chart is for still water or for lower waves than the sea of the scene has. Then it is no answer for
    this sea, and never green."""
    if st is None or row.id != "C1" or row.status == core.NOT_CHECKED:
        return row
    s = sea(scene, st.ship)
    if crane.hs >= s.hs - SAME_SEA and LR.wave_heights(lifting.charts_of(crane)):
        return row
    if row.status == core.OK:
        row.status = core.NOT_CHECKED
        row.words = row.words.split(" – ")[0].rstrip(".") + "."
    row.words += (f" That is {'the chart for still water' if crane.hs <= 0.0 else f'for waves of {ut.dist(crane.hs, 1)}'}: the sea "
                  f"has {ut.dist(s.hs, 1)}, see Chart at sea.")
    return row


# =====================================================================================================================
# the pose shown
# =====================================================================================================================

_LIVE: dict = {"key": None, "seen": 0.0, "rows": None, "row_key": None, "how": {}, "timer": False}


def settings_key(scene, crane) -> tuple:
    """What beside the pose, the load and the ship's motion the six rows hang on."""
    from . import lifting_deck as LDK
    w, u = WS.numbers_of(crane)
    f = lambda v: round(float(v), 6)                                                                     # noqa: E731
    return (crane.sea_mode, crane.sea_on, repr(w), repr(u), tuple(sorted(crane.winch.modes)), LDK.leads_of(crane), f(crane.hs),
            f(crane.sea_allowed), f(crane.sea_daf), f(crane.sea_stiffness))


def live_key(scene, crane) -> tuple:
    """What the plan's own key has to know for a crane on a vessel: the sea, how she lies in it, what the winch holds against and
    what is entered; () on land."""
    from . import vessel_motion as VM
    st = stand(scene, crane)
    if st is None:
        return ()
    hulls = ()
    if not st.why:
        other = WS.against(scene, crane, st.joint)[0]
        hulls = (_hull_key(scene, st.ship), None if other is None else _hull_key(scene, other))
    return settings_key(scene, crane), st.uid, st.how, st.why, VM.motion_key(scene, seabed=False), hulls


def _pose_key(scene, crane, load, st: Stand) -> tuple:
    """Everything the live rows hang on: the pose on the ship, the crane's set-up and charts, the load with its gear, the path's
    ends – and ``live_key``."""
    from . import lifting_landing as LD
    from . import lifting_path as LP
    from . import cable_lift
    tip, hook, _a = WS._pose(scene, st.joint)
    whole = lifting._key(scene, crane, load)
    ends_ = None
    if load is not None:
        anim = LP.path_anim(scene)
        ends_ = (load.rig_state, load.hung_on, load.rig_result, LD.standing(load), anim.name if anim is not None else "",
                 repr(LD.ground_of(anim)), scene.fresing.anim_baked)
    return (scene.name, repr(units.current()), tuple(np.round(tip, 4)), tuple(np.round(hook, 4)), whole[:2], whole[3:], ends_,
            live_key(scene, crane), film_key(scene, crane, load), cable_lift.load_key(scene, crane))


def greys(why: str) -> list:
    return [P.grey(c, why) for c in IDS]


def live_rows(scene, crane, load, force: bool = False) -> list:
    """The six rows at the pose shown, [] when the crane does not move with a ship. Worked out once the pose stood still
    ``STILL_FOR`` s: until then the last ones, marked (always six rows: the panel stays still)."""
    st = stand(scene, crane)
    if st is None or shared(scene, load):
        return []
    if st.why:
        return greys(f"{crane.name} {st.why}: the ship's motion under it is not known")
    from . import lifting_rig as RG
    S = _LIVE
    try:
        # A Size pick changes the set before the next Hang replaces rig_result.
        gear = (load.get(RG.SET_KEY, ""), RG.rigging_mass(load)) if load else None
        key = _pose_key(scene, crane, load, st), gear
    except Exception as exc:  # noqa: BLE001 - said in the rows
        return greys(str(exc).rstrip("."))
    if S["row_key"] == key and S["rows"] is not None:
        return [replace(r) for r in S["rows"]]
    now = time.perf_counter()
    if S["key"] != key:
        S.update(key=key, seen=now)
    # Only a moving pose can wait. Never show the old gear's chart in the meantime.
    if not force and now - S["seen"] < STILL_FOR and (S["rows"] is None or S["row_key"][1] == gear):
        _later()
        if S["rows"] is None:
            return greys(WORKING)
        return [replace(r, words=r.words + " (the pose moved: working it out again)") for r in S["rows"]]
    try:
        rows, S["how"] = _now(scene, crane, load, st)
    except Exception as exc:  # noqa: BLE001 - a sentence of the sums, a part that is gone
        rows, S["how"] = greys(str(exc).rstrip(".")), {}
    S.update(rows=rows, row_key=key)
    return [replace(r) for r in rows]


def live_how() -> dict:
    """How the numbers of the last live rows came about: {check id: words}."""
    return dict(_LIVE["how"])


def _now(scene, crane, load, st: Stand) -> tuple:
    """([P.Row], {check id: how it came about})."""
    from . import lifting_landing as LD
    from . import lifting_path as LP
    STATS["live"] += 1
    look = Look(scene, crane, load, st)
    vals = LD.values(scene, crane)
    tip, hook, _axis = WS._pose(scene, st.joint)
    anim = LP.path_anim(scene)
    f = int(round(float(scene.frame_current) + float(scene.frame_subframe)))
    built = anim is not None and scene.fresing.anim_baked == anim.name
    shown, hoist, end = None, 0.0, None
    if built:                                                   # (the hoist's own speed at this frame of the film)
        at_vals, _keys, (_f0, f1) = LP.reader(scene, crane)
        if 1 <= f <= int(f1):
            there = at_vals(float(f))
            if all(abs(float(there.get(k, v)) - float(v)) < 0.5 for k, v in vals.items()):       # (mm, degrees: not moved by hand)
                shown = film_kept(scene, st, crane, int(f1), look.root)
                tip, hook, hoist = shown.tips[f - 1], shown.hooks[f - 1], float(shown.speed[f - 1])
    if look.hung:
        a, b = LD.span(scene, crane) if built else (None, None)
        for e in ends(scene, st, crane, load, anim) or ():
            if LD.standing(load) and (e.which == "take" and a is not None and f <= a or
                                      e.which == "put" and b is not None and f >= b):
                end = e
        if end is None:
            low = beneath(scene, st, load)
            if low is None:
                look._grey(("C15",), "What is under the load is not known.")
            elif low[0] <= HANGS:
                end = End("take", low[1], tuple(hook[:2]), float(hook[2]))
            else:
                look._say("C15", "At this pose the load hangs free.")
    lifts = [look.lift(vals, tip, hook, hoist, look.main(), stands=False)]
    under = look.at_end(end)
    if under is not None:
        lifts.append(look.lift(vals, tip, hook, shown.end_speed(f) if shown is not None else 0.0, under))
    if look.mode in (K.ACTIVE, K.TENSION):
        look._say("C13", f"The hoist's own speed at this frame is in it: {ut.speed(hoist, 2)}." if shown is not None else
                  "The hoist's own speed is not in it at the pose shown: Check along the path looks at that.")
    got = [(x, n, K.rows(look.deck, x, n, look.limits)) for x in lifts for n in (K.work_out(look.deck, x),)]
    rows, how = [], {}
    for c, cid in enumerate(IDS):
        x, n, rs = max(got, key=lambda g: SP.key_of(g[2][c]))
        rows.append(look.row(rs[c]))
        how[cid] = look.how(rs[c], n, x)
    return rows, how


def _later() -> None:
    if _LIVE["timer"] or bpy.app.background:
        return
    _LIVE["timer"] = True

    def tick():
        _LIVE["timer"] = False
        from . import lifting_path
        lifting_path.forget_live()
        lifting_path._redraw()
        return None
    bpy.app.timers.register(tick, first_interval=STILL_FOR + 0.05)


def forget() -> None:
    _LIVE.update(key=None, rows=None, row_key=None, how={})
    _DECKS.clear()
    _PIVOT.clear()
    _FILM.update(key=None, film=None)


# =====================================================================================================================
# the worst moment along the built path
# =====================================================================================================================

def along(scene, crane, load, anim, at_vals, f0: float, f1: float):
    """The six rows along the built path: a generator that yields the share done and returns {"rows": [P.Row], "how": {check
    id: words}, "poses": n, "seconds": s} – None when the crane does not move with a ship. Everything is read from the scene
    before the first yield but one: after that only numbers are worked with."""
    st = stand(scene, crane)
    if st is None or shared(scene, load):
        return None
    if st.why:
        yield 0.0
        return {"rows": greys(f"{crane.name} {st.why}: the ship's motion under it is not known"), "how": {}, "poses": 0,
                "seconds": 0.0}
    from . import lifting_landing as LD
    t0 = time.perf_counter()
    look = Look(scene, crane, load, st)
    n = max(int(math.floor(f1)), 1)
    shown = film(scene, st, n)
    tips, hooks, speed = shown.tips, shown.hooks, shown.speed
    a, b = LD.span(scene, crane)
    first = max(int(math.ceil(f0)), 1) if a is None else min(int(math.ceil(a - 1e-6)), n)
    last = n if b is None else max(min(int(math.floor(b + 1e-6)), n), first)
    main = look.main()
    poses, seen, kept = [], set(), {}
    for f in range(first, last + 1):
        tip, hook = tips[f - 1], hooks[f - 1]
        same = (*np.round(tip, 3), *np.round(hook, 3), round(float(speed[f - 1]), 3))
        if same in seen:                                        # the crane holds still here: looked at already
            continue
        seen.add(same)
        vals = at_vals(float(f))
        kept[f] = vals
        poses.append(SP.Pose(float(f), look.lift(vals, tip, hook, speed[f - 1], main, stands=False)))
    found = ends(scene, st, crane, load, anim)
    if found is None:
        look._grey(("C15",), "What the load stands on at the start and the end is not known: propose the steps (Set-down point), "
                             "then lifting off is looked at.")
    for e in found or ():
        under = look.at_end(e)
        if under is not None:
            f = first if e.which == "take" else last
            vals = at_vals(float(f))
            poses.append(SP.Pose(float(f), look.lift(vals, tips[f - 1], hooks[f - 1], shown.end_speed(f), under)))
    fast = float(speed[first - 1:last].max()) if last >= first else 0.0
    if look.mode in (K.ACTIVE, K.TENSION) and fast > 0.005:
        look._say("C13", f"The hoist's own speed in the film counts too: up to {ut.speed(fast, 2)} at the hook.")
    keep = _keep(poses, scene, crane)
    yield 0.02
    got = yield from SP._share(SP.worst(look.deck, poses, look.limits, keep=keep), 0.02, 1.0)
    rows, how = [], {}
    for cid in IDS:
        i, r, nums = got.worst[cid]
        rows.append(look.row(r, poses[i].frame))
        span = SP.ropes_of([p.lift for p in poses])
        how[cid] = look.how(r, nums, replace(poses[i].lift, ropes=span))
    return {"rows": rows, "how": how, "poses": got.looked, "seconds": time.perf_counter() - t0}


def cut_short(row: P.Row) -> P.Row:
    """The path's clearance as long as the waves after the film are not looked at (Cancel): never green."""
    out = replace(row, words=row.words + " The waves after the film are not looked at yet: Check along the path again.")
    if out.status == core.OK:
        out.status = core.NOT_CHECKED
        out.words = out.words.replace(" – green", "")
    return out


def _keep(poses, scene, crane) -> list:
    """The poses at the ends of the steps (a film of more poses than are all looked at)."""
    if len(poses) <= SP.MOST:
        return []
    from . import lifting_path as LP
    keys = LP.reader(scene, crane)[1]
    frames = np.array([p.frame for p in poses])
    return [int(np.abs(frames - k).argmin()) for k in keys]


# =====================================================================================================================
# words for the panel and the sheet
# =====================================================================================================================

AT_SEA = ("At sea: crane use, line pull, slings and gear are for still water. The ship's motion is in the rows Chart at sea to "
          "Load's swing. An offshore lift needs its own calculation by a competent person.")


def said(scene, crane) -> str:
    """The line on what is left out at sea, for the panel and the sheet ('' without vessel motion)."""
    st = stand(scene, crane)
    if st is None or st.why:
        return lifting_sea_said(scene)
    return AT_SEA


def lifting_sea_said(scene) -> str:
    from . import lifting_sea
    return lifting_sea.said(scene)


def line(scene, crane) -> str:
    """One line for the panel and the sheet: which sea the six rows are for, or that nothing of a ship is looked at ('' on
    land)."""
    from . import lifting_deck as LDK
    st = stand(scene, crane)
    if st is not None:
        if st.why:
            return ""
        s = sea(scene, st.ship)
        return f"The ship's rows: the worst of ten minutes in the sea of the scene ({s.words})."
    if crane is None or crane.root is None or LDK.on(scene, crane).key == LDK.GROUND:
        return ""
    from . import vessel_motion as VM
    if VM.effective(scene):
        return ""
    return "The crane stands on a vessel, but Vessel motion is off: nothing of the ship's motion is checked."


def missing_limits(crane) -> list:
    """What of the lift's own limits at sea is not entered."""
    return [w for v, w in ((crane.sea_allowed, "hook motion"), (crane.sea_daf, "dynamic factor"), (crane.sea_stiffness, "stiffness"))
            if v <= 0.0]


def sheet(scene, crane, load, rows, how: dict | None = None) -> dict | None:
    """For the plan sheet, in the units of now: {"lines": [(label, words)], "rows": [(title, how it came about, what it leaves
    out)]}; None on land."""
    st = stand(scene, crane)
    if st is None or shared(scene, load) or not any(r.id in IDS for r in rows):
        return None
    if st.why:
        return {"lines": [("Ship", f"{crane.name} {st.why}")], "rows": []}
    from . import vessel_motion as VM
    look = Look(scene, crane, load, st)
    s, w, u = look.sea, look.winch, look.unit
    num = lambda v, f: "not entered" if v is None else f(v)                                              # noqa: E731
    name = st.ship.name if st.ship is not None else "the scene's vessel"
    peak = lambda k: look.deck.periods.get(k)                                                            # noqa: E731
    up = look.deck.R[look.deck.start:, 2]
    roll, pitch = np.degrees(np.arctan2(up[:, 1], up[:, 2])), np.degrees(np.arcsin(np.clip(-up[:, 0], -1.0, 1.0)))
    heave = look.deck.o[look.deck.start:, 2]
    size = {"roll": ut.deg(K.swing_through(roll), 1), "pitch": ut.deg(K.swing_through(pitch), 1),
            "heave": ut.dist(K.swing_through(heave), 2)}
    moves = ", ".join(f"{k} ±{size[k]} every {peak(k)[0]:.0f} to {peak(k)[1]:.0f} s" for k in ("roll", "pitch", "heave") if peak(k))
    lines = [("Ship", name + (" (the crane stands level)" if st.how else "")),
             ("Sea", f"{s.words} (the sea of the scene)"),
             ("Looked at", f"{K.STRETCH / 60:.0f} minutes of that sea, the ship lying where she was put, Vessel motion on "
                           f"{s.strength * 100:.0f} %"),
             ("She moves", moves or "not at all"),
             ("Winch at sea", K.MODES[WS.core.MODE_KEYS[crane.sea_mode]] + (
                 "" if crane.sea_mode == "OFF" else f", holds still against {look.holds.name if look.holds else WS.SEABED}")),
             ("Winch", f"rope {num(w.speed, lambda v: ut.speed(v, 2))}, {num(w.accel, lambda v: ut.dist(v, 2) + '/s²')}, reacts in "
                       f"{num(w.delay, lambda v: f'{v:.2f} s')}, {w.falls or 1} fall{'s' if (w.falls or 1) != 1 else ''}")]
    if crane.sea_mode == "PASSIVE":
        lines.append(("Passive unit", f"stroke {num(u.stroke, lambda v: ut.dist(v, 2))}, own period {num(u.period, lambda v: f'{v:.1f} s')}, "
                                      f"loads {num(u.load_min, P._t)} to {num(u.load_max, P._t)}"))
    off, side = look.lead
    lines += [("Lean allowed", f"off-lead {num(off, lambda v: ut.deg(v, 1))}, side-lead {num(side, lambda v: ut.deg(v, 1))}"),
              ("Entered for this lift", f"hook may move {num(look.base['allowed'], lambda v: '±' + ut.dist(v, 2))}, dynamic factor "
                                        f"{num(look.base['daf'], lambda v: f'{v:.2f}')}, crane and rope "
                                        f"{num(look.base['stiffness'], lambda v: f'{v / 1000.0 / K.G:.0f} t/m')}")]
    by = {r.id: r for r in rows}
    table = [(by[c].title, (how or {}).get(c, ""), core.LEAVES_OUT[c]) for c in IDS if c in by]
    return {"lines": lines, "rows": table}
