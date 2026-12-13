"""Manual chain hoists, lever hoists and beam clamps (task 0479, Lifting G1; study 0458 section D) – plain Python + NumPy,
no Blender.

A hoist hangs from a **support** on assembly A (a lift point with a shackle, an eye bolt, or a beam clamp on a beam's
flange) and swings free about it, so its load chain hangs plumb under it while it hangs alone. Its hook is
``support − (headroom + chain out)`` straight down; **chain out** (m, + = the hook down, 0 = closed up to the headroom,
at most the hoist's lift) is the joint G3 makes, so Move joint steps, lead motions, animations and the 3D page move it
as any joint. The load chain's slack end hangs out of the body by ``falls × (lift − chain out)``; the hand chain runs
``ratio × the hook's travel`` (its phase within one link is what G3's drivers draw).

Checks (``lifting.Result``, like C1–C10):

* **H1 Hoist WLL** – what hangs on the hook (the load + the set below it) on the hoist's WLL (the equipment's own
  rating: amber from ``Limits.crane``).
* **H2 Support** – the hook's load + the hoist + its load chain on the support's WLL (rigging: amber from
  ``Limits.rigging``). A beam clamp is rated straight down only: a pull out of plumb adds a note (amber from 3°, red
  above 6°, the same as H3).
* **H3 Side pull** – the load chain out of plumb: amber from 3°, red above 6° (owner's pick 10, the app's own numbers:
  makers say "no side pull" – a hoist is made to pull straight).
* **H4 Lift range** – chain out within 0 … the hoist's lift.

The size classes are invented, in public catalogue ranges (EN 13157 hand-powered hoists): no make's catalogue copied.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import lifting, units_text as ut

G = lifting.G
SIDE_AMBER = 3.0          # degrees out of plumb: amber (owner's pick 10)
SIDE_RED = 6.0            # degrees: red above
EFFICIENCY = 0.75         # a hand chain hoist's efficiency (gears + sheaves): sets the hand chain's ratio (invented)
HAND_PITCH = 0.025        # m, a hand chain link (5 mm chain: pitch 5 x 5 mm)

# class: (kind, WLL t, falls, headroom m (top hook to bottom hook, closed), standard lift m, body mass kg (its load
#         chain comes on top: ``chain_mass``), load chain d mm, hand pull at the WLL daN)
HOISTS = {
    "CH-0.5": ("chain_hoist", 0.5, 1, 0.27, 3.0, 9.0, 5, 23),
    "CH-1": ("chain_hoist", 1.0, 1, 0.32, 3.0, 12.0, 6, 31),
    "CH-2": ("chain_hoist", 2.0, 1, 0.38, 3.0, 17.0, 8, 33),
    "CH-3": ("chain_hoist", 3.0, 1, 0.47, 3.0, 24.0, 10, 36),
    "CH-5": ("chain_hoist", 5.0, 2, 0.60, 3.0, 38.0, 10, 39),
    "CH-10": ("chain_hoist", 10.0, 4, 0.70, 3.0, 70.0, 10, 40),
    "CH-20": ("chain_hoist", 20.0, 8, 0.90, 3.0, 165.0, 10, 42),
    "LH-0.75": ("lever_hoist", 0.75, 1, 0.26, 1.5, 6.5, 5, 20),
    "LH-1.5": ("lever_hoist", 1.5, 1, 0.30, 1.5, 9.5, 7, 25),
    "LH-3": ("lever_hoist", 3.0, 1, 0.38, 1.5, 15.0, 9, 32),
    "LH-6": ("lever_hoist", 6.0, 2, 0.48, 1.5, 26.0, 9, 34),
}
# load chain kg/m by size (5–10 mm hoist chain, invented in the usual range)
CHAIN_KG_M = {5: 0.55, 6: 0.8, 7: 1.1, 8: 1.4, 9: 1.8, 10: 2.2}
SUPPORTS = ("beam_clamp", "padeye", "eye_bolt", "fixed")


def spec_of(cls: str) -> tuple:
    if cls not in HOISTS:
        raise ValueError(f"Unknown hoist '{cls}': " + ", ".join(HOISTS) + ".")
    return HOISTS[cls]


def from_item(data: dict) -> tuple:
    """A hoist's spec tuple from a library file's data (kind chain_hoist / lever_hoist, ``rigging`` falls, headroom,
    lift, chain, pull; WLL and mass in the file's units)."""
    from . import lifting_library as LL
    fm = lifting.MASS_UNITS[LL.units_of(data)[0]]
    r = data.get("rigging") or {}
    w = data.get("wll")
    if isinstance(w, dict):
        w = w.get("straight", next(iter(w.values())))
    m = data.get("mass", 0.0)
    m = sum(m.values()) if isinstance(m, dict) else m
    return (data.get("kind", "chain_hoist"), float(w) * fm / 1000.0, int(r.get("falls", 1)),
            float(r.get("headroom", 0.4)), float(r.get("lift", 3.0)), float(m) * fm, int(r.get("chain", 8)),
            float(r.get("pull", 35.0)))


@dataclass
class Hoist:
    """One hoist on its support. ``support``: world point its top hook hangs from (m); ``support_wll`` kg;
    ``clamp``: the beam clamp's class (its WLL counts when ``support_wll`` is not given), ``flange``: the beam's flange
    width (mm) – a clamp that does not fit it turns H2 red; ``spec``: from the class or a file."""
    cls: str
    support: np.ndarray
    chain_out: float = 0.0
    support_wll: float | None = None
    support_kind: str = "beam_clamp"
    name: str = "Hoist 1"
    spec: tuple | None = None
    clamp: str = ""
    flange: float | None = None

    def __post_init__(self):
        self.support = np.asarray(self.support, float)
        if self.spec is None:
            self.spec = spec_of(self.cls)
        if self.support_kind not in SUPPORTS:
            raise ValueError(f"Unknown support '{self.support_kind}': " + ", ".join(SUPPORTS) + ".")

    kind = property(lambda self: self.spec[0])
    wll = property(lambda self: self.spec[1] * 1000.0)          # kg
    falls = property(lambda self: int(self.spec[2]))
    headroom = property(lambda self: float(self.spec[3]))       # m
    lift = property(lambda self: float(self.spec[4]))           # m
    chain_d = property(lambda self: int(self.spec[6]))          # mm

    def hook(self, chain_out: float | None = None) -> np.ndarray:
        """The bottom hook's seat (world, m): plumb under the support."""
        co = self.chain_out if chain_out is None else chain_out
        return self.support - np.array([0.0, 0.0, self.headroom + co])

    def chain_out_for(self, hook_z: float) -> float:
        """The chain out that puts the hook at height ``hook_z`` (not limited to the lift: H4 says so)."""
        return float(self.support[2] - self.headroom - hook_z)

    def own_mass(self) -> float:
        """kg: the body and its load chain."""
        return float(self.spec[5]) + self.chain_mass()

    def chain_mass(self) -> float:
        """kg of load chain (falls × lift)."""
        return CHAIN_KG_M.get(self.chain_d, 2.2) * self.falls * self.lift

    def pitch(self) -> float:
        """m, the load chain's link pitch (3 d)."""
        return 3.0 * self.chain_d / 1000.0

    def hand_ratio(self) -> float:
        """Metres of hand chain pulled per metre the hook rises: work in = work out / efficiency."""
        pull = float(self.spec[7]) * 10.0         # daN -> N
        return self.wll * G / (pull * EFFICIENCY) if pull > 0 else 0.0

    def chains(self, chain_out: float | None = None) -> dict:
        """The chain lengths for drawing (m): ``load`` = each fall between body and block (``falls`` of them),
        ``slack`` = the free end hanging out of the body, ``load_phase`` / ``hand_phase`` = how far the load chain's /
        hand chain's links have run past their place at chain out 0, within one link (m, 0 … pitch)."""
        co = self.chain_out if chain_out is None else chain_out
        co = min(max(co, 0.0), self.lift)
        travel = self.lift - co                   # how far the hook stands above its lowest place
        run = self.falls * co                     # load chain paid out of the body since chain out 0
        hand = self.hand_ratio() * co if self.kind == "chain_hoist" else 0.0
        return {"load": co, "falls": self.falls, "slack": self.falls * travel,
                "load_phase": run % self.pitch(), "hand_phase": hand % HAND_PITCH, "hand_run": hand}

    def checks(self, hook_load: float, chain_dir=None, limits: lifting.Limits = lifting.DEFAULT_LIMITS) -> list:
        """H1–H4. ``hook_load``: kg on the bottom hook (the load and the set under it); ``chain_dir``: the load chain's
        direction (any vector; None = plumb)."""
        out = []
        t = float(hook_load)
        inputs = dict(hoist=self.cls, hook_load=t, wll=self.wll)
        use = t / self.wll
        out.append(lifting._result("H1", f"Hoist {self.cls} WLL", "hook load / hoist WLL", inputs, value=t,
                                   limit=self.wll, use=use, amber_at=limits.crane,
                                   what=f"Hoist {self.cls}: {lifting._t(t)} on its WLL of {lifting._t(self.wll)}"))
        ang = 0.0
        if chain_dir is not None:
            d = np.asarray(chain_dir, float)
            n = float(np.linalg.norm(d))
            ang = math.degrees(math.acos(min(1.0, abs(float(d[2])) / n))) if n > 0 else 0.0
        sup = t + self.own_mass()
        notes, floor = [], lifting.OK
        support_wll = self.support_wll
        if self.support_kind == "beam_clamp" and self.clamp:
            cl = clamp(self.clamp)
            if not support_wll:
                support_wll = cl[1] * 1000.0          # the clamp's own WLL when none was entered
            if self.flange is not None:
                why = clamp_fits(self.clamp, self.flange)
                if why:
                    floor = lifting.RED
                    notes += why
        if self.support_kind == "beam_clamp" and ang > SIDE_AMBER + 1e-9:
            floor = lifting.RED if ang > SIDE_RED + 1e-9 else lifting.AMBER
            notes.append(f"A beam clamp is rated straight down only: the pull is {ut.deg(ang, 1)} out of plumb.")
        what = (f"Support ({self.support_kind.replace('_', ' ')}): {lifting._t(sup)} (hook load + hoist "
                f"{ut.kg(self.own_mass(), 0)})")
        inp2 = dict(support=self.support_kind, load=sup, wll=support_wll, angle=ang)
        if support_wll:
            out.append(lifting._result("H2", "Hoist support", "(hook load + hoist) / support WLL", inp2, value=sup,
                                       limit=support_wll, use=sup / support_wll, amber_at=limits.rigging,
                                       floor=floor, notes=notes, what=what + f" on {lifting._t(support_wll)}"))
        else:
            out.append(lifting._result("H2", "Hoist support", "(hook load + hoist) / support WLL", inp2, value=sup,
                                       floor=floor, notes=notes, what=what + ", no WLL entered"))
        out.append(lifting._result(
            "H3", "Side pull", "angle of the load chain from plumb", dict(angle=ang), value=ang, limit=SIDE_RED,
            use=ang / SIDE_RED, amber_at=SIDE_AMBER / SIDE_RED,
            notes=["The app's own limits (amber from 3°, red above 6°): makers say a hoist must not pull sideways."],
            what=f"Load chain {ut.deg(ang, 1)} out of plumb"))
        co = self.chain_out
        if co < -1e-9 or co > self.lift + 1e-9:
            what = (f"The hook is asked {ut.dist(co - self.lift, 2)} below its lowest place (lift {ut.dist(self.lift)})"
                    if co > self.lift else f"The hook is asked {ut.dist(-co, 2)} above its highest place")
            out.append(lifting._result("H4", "Lift range", "0 ≤ chain out ≤ lift", dict(chain_out=co, lift=self.lift),
                                       value=co, limit=self.lift, floor=lifting.RED, what=what))
        else:
            out.append(lifting._result("H4", "Lift range", "0 ≤ chain out ≤ lift", dict(chain_out=co, lift=self.lift),
                                       value=co, limit=self.lift, use=co / self.lift if self.lift else None,
                                       amber_at=1.01, what=f"Chain out {ut.dist(co, 2)} of {ut.dist(self.lift)}"))
        return out


# ---------------------------------------------------------------------------------------------------------------------
# beam clamps

def clamp(cls: str) -> tuple:
    """(class, WLL t, flange from mm, flange to mm, mass kg) of a built-in beam clamp."""
    from . import lifting_gear as LG
    for row in LG.BEAM_CLAMPS:
        if row[0] == cls:
            return row
    raise ValueError(f"Unknown beam clamp '{cls}': " + ", ".join(r[0] for r in LG.BEAM_CLAMPS) + ".")


def _flange(mm: float) -> str:
    return ut.size(mm / 1000.0, "g")


def _flanges(f0: float, f1: float) -> str:
    """A clamp's flange range "75–230 mm" in the Sizes unit."""
    return f"{ut.number(f0 / 1000.0, 'size')}–{_flange(f1)}"


def clamp_fits(cls: str, flange_mm: float) -> list[str]:
    """Why a beam clamp does not fit a flange (empty: it fits)."""
    _, _, f0, f1, _ = clamp(cls)
    if flange_mm < f0 - 1e-9:
        return [f"The flange ({_flange(flange_mm)}) is narrower than the {cls} takes ({_flanges(f0, f1)}): a smaller clamp."]
    if flange_mm > f1 + 1e-9:
        return [f"The flange ({_flange(flange_mm)}) is wider than the {cls} takes ({_flanges(f0, f1)}): a bigger clamp."]
    return []


def clamp_for(load_kg: float, flange_mm: float) -> tuple[str | None, list]:
    """The smallest built-in beam clamp that carries ``load_kg`` and fits the flange, else (None, the reasons)."""
    from . import lifting_gear as LG
    why = []
    for cls, wll, f0, f1, _ in LG.BEAM_CLAMPS:
        if wll * 1000.0 < load_kg:
            continue
        w = clamp_fits(cls, flange_mm)
        if not w:
            return cls, []
        why += w
    return None, why or [f"No built-in beam clamp carries {ut.t(load_kg / 1000, 2)}."]


def hoist_for(load_kg: float, kind: str = "chain_hoist") -> str | None:
    """The smallest hoist class of a kind whose WLL covers a load (kg)."""
    best = None
    for cls, s in HOISTS.items():
        if s[0] == kind and s[1] * 1000.0 >= load_kg and (best is None or s[1] < HOISTS[best][1]):
            best = cls
    return best
