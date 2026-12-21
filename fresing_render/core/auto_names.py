"""Find joints, part 2 (task 0753, study 0590 pick 2): what the parts' NAMES say – no Blender, NumPy only.

Where the shapes alone cannot tell (``core/auto_joints.find``, task 0751), a part's name can:

- **pairs by name** – a carriage / slide block / trolley lying on a rail with no play (shapes: a box resting on a box,
  fixed) slides along the rail; a rod / piston in a barrel slides; a shaft in a bearing turns; a tool in its holder
  is clamped (one body: the shapes' "a shaft filling its bore exactly may turn" is dropped, with a note);
- **bought parts drawn as one solid** – a hinge, a slewing bearing / slew ring, a rotary actuator, a swivel or a
  cylinder: a turn (a slide for a cylinder) on the axis of its own largest round faces, between the parts on its two
  sides. A hinge's sides lie round its axis (the frame's leaf and the door's leaf), the others' along it (below and
  above a slewing ring, the two ends of a cylinder). The side with the bigger body stays; the bought part, which
  cannot be split, moves as one with that side – ``why`` says so.

Names never overrule a sure shape result: where the shapes already see a slide or a turn between the same two
bodies, a name that agrees adds nothing and one that disagrees is given beside it (``Proposal.alternatives``).
A name the word lists do not know ("Part12", "Teil3", a drawing number) adds nothing.

The words are English, Dutch and German, the way ``core/part_types`` reads them (whole words, umlauts spelled out,
camelCase split, ``*END`` = a German compound ending), plus the supplier codes of guide rails and blocks and of
rotary actuators. ``core/part_types`` and ``core/fasteners`` are read, never changed.

How ``auto_joints.find`` uses this module (one step between its "pins and rollers" and "bodies that rest on each
other"): ``plan`` (the names' links, the parts that must not be joined across them, the tools to clamp) → the finder
joins bodies as before, never across a link → ``settle`` (each bought part joins its fixed side) → ``Link`` edges.
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass, field

import numpy as np

from . import auto_contacts as AC
from . import fasteners, part_types
from .words import plural

SLIDE, TURN = "slide", "turn"

# ------------------------------------------------------------------------------------------------ the words

# a role = what a name says the part is, for joints. Order matters: the first role whose words match wins (a "HINGE
# PIN" is a pin, a "SLEWING BEARING" no plain bearing, a "ROTARY ACTUATOR" no linear cylinder).
WORDS = {
    # pins and shafts named after what they sit in come first
    "shaft": "HINGE PIN|HINGEPIN|SCHARNIERPEN|SCHARNIERSTIFT|SCHARNIERBOLZEN|PIVOT PIN|KING PIN|KINGPIN|SHAFT|SHAFTS|"
             "AXLE|AXLES|WELLE|*WELLE|ACHSE|*ACHSE|AXE|ASSE|PIVOT|TRUNNION|DRAAIPEN|DRAAIAS|*DRAAIAS|DREHACHSE|"
             "DREHZAPFEN|ZAPFEN|*ZAPFEN|TAP AS",
    "slew": "SLEWING RING|SLEWING BEARING|SLEW RING|SLEW BEARING|SLEWRING|SLEWING RINGS|SLEWING DRIVE|SLEW DRIVE|"
            "SWING BEARING|SWING RING|TURNTABLE BEARING|SLEWING UNIT BEARING|DRAAIKRANS|*DRAAIKRANS|DRAAIKRANSLAGER|"
            "ZWENKKRANS|ZWENKLAGER|DREHKRANZ|*DREHKRANZ|DREHVERBINDUNG|*DREHVERBINDUNG|KUGELDREHVERBINDUNG|"
            "ROLLENDREHVERBINDUNG|GROSSWAELZLAGER|GROSSWALZLAGER|SCHWENKLAGER|CROSSED ROLLER BEARING|"
            "KREUZROLLENLAGER|KRUISROLLENLAGER",
    "rotary": "ROTARY ACTUATOR|ROTARY CYLINDER|ROTARY DRIVE|ROTARY UNIT|ROTARY MODULE|ROTARY TABLE|ROTARY INDEXER|"
              "INDEXING TABLE|SWIVEL MODULE|SWIVEL UNIT|SWIVEL DRIVE|SWIVEL ACTUATOR|ROTATION UNIT|DRAAICILINDER|"
              "ZWENKCILINDER|DRAAIMODULE|DRAAITAFEL|DRAAIAANDRIJVING|DRAAI EENHEID|DRAAIEENHEID|SCHWENKANTRIEB|"
              "SCHWENKMODUL|SCHWENKEINHEIT|SCHWENKZYLINDER|DREHANTRIEB|DREHMODUL|DREHZYLINDER|DREHTISCH|RUNDTISCH|"
              "RUNDSCHALTTISCH|DREHEINHEIT|ROTARY",
    "swivel": "SWIVEL|SWIVELS|SWIVEL JOINT|ROTARY JOINT|ROTARY UNION|DRAAIKOPPELING|DRAAIDOORVOER|DREHDURCHFUEHRUNG|"
              "DREHDURCHFUHRUNG|DREHGELENK|*DREHGELENK|WIRBEL|*WIRBEL|ZWENKGEWRICHT|DRAAIGEWRICHT",
    "hinge": "HINGE|HINGES|SCHARNIER|SCHARNIEREN|*SCHARNIER|DOOR HINGE|DEURSCHARNIER|TUERSCHARNIER|TURSCHARNIER|"
             "PIANO HINGE|PIANOSCHARNIER|STANGENSCHARNIER|TUERBAND|TURBAND|*TUERBAND|FITSCHENBAND|KLAVIERBAND|"
             "PAUMELLE|KADERSCHARNIER|LIFT OFF HINGE|BUTT HINGE|STRAP HINGE|GATE HINGE",
    # linear: the cylinder as one bought solid (a barrel of a cylinder drawn in parts is "barrel")
    "barrel": "BARREL|CYLINDER BARREL|CYLINDER TUBE|CYLINDER HOUSING|CYLINDER BODY|ZYLINDERROHR|*ZYLINDERROHR|"
              "CILINDERBUIS|CILINDERHUIS|CILINDERLICHAAM|ZYLINDERGEHAEUSE|ZYLINDERKOERPER|LINEAR BUSHING|"
              "LINEAR BEARING|LINEAR BALL BEARING|KOGELBUS|KOGELBUSSEN|KUGELBUECHSE|KUGELBUCHSE|LINEARKUGELLAGER|"
              "LINEAIRE KOGELBUS|LINEAIR LAGER|LINEAIRE LAGER|GUIDE BUSH|GELEIDEBUS|FUEHRUNGSBUCHSE|FUHRUNGSBUCHSE",
    "rod": "PISTON ROD|PISTONROD|PISTON|PISTONS|ZUIGERSTANG|ZUIGER|*ZUIGER|KOLBENSTANGE|KOLBEN|*KOLBEN|CYLINDER ROD|"
           "PLUNGER|PLUNJER|GUIDE ROD|GUIDE SHAFT|LINEAR SHAFT|LINEAR ROD|GELEIDEAS|FUEHRUNGSWELLE|FUHRUNGSWELLE|"
           "LINEARWELLE|*LINEARWELLE|LINEAIRE AS|CHROME ROD|CHROMED ROD",
    "cylinder": "HYDRAULIC CYLINDER|PNEUMATIC CYLINDER|AIR CYLINDER|COMPACT CYLINDER|GUIDED CYLINDER|"
                "HYDRAULIEKCILINDER|PNEUMATIEKCILINDER|LUCHTCILINDER|COMPACTCILINDER|HYDRAULIKZYLINDER|"
                "PNEUMATIKZYLINDER|KOMPAKTZYLINDER|LINEAR ACTUATOR|ELECTRIC CYLINDER|ELEKTRISCHE CILINDER|"
                "ELEKTROZYLINDER|GAS SPRING|GASVEER|GASDRUKVEER|GASFEDER|GASDRUCKFEDER|GAS STRUT|CYLINDER|CILINDER|"
                "*CILINDER|ZYLINDER|*ZYLINDER|ACTUATOR|AKTUATOR|ACTUATOR LINEAR",
    # what slides on what
    "carriage": "CARRIAGE|CARRIAGES|GUIDE BLOCK|LINEAR BLOCK|RUNNER BLOCK|RUNNERBLOCK|BALL RUNNER BLOCK|SLIDE BLOCK|"
                "SLIDING BLOCK|SLIDER BLOCK|BALL CARRIAGE|KUGELWAGEN|FUEHRUNGSWAGEN|FUHRUNGSWAGEN|LAUFWAGEN|"
                "GELEIDEWAGEN|GELEIDEBLOK|SLEDE BLOK|GLIJBLOK|GLEITWAGEN|WAGEN|*WAGEN|TROLLEY|TROLLEYS|CRAB|"
                "LAUFKATZE|*KATZE|LOOPKAT|SLED|SLEDGE|SLEDE|SCHLITTEN|*SCHLITTEN",
    "rail": "RAIL|RAILS|GUIDE RAIL|LINEAR RAIL|PROFILE RAIL|GUIDEWAY|GELEIDERAIL|GELEIDERAILS|*RAIL|FUEHRUNGSSCHIENE|"
            "FUHRUNGSSCHIENE|PROFILSCHIENE|LAUFSCHIENE|SCHIENE|*SCHIENE|RUNWAY|RUNWAY BEAM|KRAANBAAN|KRANBAHN|"
            "RAIL BLOCK|GUIDE BAR|GELEIDING|*GELEIDING|FUEHRUNG|FUHRUNG|*FUEHRUNG",
    # turning pairs
    "bearing": "BEARING|BEARINGS|BALL BEARING|ROLLER BEARING|NEEDLE BEARING|PLAIN BEARING|SLEEVE BEARING|BUSHING|"
               "BUSHINGS|BUSH|BUSHES|KOGELLAGER|ROLLAGER|NAALDLAGER|GLIJLAGER|LAGER|LAGERS|*LAGER|KUGELLAGER|"
               "ROLLENLAGER|NADELLAGER|WAELZLAGER|WALZLAGER|GLEITLAGER|BUCHSE|BUECHSE|*BUCHSE|*BUECHSE|LAGERBUS|"
               "LAGERBUCHSE|GLIJBUS|PILLOW BLOCK|PLUMMER BLOCK|BEARING HOUSING|BEARING UNIT|FLANGE BEARING|"
               "FLANGED BEARING|STEHLAGER|FLANSCHLAGER|LAGERHUIS|LAGERBLOK|LAGERBLOCK|LAGERBOCK|FLENSLAGER",
    # a tool and what holds it
    "tool": "END MILL|ENDMILL|BALL MILL|BALL NOSE|BALLNOSE|MILLING CUTTER|CUTTER|FREES|FREZEN|*FREES|FRAESER|FRASER|"
            "*FRAESER|*FRASER|DRILL|DRILLS|DRILL BIT|BOOR|*BOOR|SPIRAALBOOR|BOHRER|*BOHRER|SPIRALBOHRER|REAMER|"
            "RUIMER|REIBAHLE|THREAD TAP|DRAADTAP|GEWINDEBOHRER|ROUTER BIT|ENGRAVER|GRAVEERSTIFT|SAW BLADE|ZAAGBLAD|"
            "SAEGEBLATT|SAGEBLATT|GRINDING WHEEL|SLIJPSCHIJF|SCHLEIFSCHEIBE|CUTTING INSERT|WISSELPLAAT",
}
# the supplier codes the app knows (part_types' code list holds them as "linear guide": a rail or a block?)
CODES = {
    "rail": r"\b(?:HGR|MGNR|MGWR|EGR|QHR|RGR|CGR|SRS\d+W?R|LWLF|LWHT\d+R|SHS\d+R|SSR\d+R|HSR\d+R)\d*",
    "carriage": r"\b(?:HG[HW]\d+[A-Z]{1,2}|EG[HW]\d+[A-Z]{1,2}|QH[HW]\d+[A-Z]{1,2}|RG[HW]\d+[A-Z]{1,2}|MG[NW]\d+[HC]|"
                r"SHS\d+[A-Z]+|SSR\d+[A-Z]+|HSR\d+[A-Z]+|SR\d+[A-Z]+W|R16\d{2}\d{3}\d{2})\b",
    "rotary": r"\b(?:DSM|DSR|DRVS|DRRD|ERMO|CRB[12]|CRQ2|MSQ[AB]|CRA1)[-_ ]?\d",
}
# the order roles are tried in
ORDER = ("shaft", "slew", "rotary", "swivel", "hinge", "barrel", "rod", "cylinder", "carriage", "rail", "bearing",
         "tool")
BOUGHT = ("slew", "rotary", "swivel", "hinge", "cylinder")      # one solid that is a joint by itself
LABEL = {"slew": "slewing bearing", "rotary": "rotary actuator", "swivel": "swivel", "hinge": "hinge",
         "cylinder": "cylinder", "carriage": "carriage", "rail": "rail", "rod": "rod", "barrel": "barrel",
         "bearing": "bearing", "shaft": "shaft", "tool": "tool"}
# part_types ids that name a role when no word above did (the app's own lists, EN / NL / DE)
TYPE_ROLE = {"hinge": "hinge", "cylinder_rod": "rod", "linear_shaft": "rod",
             "hydraulic_cylinder": "cylinder", "pneumatic_cylinder": "cylinder", "gas_spring": "cylinder",
             "linear_actuator": "cylinder", "bearing": "bearing", "bushing": "bearing", "bearing_housing": "bearing"}
# words that keep a part out of a role a type gave it ("SWIVEL CASTER" is a wheel, a "GRIPPER" no cylinder)
NOT_ROLE = {"cylinder": "GRIPPER|GRIJPER|GREIFER|*GREIFER|TOOL CHANGER|VALVE|VENTIEL|VENTIL|HEAD|CAP|COVER|DEKSEL|"
                        "DECKEL|FLANGE|FLENS|CLEVIS|VORK|GABEL|EYE|OOG|AUGE|MOUNT|BRACKET|STEUN|SENSOR|SWITCH",
            "rotary": "UNION|JOINT|DOORVOER|DURCHFUEHRUNG|DURCHFUHRUNG|KOPPELING|ENCODER|SENSOR|SWITCH|KNOB|KNOP",
            "swivel": "CASTER|CASTOR|WHEEL|WIEL|ROLLE|ZWENKWIEL|LENKROLLE|CHAIR|STOEL|STUHL",
            "tool": "HOLDER|HOUDER|HALTER|*HALTER|CHUCK|COLLET|SPANTANG|SPANNZANGE|FUTTER|*FUTTER|MAGAZINE|"
                    "MAGAZIJN|CAROUSEL|CHANGER|WISSELAAR|WECHSLER|POT|POCKET|SLEEVE|ADAPTER|BOX|DOOS|KASTEN|RACK",
            "hinge": "PIN|PEN|STIFT|BOLZEN|COVER|KAP|PLATE ONLY",
            "bearing": "BRACKET|SUPPORT|STEUN|CAP|COVER|DEKSEL|DECKEL|SEAL|DICHTUNG|AFDICHTING",
            "rod": "PIN|PINS|PEN|STIFT|BOLZEN|CONNECTING|CONROD|DRIJFSTANG|PLEUEL|*PLEUEL|TIE|TREKSTANG|ZUGSTANGE|"
                   "THREADED|GEWINDESTANGE|DRAADSTANG|DRAADEIND|END|EYE|CLEVIS|OOG|AUGE|VORK|GABEL|SEAL|DICHTUNG|"
                   "AFDICHTING|NUT|MOER|MUTTER|WIPER|GUIDE RING"}


PAIRS = {frozenset(("carriage", "rail")): "slide", frozenset(("rod", "barrel")): "slide",
         frozenset(("rod", "cylinder")): "slide", frozenset(("shaft", "bearing")): "turn"}


def pair_rule(ra, rb) -> str | None:
    """"slide" / "turn" when two touching parts' names make a pair that moves (a carriage on its rail, a rod in its
    barrel, a shaft in its bearing): the finder does not glue such a pair for fitting with no play."""
    if not ra or not rb:
        return None
    return PAIRS.get(frozenset((ra, rb)))


def _norm(text: str) -> str:
    return part_types._norm(text or "")


def _compile(spec: str):
    phrases, ends = [], []
    for w in spec.split("|"):
        w = _norm(w).strip()
        if not w:
            continue
        if w.startswith("*"):
            ends.append(w[1:].replace(" ", ""))
        else:
            phrases.append(tuple(re.findall(r"[A-Z]+|[0-9]+", w)))
    return phrases, ends


_WORDS = {k: _compile(v) for k, v in WORDS.items()}
_NOT = {k: _compile(v) for k, v in NOT_ROLE.items()}
_CODES = {k: re.compile(v) for k, v in CODES.items()}


def _hit(words: list, spec) -> bool:
    phrases, ends = spec
    have = set(words)
    for ph in phrases:
        n = len(ph)
        if not ph or ph[0] not in have:
            continue
        if any(tuple(words[i:i + n]) == ph for i in range(len(words) - n + 1)):
            return True
    return any(len(w) > len(e) + 2 and w.endswith(e) for w in words for e in ends)


@functools.lru_cache(maxsize=None)
def role(name: str) -> str | None:
    """What the name says the part is, for joints: one of ``ORDER``, or None (it says nothing: "Part12", a drawing
    number, a fastener – fasteners are ``core/fasteners``' and glue what they touch)."""
    if not name or fasteners.parse(name) is not None:
        return None
    norm = _norm(name)
    words = re.findall(r"[A-Z]+|[0-9]+", norm)
    if not words:
        return None
    code = re.sub(r"[^A-Z0-9 ]+", " ", norm)
    for r in ORDER:
        if r in _CODES and _CODES[r].search(code):
            return r
        if _hit(words, _WORDS[r]):
            if r in _NOT and _hit(words, _NOT[r]):
                continue
            return r
    t = part_types.own_type(name)
    r = TYPE_ROLE.get(t or "")
    if r and not (r in _NOT and _hit(words, _NOT[r])):
        return r
    return None


# ------------------------------------------------------------------------------------------------ geometry (mm)

TOL = AC.NEAR            # mm: a part this close to a bought part is on one of its sides (overlaps count too)
STEP = 6.0               # mm between the sample points of a bought part
MAX_SAMPLES = 6000
LONG = 1.5               # a rail is at least this much longer along the slide than its carriage


def _world(part) -> tuple[np.ndarray, np.ndarray]:
    """(points mm, triangles) of a part in the world."""
    F = AC.faces_of(part.shape)
    M = np.asarray(part.matrix, np.float64)
    return F.pos @ M[:3, :3].T + M[:3, 3] * 1000.0, F.tri


def _samples(P: np.ndarray, T: np.ndarray, step: float = STEP, cap: int = MAX_SAMPLES) -> np.ndarray:
    """Points spread over the triangles, about ``step`` mm apart (fewer when there would be more than ``cap``)."""
    if not len(T):
        return np.zeros((0, 3))
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    tot = float(area.sum())
    if tot > cap * step * step:
        step = float(np.sqrt(tot / cap))
    k = np.clip(np.ceil(np.sqrt(2.0 * area) / step), 1, 12).astype(np.int64)
    out = [a, b, c]
    for kk in np.unique(k):
        sel = k == kk
        if kk < 2:
            out.append((a[sel] + b[sel] + c[sel]) / 3.0)
            continue
        uv = [(i / kk, j / kk) for i in range(kk + 1) for j in range(kk + 1 - i)]
        U = np.array(uv)
        A, B_, C = a[sel], b[sel], c[sel]
        pts = A[:, None, :] + U[None, :, 0:1] * (B_ - A)[:, None, :] + U[None, :, 1:2] * (C - A)[:, None, :]
        out.append(pts.reshape(-1, 3))
    S = np.concatenate(out)
    return np.unique(np.round(S, 3), axis=0)


def _pt_tri(p, a, b, c) -> np.ndarray:
    """Squared distance of point p[k] to triangle (a[k], b[k], c[k]), row by row (Ericson's regions)."""
    ab, ac = b - a, c - a
    ap, bp, cp = p - a, p - b, p - c
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v, w = vb / den, vc / den
    q = a + ab * v[:, None] + ac * w[:, None]
    best = np.where((va >= 0) & (vb >= 0) & (vc >= 0), ((p - q) ** 2).sum(1), np.inf)
    for x, e in ((a, ab), (b, c - b), (c, a - c)):
        t = (((p - x) * e).sum(1) / np.maximum((e * e).sum(1), 1e-30)).clip(0.0, 1.0)
        best = np.minimum(best, ((p - x - e * t[:, None]) ** 2).sum(1))
    return best


def _dist2(P: np.ndarray, A: np.ndarray, B: np.ndarray, C: np.ndarray, within: float = TOL) -> np.ndarray:
    """Squared distance from each point to the nearest triangle that comes ``within`` mm of it (inf when none does):
    only the point–triangle pairs whose box comes that close are measured (points sorted along x, each triangle's
    run of points found by bisection, then y and z)."""
    out = np.full(len(P), np.inf)
    if not len(P) or not len(A):
        return out
    tlo = np.minimum(np.minimum(A, B), C) - within
    thi = np.maximum(np.maximum(A, B), C) + within
    order = np.argsort(P[:, 0], kind="stable")
    xs = P[order, 0]
    st = np.searchsorted(xs, tlo[:, 0], side="left")
    en = np.searchsorted(xs, thi[:, 0], side="right")
    cnt = en - st
    t0 = 0
    nt = len(A)
    while t0 < nt:
        cum = np.cumsum(cnt[t0:])
        t1 = t0 + max(1, int(np.searchsorted(cum, 2_000_000, side="right")))
        c_ = cnt[t0:t1]
        tot = int(c_.sum())
        if tot:
            ti = np.repeat(np.arange(t0, t1), c_)
            off = np.repeat(np.cumsum(c_) - c_, c_)
            pi = order[np.repeat(st[t0:t1], c_) + (np.arange(tot) - off)]
            pp = P[pi]
            ok = np.all((pp[:, 1:] >= tlo[ti, 1:]) & (pp[:, 1:] <= thi[ti, 1:]), axis=1)
            if ok.any():
                pi, ti = pi[ok], ti[ok]
                np.minimum.at(out, pi, _pt_tri(P[pi], A[ti], B[ti], C[ti]))
        t0 = t1
    return out


def _axis(W: dict) -> tuple | None:
    """The line of a part's own largest round faces: (point mm, unit direction, radius mm of its largest face, the
    faces' summed area) – or None when it has none."""
    rd, ro, rr, ra = W["rd"], W["ro"], W["rr"], W["rarea"]
    if not len(rd):
        return None
    lines: list = []
    for k in np.argsort(-ra, kind="stable"):
        d, o = rd[k], ro[k]
        for ln in lines:
            if abs(float(ln[1] @ d)) > AC.PAR:
                w = o - ln[0]
                if float(np.linalg.norm(w - (w @ ln[1]) * ln[1])) <= 2 * AC.AXIS_OFF:
                    ln[2] = max(ln[2], float(rr[k]))
                    ln[3] += float(ra[k])
                    break
        else:
            lines.append([o.copy(), d / np.linalg.norm(d), float(rr[k]), float(ra[k])])
    best = max(lines, key=lambda ln: (round(ln[3], 3), ln[2]))
    return best[0], best[1], best[2], best[3]


def _axis_fit(P: np.ndarray, T: np.ndarray) -> tuple | None:
    """A part round all the way but drawn with free-form faces (no round face the import knows): its axis is the
    surface's direction of symmetry – two of its three spreads equal (within 3 %), the third clearly not."""
    if not len(T):
        return None
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    w = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if w.sum() <= 0:
        return None
    cen = (a + b + c) / 3.0
    m = (cen * w[:, None]).sum(0) / w.sum()
    X = cen - m
    val, vec = np.linalg.eigh((X * w[:, None]).T @ X / w.sum())
    for k, (p_, q_) in ((2, (0, 1)), (0, (1, 2))):
        pair = (val[p_], val[q_])
        if abs(pair[0] - pair[1]) <= 0.03 * max(pair) and abs(val[k] - np.mean(pair)) > 0.1 * max(val):
            d = vec[:, k] / np.linalg.norm(vec[:, k])
            R = X - np.outer(X @ d, d)
            return m, d, float(np.sqrt((R * R).sum(1).max())), float(w.sum())
    return None


def _mm(v: float) -> str:
    return f"{v:.0f}" if abs(v) >= 100 or abs(v - round(v)) < 0.05 else f"{v:.1f}"


# ------------------------------------------------------------------------------------------------ the plan

@dataclass
class Link:
    """A joint the names see. ``fixed`` / ``moving``: part indices on the two sides (``fixed`` the side that stays –
    for a bought part the part itself, once it has joined that side). ``origin`` (m) / ``direction``: the axis.
    ``against`` / ``with_``: the parts near each side (phase 1); ``bought``: the bought part (-1 for a pair)."""
    kind: str
    fixed: int
    moving: int
    origin: np.ndarray
    direction: np.ndarray
    why: str
    doubts: str = ""
    bought: int = -1
    sides: tuple = ((), ())
    role: str = ""


@dataclass
class Plan:
    links: list = field(default_factory=list)
    clamp: list = field(default_factory=list)       # (tool, holder) part pairs to join
    notes: list = field(default_factory=list)


def plan(work: list, C: dict, fast: list, find_root, vol: np.ndarray, motion, kin: tuple) -> Plan:
    """What the names say, before the finder joins its bodies. ``work``: the parts (internal order); ``C``: pair ->
    contacts; ``fast``: fastener flags; ``find_root``: the union-find's root of a part (fasteners, pins and rollers
    already joined); ``vol``: the parts' volumes (mm³); ``motion``: ``auto_joints.motion``; ``kin``: the motion classes
    that are joints."""
    out = Plan()
    n = len(work)
    roles = [None if fast[i] else role(work[i].name) for i in range(n)]
    if not any(roles):
        return out
    by: dict = {}
    for k in C:
        by.setdefault(k[0], []).append(k)
        by.setdefault(k[1], []).append(k)
    W = AC.World(work)
    lo, hi = AC.boxes(work)
    taken: set = set()

    # tools clamped in what holds them: a shaft filling its bore exactly (the shapes may read a turn) is one body
    for i in range(n):
        if roles[i] != "tool":
            continue
        for k in by.get(i, ()):
            cs = C[k]
            rounds = [c for c in cs if c.kind == "round"]
            if not rounds or motion(cs).cls not in kin:
                continue
            if all(c.touching and c.gap <= 0 for c in rounds):
                other = k[1] if k[0] == i else k[0]
                out.clamp.append((i, other))
                out.notes.append(f"{work[i].name} is held in {work[other].name}: by its name a tool is clamped where "
                                 "it sits, not turned")

    # pairs: a carriage on a rail, a rod in a barrel, a shaft in a bearing
    best_rail: dict = {}                                        # carriage -> (rank, link): one rail per carriage
    for k in sorted(C):
        a, b = k
        ra, rb = roles[a], roles[b]
        if not ra and not rb:
            continue
        cs = C[k]
        m = motion(cs)
        if m.cls == "roll" or m.cls == pair_rule(ra, rb):
            continue                                            # the shapes see this joint already
        if m.cls in kin and pair_rule(ra, rb) is None:
            continue
        if find_root(a) == find_root(b):
            continue                                            # fastened together
        for c_, p_ in ((a, b), (b, a)):
            if roles[c_] == "carriage" and roles[p_] not in ("carriage",):
                if m.cls in kin:
                    break
                ln = _carriage(work, W, c_, p_, cs, roles[p_] == "rail", lo, hi)
                if ln is not None:
                    rank = (roles[p_] == "rail", float(np.abs(ln.direction) @ (hi[p_] - lo[p_])), -p_)
                    if c_ not in best_rail or rank > best_rail[c_][0]:
                        best_rail[c_] = (rank, ln)
                break
        else:
            rounds = [c for c in cs if c.kind == "round"]
            if rounds and {ra, rb} in ({"rod", "barrel"}, {"rod", "cylinder"}):
                c = max(rounds, key=lambda c: c.length)
                rod = a if ra == "rod" else b
                other = b if rod == a else a
                d = np.asarray(c.direction, np.float64)
                out.links.append(Link(SLIDE, other, rod, np.asarray(c.point, np.float64), d / np.linalg.norm(d),
                                      f"by their names, {work[rod].name} slides in {work[other].name} (a rod "
                                      f"Ø{_mm(2000 * c.radius)} in its bore)",
                                      _held(m, kin), role="rod"))
            elif rounds and {ra, rb} == {"shaft", "bearing"}:
                c = max(rounds, key=lambda c: c.length)
                sh = a if ra == "shaft" else b
                other = b if sh == a else a
                d = np.asarray(c.direction, np.float64)
                out.links.append(Link(TURN, other, sh, np.asarray(c.point, np.float64), d / np.linalg.norm(d),
                                      f"by their names, {work[sh].name} turns in {work[other].name} (a shaft "
                                      f"Ø{_mm(2000 * c.radius)} in its bearing)",
                                      _held(m, kin), role="shaft"))
                # the bearing is held in its housing (whichever ring turns, the shaft turns in the housing)
                if roles[other] == "bearing":
                    seat = [(sum(x.area for x in C[q]), q[1] if q[0] == other else q[0]) for q in by.get(other, ())
                            if sh not in q and any(x.kind == "round" for x in C[q])]
                    seat = [(a_, h) for a_, h in seat if not fast[h] and roles[h] not in ("shaft", "rod")
                            and find_root(h) != find_root(sh)]
                    if seat:
                        h = max(seat)[1]
                        if (other, h) not in out.clamp:
                            out.clamp.append((other, h))
    for c_ in sorted(best_rail):
        out.links.append(best_rail[c_][1])
        taken.add(c_)

    # bought parts drawn as one solid (the parts near each found in one sweep)
    want = [i for i in range(n) if roles[i] in BOUGHT and i not in taken]
    close: dict = {i: [] for i in want}
    for p, q in (AC.near_pairs(lo, hi, TOL, want) if want else ()):
        if p in close:
            close[p].append(q)
        if q in close:
            close[q].append(p)
    for i in want:
        ln = _bought(work, W, i, roles[i], C, by, roles, fast, find_root, vol, lo, hi, motion, kin, out.notes,
                     close[i])
        if ln is not None:
            out.links.append(ln)
    return out


def _long_axis(P: np.ndarray, T: np.ndarray, normals: list) -> np.ndarray | None:
    """The direction a rail runs in, square to every contact normal: along both faces where the carriage meets it on
    two sides; else, in the contact's plane, square to the rail's narrowest width (exact for a straight rail whatever
    holes it has – a spread of its surface leant 7° towards two bolt holes)."""
    if not normals or not len(P):
        return None
    N = [np.asarray(nn, np.float64) / np.linalg.norm(nn) for nn in normals]
    n0 = N[0]
    for nn in N[1:]:
        if abs(float(nn @ n0)) < AC.PAR:
            d = np.cross(n0, nn)
            return d / np.linalg.norm(d)
    u = np.cross(n0, [1.0, 0.0, 0.0] if abs(n0[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(n0, u)
    Q = np.unique(np.round(np.stack([P @ u, P @ v], 1), 3), axis=0)

    def width(t):
        w = Q @ np.stack([np.cos(t), np.sin(t)])
        return w.max(0) - w.min(0)

    ts = np.linspace(0.0, np.pi, 720, endpoint=False)
    t = float(ts[int(np.argmin(width(ts)))])
    for step in (np.pi / 720, np.pi / 72000):
        ts = t + np.linspace(-step, step, 41)
        t = float(ts[int(np.argmin(width(ts)))])
    t += 0.5 * np.pi                                            # along the rail: square to its narrowest width
    d = np.cos(t) * u + np.sin(t) * v
    return d / np.linalg.norm(d)


def _extent(P: np.ndarray, d: np.ndarray) -> float:
    s = P @ d
    return float(s.max() - s.min()) if len(s) else 0.0


def _held(m, kin) -> str:
    """The doubt of a pair link: what the shapes alone say."""
    if m.cls == "cyl":
        return "the shapes alone let it slide and turn"
    if m.cls in kin:
        return f"the shapes say it may {m.cls} instead"
    return "the shapes alone hold it fast"


def _carriage(work, W, c_, p_, cs, named_rail: bool, lo, hi) -> Link | None:
    """A carriage-named part lying on another with no play: a slide along that part's length."""
    flats = [c for c in cs if c.kind == "flat"]
    if not flats or not any(c.touching for c in flats) or any(c.kind == "round" for c in cs):
        return None
    N = [np.asarray(c.direction, np.float64) for c in flats]
    Pp, Tp = _world(work[p_])
    Pc, _ = _world(work[c_])
    d = _long_axis(Pp, Tp, N)
    if d is None or not all(abs(float(nn @ d)) < AC.PERP for nn in N):
        return None
    lp, lc = _extent(Pp, d), _extent(Pc, d)
    if lp < LONG * lc and not named_rail:
        return None
    if lp <= lc * 1.05:
        return None                                             # nowhere to go
    area = sum(c.area for c in flats)
    w = np.array([max(c.area, 1e-12) for c in flats])
    o = (np.array([c.point for c in flats]) * w[:, None]).sum(0) / w.sum()
    d = _canon(d)
    doubts = [] if named_rail else [f"{work[p_].name} is not named a rail: only its length says which way"]
    return Link(SLIDE, p_, c_, o, d,
                f"by its name, {work[c_].name} is a carriage: it lies on {work[p_].name} ({_mm(area * 1e6)} mm² with no "
                f"play) and slides along it ({_mm(lp)} mm long)", "; ".join(doubts), role="carriage")


def _canon(d) -> np.ndarray:
    d = np.asarray(d, np.float64)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    k = int(np.argmax(np.abs(d)))
    return -d if d[k] < 0 else d


def _bought(work, W, i, r, C, by, roles, fast, find_root, vol, lo, hi, motion, kin, notes, close) -> Link | None:
    """A hinge / slewing bearing / rotary actuator / swivel / cylinder drawn as one solid: its two sides."""
    name = work[i].name
    Wi = W.get(i)
    Pi, Ti = _world(work[i])
    ax = _axis(Wi)
    fitted = ax is None
    if fitted:
        ax = _axis_fit(Pi, Ti)
    if ax is None:
        notes.append(f"{name} is named a {LABEL[r]} but has no round face to turn on: left as the shapes see it")
        return None
    o, d, rad, _area = ax
    # the shapes already see the joint on this axis: the name adds nothing
    for k in by.get(i, ()):
        if fast[k[0]] or fast[k[1]]:
            continue                                            # a bolt in its clearance hole
        m = motion(C[k])
        if m.cls in kin and abs(float(np.asarray(m.d) @ d)) > AC.PAR:
            return None
    if r == "cylinder":
        # a cylinder drawn in parts (a rod beside it on its line) is the shapes' and the pair rule's
        for k in by.get(i, ()):
            other = k[1] if k[0] == i else k[0]
            if roles[other] in ("rod", "barrel"):
                return None
    S = _samples(Pi, Ti)
    a_, b_, c_ = Pi[Ti[:, 0]], Pi[Ti[:, 1]], Pi[Ti[:, 2]]
    near: dict = {}
    tlo_i, thi_i = np.minimum(np.minimum(a_, b_), c_), np.maximum(np.maximum(a_, b_), c_)
    for j in close:
        Pj, Tj = _world(work[j])
        if not len(Tj):
            continue
        # only the triangles of each that come near the other's box
        A, B_, C_ = Pj[Tj[:, 0]], Pj[Tj[:, 1]], Pj[Tj[:, 2]]
        tlo, thi = np.minimum(np.minimum(A, B_), C_), np.maximum(np.maximum(A, B_), C_)
        sj = np.all((tlo <= hi[i] + TOL) & (thi >= lo[i] - TOL), axis=1)
        si = np.all((tlo_i <= hi[j] + TOL) & (thi_i >= lo[j] - TOL), axis=1)
        if not sj.any() or not si.any():
            continue
        pts = []
        # B's samples near j, and j's samples (inside B's box) near B
        in_box = np.all((S >= lo[j] - TOL) & (S <= hi[j] + TOL), axis=1)
        if in_box.any():
            Si = S[in_box]
            dd = _dist2(Si, A[sj], B_[sj], C_[sj])
            pts.append(Si[dd <= TOL * TOL])
        Sj = _samples(Pj, Tj[sj], cap=3000)
        jb = np.all((Sj >= lo[i] - TOL) & (Sj <= hi[i] + TOL), axis=1)
        if jb.any():
            Sj = Sj[jb]
            dd = _dist2(Sj, a_[si], b_[si], c_[si])
            pts.append(Sj[dd <= TOL * TOL])
        P = np.concatenate(pts) if pts else np.zeros((0, 3))
        if len(P):
            near[j] = P
    if not near:
        return None
    # one side per body: a body's own parts speak for it, its fasteners only when nothing else of it is here (a bolt
    # through the ring goes with what it holds, wherever its shank reaches)
    byroot: dict = {}
    for j in near:
        byroot.setdefault(find_root(j), []).append(j)
    pts_of = {rt: np.concatenate([near[j] for j in ([j for j in js if not fast[j]] or js)])
              for rt, js in byroot.items()}
    u = (S - o) @ d
    u0, u1 = float(u.min()), float(u.max())
    rside: dict = {}
    if r == "hinge":
        # round the axis: the bodies on one leaf and on the other
        dirs = {}
        for rt, P in pts_of.items():
            R = (P - o) - np.outer((P - o) @ d, d)
            ln = np.linalg.norm(R, axis=1)
            ok = ln > 0.5 * rad
            if not ok.any():
                continue
            v = (R[ok] / ln[ok, None]).mean(0)
            if float(np.linalg.norm(v)) < 0.15:
                continue                                        # all round the axis: no side
            dirs[rt] = v / np.linalg.norm(v)
        if not dirs:
            return None
        seed = max(dirs, key=lambda rt: (max(float(vol[j]) for j in byroot[rt]), -rt))
        for rt, v in dirs.items():
            rside[rt] = 0 if float(v @ dirs[seed]) >= 0 else 1
    else:
        mid = 0.5 * (u0 + u1)
        for rt, P in pts_of.items():
            uj = (P - o) @ d
            lo_, hi_ = float(np.mean(uj <= mid)), float(np.mean(uj > mid))
            if max(lo_, hi_) < 0.8:
                continue                                        # on both ends: no side
            rside[rt] = 0 if lo_ > hi_ else 1
    side = {j: rside[rt] for rt, js in byroot.items() if rt in rside for j in js}
    groups = ([j for j in side if side[j] == 0], [j for j in side if side[j] == 1])
    if not groups[0] or not groups[1]:
        return None
    # a side of fasteners only (the screws of a hinge's leaf, the bolts of a slewing ring's upper race): what they
    # are screwed into is on that side too – the parts their boxes reach into, not the bought part, not the other side
    groups = list(groups)
    for s_ in (0, 1):
        g = groups[s_]
        if not all(fast[j] for j in g):
            continue
        other = set(groups[1 - s_]) | {i}
        extra = set()
        for j in g:
            hit = np.all((lo <= hi[j]) & (hi >= lo[j]), axis=1)
            extra.update(int(x) for x in np.nonzero(hit)[0] if int(x) not in other and not fast[int(x)])
        groups[s_] = g + sorted(extra - set(g))
    r0 = {find_root(j) for j in groups[0]}
    r1 = {find_root(j) for j in groups[1]}
    if r0 & r1:
        notes.append(f"{name} is named a {LABEL[r]}, but the parts on its two sides are fastened together: "
                     "left as the shapes see it")
        return None
    kind = SLIDE if r == "cylinder" else TURN
    # the point on the axis nearest the middle of the part
    cen = S.mean(0)
    po = o + ((cen - o) @ d) * d
    doubt = "its axis is read from its shape (no round face the import knows)" if fitted else ""
    return Link(kind, i, -1, po / 1000.0, _canon(d), "", doubt, bought=i, sides=(tuple(groups[0]), tuple(groups[1])),
                role=r)


def describe(link: Link, work: list, fixed_side: int, rad: float | None = None) -> tuple[str, str]:
    """(why, doubts) of a bought part's link once its fixed side is known."""
    name = work[link.bought].name
    other = link.sides[1 - fixed_side]
    stays = link.sides[fixed_side]
    def nm(js):
        own = sorted({work[j].name for j in js if not fasteners.parse(work[j].name)})
        names = own or sorted({work[j].name for j in js})
        return ", ".join(names[:2]) + (f" and {plural(len(names) - 2, 'more part')}" if len(names) > 2 else "")

    what = "slides along" if link.kind == SLIDE else "turns about"
    why = (f"by its name, {name} is a {LABEL[link.role]} drawn as one solid: {nm(other)} {what} the axis of its own "
           f"round faces; the {LABEL[link.role]} moves as one with {nm(stays)} (the bigger side)")
    return why, link.doubts


def settle(pl: Plan, work: list, U, vol_of_root) -> list:
    """After the finder has joined its bodies (never across a link): each bought part joins its fixed side (the side
    whose biggest body is bigger), both sides' near parts join their side; returns the links that still join two
    different bodies (``fixed`` / ``moving`` set)."""
    out = []
    for ln in pl.links:
        if ln.bought < 0:
            if U.find(ln.fixed) != U.find(ln.moving):
                out.append(ln)
            continue
        s0 = {U.find(j) for j in ln.sides[0]}
        s1 = {U.find(j) for j in ln.sides[1]}
        if s0 & s1:
            continue
        v0 = max(vol_of_root(x) for x in s0)
        v1 = max(vol_of_root(x) for x in s1)
        fs = 0 if (v0, -min(s0)) >= (v1, -min(s1)) else 1
        fixed, moving = (s0, s1) if fs == 0 else (s1, s0)
        doubts = [ln.doubts] if ln.doubts else []
        if max(v0, v1) < 1.5 * min(v0, v1):
            doubts.append("its two sides are about as big: the other side may be the one that stays")
        if U.find(ln.bought) in moving:
            fs_moving = True
        else:
            fs_moving = False
        if fs_moving:
            doubts.append(f"it is fastened to the side that moves")
        fixed_l = sorted(fixed)
        moving_l = sorted(moving)
        if not fs_moving:
            for x in fixed_l:
                U.join(ln.bought, x, force=True)
        else:
            for x in moving_l:
                U.join(ln.bought, x, force=True)
        for x in fixed_l[1:]:
            U.join(fixed_l[0], x, force=True)
        for x in moving_l[1:]:
            U.join(moving_l[0], x, force=True)
        ln.fixed = ln.bought if not fs_moving else fixed_l[0]
        ln.moving = moving_l[0] if not fs_moving else ln.bought
        why, _ = describe(ln, work, fs)
        ln.why = why
        ln.doubts = "; ".join(doubts)
        out.append(ln)
    return out
