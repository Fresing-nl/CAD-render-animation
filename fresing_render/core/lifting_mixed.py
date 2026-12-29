"""Lift points and slings round a part in ONE set (task 0656a, prep P0656) – to one hook, or below one spreader. Plain
Python + NumPy, no Blender.

``lifting_wrap.solve`` already takes "any other legs" (``lifting_hang.Leg``, body 0): this module makes those legs from
the set's lift points (``PointLeg``: hole, shackle, sling), hangs both together and rates the whole by its SUPPORTS.

* A support = one lift point's leg or one sling round a part (a basket is one support, not two).
* The shackle's crown turns with its leg, so load, wraps and crowns are worked out in rounds (``ROUNDS``).
* ``level=True`` (Put on the load): a lift point's chain is shortened, in whole links and never longer than as made, to
  the length at which the load hangs level – the slings round the part and the straps keep theirs. What is left over
  ``TILT_SAID`` is said with the length that would level it (``tilt_words``; the length is hung once to be sure).
* Forces to plan with (``Mixed.planned``): 1–2 supports the hang's own; 3 or more by the project's "3 / 4 legs" rule
  (C3, ``mode``; from a spreader always two carry), never less than the hang's own: 'rigid' = half the load, or what the
  support carries in any pair that can hold the load by itself when that is more; 'equalised' = W / n; 'dnv' = 1.25 W / n.

SI units: m, kg, N. World coordinates of the load at rest, z up."""

from __future__ import annotations

import copy
import itertools
import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting
from . import lifting_hang as HG
from . import lifting_set as LS
from . import lifting_snap as SN
from . import lifting_wrap as LW
from . import units
from . import units_text as ut

ROUNDS = 6                     # rounds of crowns / lengths and hang
SETTLED = 0.0005               # m: the crowns stand still
TILT_SAID = 1.0                # degrees: a load further off level is said, with the length that would level it (amber)
LEVEL_OK = 0.3                 # degrees: near enough to level to stop looking for a better length
LEVEL_TRIES = 4                # hangs to find that length
SHORTEST = 0.10                # m: no shorter sling is proposed
SLACK = "slack – it carries nothing"         # (the words of a lift point's row in Rigging, at Check and on the sheet)
RULE = 2                       # of that row as it is stored: 2 = a slack sling is amber, a length said was tried (0926)
HALF_UNDER = "Hang every sling of the set from the spreader, or none of them."
G = LW.G


@dataclass
class PointLeg:
    """A lift point's leg: hole, shackle (None: the sling's own hook in the hole), sling."""
    node: str                  # the lift_point node
    point: SN.LiftPoint
    shackle: SN.Shackle | None
    leg: str                   # the sling's node
    length: float              # m, as used (``level`` writes it)
    nominal: float = 0.0       # m, as made (0 = ``length``)
    pitch: float = 0.0         # m, a chain's link pitch (0 = cannot be shortened)
    wll: float = 0.0           # kg, one leg straight
    kind: str = ""             # the sling's kind
    fitting: str = ""          # the shackle's node
    port: int | None = None    # the spreader's bottom padeye (None: to the hook)
    extra: float = 0.0         # m between that top and the sling (a shackle under the padeye, a second sling in line)
    crown: np.ndarray | None = None      # rest frame
    snap: SN.Snap | None = None
    key: str = ""              # the hang leg's name (the point's, unless a sling round a part has it)
    end: float = 0.0           # m: how thick the sling's own end is that goes through the hole (no shackle; 0 = not known)

    @property
    def name(self) -> str:
        return self.point.name

    @property
    def hang(self) -> str:
        return self.key or self.point.name


@dataclass
class Mixed:
    wrap: LW.Result            # paths, hang (body 0 the load, body 1 the spreader), spreader
    points: list               # PointLeg, with crown / snap / length as used
    planned: dict = field(default_factory=dict)     # support name -> N it is planned for (a basket: its vertical share)
    rows: list = field(default_factory=list)        # one per lift point: dict (force, planned, angle, use, status, words)
    words: list = field(default_factory=list)       # (words, "bad" | "warn" | "ok")
    rounds: int = 0
    tilt: float = 0.0          # degrees off level
    levels: dict = field(default_factory=dict)      # point name -> the length (m) that would level it, exactly as tried
    said: dict = field(default_factory=dict)        # point name -> that length in the user's units, tried as it reads
    links: bool = False        # a length would level it, but no whole number of the chain's links gives it
    ends: list = field(default_factory=list)        # the ends as hung

    @property
    def problems(self) -> list:
        return self.wrap.problems

    @property
    def count(self) -> int:
        """How many supports the load has."""
        return len(self.ends) + len(self.points)

    @property
    def blocked(self) -> bool:
        return self.wrap.blocked or any(s == "bad" for _w, s in self.words)

    def leg(self, name):
        """The hang's leg of the lift point (or the choke) ``name``."""
        key = next((p.hang for p in self.points if p.name == name), name)
        return next(lg for lg in self.wrap.hang.legs if lg.name == key)


# ---------------------------------------------------------------------------------------------------------------------
# the lift points' legs

END_WORDS = {"chain": "the chain's end link", "wire": "the rope's eye", "web_sling": "the web sling's eye",
             "round_sling": "the round sling"}


def end_size(kind: str, num) -> float:
    """How thick (m) the end of a sling is that goes straight through a hole: a chain's connecting link and a rope's eye as
    they are drawn (``lifting_hook.connector``), a soft sling bunched round (one strand's section). 0 = not known."""
    if kind == "chain":
        return 1.2 * float(num.diameter or 0.0)
    if kind == "wire":
        return float(num.diameter or 0.0)
    if kind not in ("web_sling", "round_sling") or not num.wll:
        return 0.0
    from . import lifting_gear as GR
    q = GR.web_sling_sizes(num.wll / 1000.0) if kind == "web_sling" else GR.round_sling_lay(num.wll / 1000.0)
    return 2.0 * math.sqrt(q.get("strand_width", q.get("width")) * q["thickness"] / math.pi)


def _own_way(g, e) -> list:
    """The nodes above the end ``e`` that carry only it: up to (not with) a spreader, a start or where ways part."""
    out = []
    for x in LS.path_up(g, e)[1:]:
        if g.kind(x) == "spreader" or g.kind(x) in LS.STARTS or len(g.children(x)) > 1:
            break
        out.append(x)
    return out


def point_legs(graph, points: dict, lookup=None, groups=None, lengths: dict | None = None) -> list:
    """The ``PointLeg``s of a set: ``points`` = {lift_point node id: LiftPoint} (their names are the legs' names).
    ``lengths`` {lift_point node id: m > 0}: a length typed for that point's sling (Rigging's "Leg")."""
    g = LS.flatten(graph, groups)
    out = []
    for n in g.nodes:
        if n.get("kind") != "lift_point":
            continue
        e = n["id"]
        if points.get(e) is None:
            raise LW.WrapError(f"Pick the hole of {g.title(e)} on the load first.")
        up = LS.path_up(g, e)[1:]
        leg = next((x for x in up if g.kind(x) in LS.LEGS), None)
        sp = next((i for i, x in enumerate(up) if g.kind(x) == "spreader"), None)
        if leg is None or (sp is not None and up.index(leg) > sp):
            raise LW.WrapError(f"{g.title(e)[:1].upper()}{g.title(e)[1:]} has no sling above it: put a sling between.")
        fit = next((x for x in up[:up.index(leg)] if g.kind(x) == "shackle"), None)
        s = SN.shackle_of_node(g.node(fit), lookup) if fit is not None else None
        num = LS.numbers(g.node(leg), lookup)
        own = _own_way(g, e)
        above = up[up.index(leg) + 1:sp]
        if any(g.kind(x) in LS.LEGS and x not in own for x in above):
            raise LW.WrapError(f"{g.title(e)[:1].upper()}{g.title(e)[1:]} hangs from a link below another sling: beside "
                               "slings round a part a lift point's sling goes straight to the hook's link or a spreader.")
        wlls = [float(LS.numbers(g.node(x), lookup).wll or 0.0) for x in own if g.kind(x) in LS.LEGS]
        pl = PointLeg(e, points[e], s, leg, float(num.length or 0.0), float(num.nominal or num.length or 0.0),
                      float(num.pitch or 0.0), min([w for w in wlls if w > 0], default=float(num.wll or 0.0)),
                      g.kind(leg), fit or "")
        if s is None and not any(g.kind(x) == "hook" for x in up[:up.index(leg)]):
            pl.end = end_size(g.kind(leg), num)
        if pl.length <= 0:
            raise LW.WrapError(f"The {g.title(leg)} above {g.title(e)} has no length: type it in its settings.")
        pl.extra = sum(float(LS.numbers(g.node(x), lookup).length or 0.0) for x in own if g.kind(x) in LS.LEGS and x != leg)
        if sp is not None:
            link = next(k for k in g.links if k["from"] == up[sp] and k["to"] == up[sp - 1])
            pl.port = int(link.get("port", 0) or 0)
            pl.extra += sum(LW._inside_length(g.node(x), lookup) for x in up[up.index(leg) + 1:sp]
                            if g.kind(x) == "shackle")
        typed = float((lengths or {}).get(e) or 0.0)
        if typed > 0:
            pl.length = typed
        out.append(pl)
    return out


def _move(M, p):
    return (np.asarray(M, float) @ np.r_[np.asarray(p, float), 1.0])[:3]


def _crowns(pls, tops) -> float:
    """Snap every shackle towards its leg's top (rest frame); how far the crowns moved (m)."""
    far = 0.0
    for p, t in zip(pls, tops):
        if p.shackle is None:
            q = np.asarray(p.point.centre, float).copy()
        else:
            p.snap = SN.snap(p.point, p.shackle, t)
            q = np.asarray(p.snap.crown, float)
        far = max(far, math.inf if p.crown is None else float(np.linalg.norm(q - p.crown)))
        p.crown = q
    return far


def hang_legs(pls, padeyes: dict | None = None) -> list:
    """The hang solver's legs (body 0) of the lift points with their crowns as they are. ``padeyes`` {port: spot of the
    spreader at rest}."""
    return [HG.Leg(p.hang, None if p.port is None else (1, padeyes[p.port]), (0, tuple(p.crown)), p.length + p.extra)
            for p in pls]


def legs_at_rest(pls, hook, bottom=None, M=None) -> list:
    """The lift points' hang legs with the load at rest – for ``lifting_wrap.balance``, which only moves a sling. A
    spreader's ``bottom`` padeyes and its rest matrix ``M`` when it hangs below one."""
    pls = [copy.copy(p) for p in pls]
    eyes = {} if M is None else {k: _move(M, b) for k, b in enumerate(bottom)}
    _crowns(pls, [np.asarray(hook, float) if p.port is None else eyes[p.port] for p in pls])
    return hang_legs(pls, eyes)


# ---------------------------------------------------------------------------------------------------------------------
# the hang

@dataclass
class _Job:
    """What every hang of one ``solve`` shares."""
    ends: list
    mass: float
    cog: np.ndarray
    hook: np.ndarray
    legs: list                 # the spreader's top legs
    bodies: list
    padeyes: dict              # port -> spot at rest


def _tops(job, pls) -> list:
    return [job.hook if p.port is None else job.padeyes[p.port] for p in pls]


def _need(job, pls, ends) -> dict:
    """{point name: the length (m, the sling's own) at which the load hangs level}, the slings round the part as they are:
    the hook over the CoG – or the spreader's padeyes level – at the height the wraps' legs give it."""
    zs = []
    for e in ends:
        tops = ([e.top_on[1], e.top2_on[1]] if e.across and not e.swapped else [e.top2_on[1], e.top_on[1]] if e.across
                else [None if e.top_on is None else e.top_on[1]] * len(e.points))
        for q, L, x, t in zip(e.points, e.lengths, LW._extras(e), tops):
            xy = job.cog[:2] if t is None else np.asarray(t, float)[:2]
            h2 = (L + x) ** 2 - float(np.sum((xy - np.asarray(q, float)[:2]) ** 2))
            if h2 <= 0:
                return {}                                # the wrap does not reach: said by the hang
            zs.append(float(q[2]) + math.sqrt(h2) - (0.0 if t is None else float(t[2])))
    if not zs:
        return {}
    z = float(np.mean(zs))
    out = {}
    for p in pls:
        t = np.r_[job.cog[:2], 0.0] if p.port is None else np.asarray(job.padeyes[p.port], float)
        d = np.r_[t[:2], t[2] + z] - p.crown
        out[p.name] = float(np.linalg.norm(d)) - p.extra if d[2] > 0 else 0.0
    return out


def _links(p, need: float) -> float:
    """A chain's length in whole links nearest to ``need``, never longer than made; a strap keeps its length."""
    if p.pitch <= 0 or need <= 0:
        return p.length
    k = max(0, round((p.nominal - need) / p.pitch))
    return p.nominal - k * p.pitch


def _run(job, pls, level: bool) -> tuple:
    """Rounds of crowns (and chain lengths) and hang until the crowns stand still: (Result, ends as hung, rounds)."""
    ends = [LW._fresh(e) for e in job.ends]
    if level:                                            # the slings round the part, laid with the load at rest
        for e in ends:
            LW.prepare(e)
            tops = [np.asarray(t, float) for t in LW._tops_world(e, job.hook, [np.eye(4)] * 2)]
            LW.place(e, tops if e.across else tops[0])
    tops, res, rnd = _tops(job, pls), None, 0
    for rnd in range(1, ROUNDS + 1):
        far = _crowns(pls, tops)
        if level:
            need = _need(job, pls, ends)
            for p in pls:
                new = _links(p, need.get(p.name, 0.0))
                far = max(far, abs(new - p.length))
                p.length = new
        if res is not None and far < SETTLED:
            break
        ends = [LW._fresh(e) for e in job.ends]
        res = LW.solve(ends, job.mass, job.cog, job.hook, legs=job.legs + hang_legs(pls, job.padeyes), bodies=job.bodies)
        if res.hang is None:
            break
        Pi = np.linalg.inv(np.asarray(res.hang.poses[0], float))
        by = {lg.name: lg for lg in res.hang.legs}
        tops = [_move(Pi, by[p.hang].top) for p in pls]
    return res, ends, rnd


def solve(ends, pls, mass: float, cog, hook, plan: dict | None = None, level: bool = True, mode: str = "rigid",
          say_level: bool = True) -> Mixed:
    """Hang the load (``mass`` kg) from its slings round a part (``ends``: ``lifting_wrap.End``) and its lift points
    (``pls``). ``plan``: the spreader as ``lifting_wrap.spreader_plan`` reads it – then every end and every ``PointLeg``
    hangs from it. ``mode``: the "3 / 4 legs" rule. Neither ``ends`` nor ``pls`` is changed but for a spreader's padeyes
    (``top_on``) on the ends."""
    cog, hook = np.asarray(cog, float), np.asarray(hook, float)
    ends0, pls = list(ends), [copy.copy(p) for p in pls]
    if any((p.port is None) != (plan is None) for p in pls):
        raise LW.WrapError(HALF_UNDER)
    names = {nm for e in ends0 for nm in (e.name, f"{e.name}1", f"{e.name}2")}
    for p in pls:
        p.key = p.name if p.name not in names else f"Point {p.name}"
    M, job = None, _Job(ends0, float(mass), cog, hook, [], [], {})
    top_names = []
    if plan is not None:
        for p in pls:
            if not 0 <= p.port < len(plan["bottom"]):
                raise LW.WrapError(f"The spreader has no bottom padeye {p.port + 1} for lift point {p.name}.")
        ids = [e.node for e in ends0]
        M, hang, top_names = LW.spreader_hang(
            ends0, [plan["ports"][i] for i in ids], plan["mass"], plan["cog"], plan["top"], plan["bottom"],
            plan["top_lengths"], extras=[plan.get("extra", {}).get(i, 0.0) for i in ids],
            between=[plan.get("between", {}).get(i, []) for i in ids],
            ports2=[plan.get("ports2", {}).get(i) for i in ids],
            extras2=[plan.get("extra2", {}).get(i, 0.0) for i in ids],
            between2=[plan.get("between2", {}).get(i, []) for i in ids], more=[(p.point.centre, p.port) for p in pls])
        job.legs, job.bodies = hang["legs"], hang["bodies"]
        job.padeyes = {k: _move(M, b) for k, b in enumerate(plan["bottom"])}
        mode = "rigid"                                   # as ``lifting_set`` rates a spreader's drops: two carry
    try:
        res, now, rnd = _run(job, pls, level)
    except LW.WrapError as err:
        return Mixed(LW.Result(None, [], 0, 0.0, [str(err)]), pls)
    out = Mixed(res, pls, rounds=rnd, ends=now)
    if res.hang is None:
        return out
    if plan is not None:
        checks = LW.plumb_checks(res, now)
        for p in res.paths:
            if p.rating is not None and p.end in checks:
                p.rating.checks.extend(checks[p.end])
        res.spreader = LW.SpreaderHang(M, np.asarray(res.hang.poses[1], float), top_names, checks)
    _point_problems(res, pls)
    out.tilt = float(res.hang.tilts[0])
    _rate(out, float(mass), mode)
    if out.tilt > TILT_SAID and not res.problems:
        if say_level:
            out.levels, out.said, out.links = _levels(job, out)
        out.words.append((tilt_words(out), "warn"))
        res.notes = [n for n in res.notes if not n.startswith("The load hangs tilted by")]
    return out


def _point_problems(res, pls) -> None:
    """The hang's "Leg 1 is too short to reach its point …" said of a lift point's sling."""
    for i, w in enumerate(res.problems):
        p = next((p for p in pls if w.startswith(f"Leg {p.hang} is too short to reach its point")), None)
        if p is not None:
            where = "the hook" if p.port is None else "the spreader's padeye"
            res.problems[i] = f"The sling on point {p.name} is too short to reach {where}: choose a longer sling."


# ---------------------------------------------------------------------------------------------------------------------
# off level (the owner's answer of 22 Dec 2026: allowed, amber, with the length that would level it)

def _length_steps():
    """Extra digits for ut.finer, through the first step of a millimetre or less in the user's units."""
    ch = units.current()
    u = ch.unit("distance")
    if u.key == "ft_in":
        step, divisor = units.IN / ch.preset.fraction, 2
    else:
        step, divisor = u.factor / 10 ** ch.preset.decimals.get("distance", u.decimals), 10
    for more in itertools.count():
        yield more
        if step <= 0.001:
            return
        step /= divisor


def _levels(job, mx) -> tuple:
    """({point name: the length (m) that levels the load}, {point name: its words}, whether only the chain's links are in
    the way). A length is written in the user's units, READ BACK out of those words and hung to be sure: the load then
    hangs within ``TILT_SAID``; where his decimals do not do, the words say more of them (task 0926). A chain's length is
    whole links: hung as it is and as it reads. {} when no length of the lift points' slings does it."""
    pls = [copy.copy(p) for p in mx.points]
    need = _need(job, pls, mx.ends)
    best = None                                          # (tilt, {name: length})

    def tilt(lengths):
        for p in pls:
            p.length = lengths[p.name]
        try:
            res, ends, _r = _run(job, pls, False)
        except LW.WrapError:
            return None, None, None
        if res.hang is None or res.problems:
            return None, None, None
        return float(res.hang.tilts[0]), res, ends

    for _ in range(LEVEL_TRIES):
        if len(need) != len(pls) or min(need.values()) < SHORTEST:
            break
        off, res, ends = tilt(need)
        if off is None:
            break
        if best is None or off < best[0]:
            best = (off, need)
        if off <= LEVEL_OK:
            break
        need = _levelled(res.hang, pls, ends)
    if best is None or best[0] > TILT_SAID:
        return {}, {}, False
    now = {p.name: p.length for p in mx.points}
    links, exact = False, {}
    for p in mx.points:
        L = best[1][p.name]
        chain = p.pitch > 0 and L <= p.nominal + p.pitch / 2
        links = links or chain
        exact[p.name] = _links(p, L) if chain else L
    made = {p.name for p in mx.points if p.pitch > 0 and exact[p.name] <= p.nominal + 1e-9}
    tried = set()
    for more in _length_steps():
        words = {n: ut.finer(L, 2, more) for n, L in exact.items()}
        keep = {n for n in exact if words[n] == ut.finer(now[n], 2, more) or abs(exact[n] - now[n]) < 1e-6}
        read = {n: now[n] if n in keep else units.read(words[n], "distance") for n in exact}
        if len(keep) == len(exact) or tuple(read.values()) in tried or min(read.values()) <= 0:
            continue
        tried.add(tuple(read.values()))
        off = tilt(read)[0]
        if off is None or off > TILT_SAID:
            continue
        got = {n: exact[n] if n in made and n not in keep else L for n, L in read.items()}
        if got != read:
            off = tilt(got)[0]
            if off is None or off > TILT_SAID:
                continue
        return {n: L for n, L in got.items() if n not in keep}, {n: w for n, w in words.items() if n not in keep}, False
    return {}, {}, links


def _levelled(h, pls, ends) -> dict:
    """The next lengths to try: the hung load turned level about its slings round the part, tops where they are."""
    R = np.asarray(h.poses[0], float)[:3, :3]
    up = R @ np.array([0.0, 0.0, 1.0])
    ax = np.cross(up, [0.0, 0.0, 1.0])
    s, c = float(np.linalg.norm(ax)), float(up[2])
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Q = np.eye(3) + K + K @ K * ((1 - c) / (s * s) if s > 1e-12 else 0.0)
    by = {lg.name: lg for lg in h.legs}
    B = np.mean([by[nm].bottom for e in ends for nm in e.leg_names], axis=0)
    out = {}
    for p in pls:
        lg = by[p.hang]
        q = B + Q @ (np.asarray(lg.bottom, float) - B)
        # (a slack sling's own length says nothing: the straight way is what it needs)
        out[p.name] = float(np.linalg.norm(np.asarray(lg.top, float) - q)) - p.extra
    return out


def tilt_words(mx) -> str:
    """"The load hangs 6° off level – a sling of 1.85 m on point 1 would level it"."""
    head = f"The load hangs {ut.deg(mx.tilt, 0 if mx.tilt >= 2 else 1)} off level – "
    if mx.links:
        return head + "whole links of its chain do not bring it closer: use another sling length, or move a sling round the part"
    if not mx.levels:
        return head + "no length of the lift points' slings alone levels it: move a sling round the part, or change its length"
    by = {p.name: p for p in mx.points}

    def word(nm):
        return "chain" if by[nm].kind == "chain" else "sling"
    return head + " and ".join(f"a {word(nm)} of {mx.said[nm]} on point {nm}" for nm in mx.levels) + " would level it"


def read_row(r: dict | None) -> dict | None:
    """A stored hang (``rig_result``) as it is read: one written before task 0926 (its "Lift points" row has no ``rule``)
    says a slack sling in amber, and no longer promises a length that was not tried as it reads."""
    row = next((c for c in (r or {}).get("checks") or [] if c.get("title") == "Lift points" and "parts" in c), None)
    if row is None or row.get("rule", 1) >= RULE:
        return r
    rank = lifting._RANK
    for x in row["parts"]:
        if x.get("message") == SLACK and rank.get(x.get("status"), 1) < rank[lifting.AMBER]:
            x["status"] = lifting.AMBER
    row["status"] = max([row["status"], *(x["status"] for x in row["parts"])], key=lambda s: rank.get(s, 1))
    row["words"], row["rule"] = lifting.STATUS_WORDS[row["status"]], RULE
    head, dash, tail = str(r.get("off_level") or "").partition(" – ")
    if "would level it" in tail:
        r["off_level"] = head + dash + "press Hang on the hook again for the length that levels it"
    return r


# ---------------------------------------------------------------------------------------------------------------------
# the supports and what each is planned for

def supports(mx: Mixed) -> list:
    """[(name, [its hang legs])] – a basket's two legs are one support; a lift point under its hang leg's name (its own,
    unless a sling round a part has it)."""
    by = {}
    for lg in mx.wrap.hang.legs:
        by.setdefault(lg.name, lg)
    return [(e.name, [by[n] for n in e.leg_names]) for e in mx.ends] + [(p.hang, [by[p.hang]]) for p in mx.points]


def _up(lg) -> float:
    return lg.force * math.cos(math.radians(lg.angle))


def verticals(sup, cog_w, W: float, mode: str = "rigid") -> dict:
    """{support: the vertical force (N) it is planned for}: up to two supports what the hang gives them; three or more
    never less than the rule's part – 'rigid' also what it carries in any pair of supports the CoG lies between (within
    0.02 m + 5 % of their distance off their line), for such a pair can end up holding the load alone."""
    up = {n: sum(_up(lg) for lg in legs) for n, legs in sup}
    if len(sup) < 3:
        return up
    at = {n: np.mean([lg.bottom for lg in legs], axis=0) for n, legs in sup}
    least = {"rigid": W / 2, "equalised": W / len(sup), "dnv": LS.SKEW_DNV * W / len(sup)}[mode]
    out = {n: max(v, least) for n, v in up.items()}
    for a, b in itertools.combinations(up, 2) if mode == "rigid" else ():
        d = (at[b] - at[a])[:2]
        L = float(np.linalg.norm(d))
        if L < 1e-6:
            continue
        t = float((cog_w[:2] - at[a][:2]) @ d) / (L * L)
        off = float(np.linalg.norm(at[a][:2] + t * d - cog_w[:2]))
        if 0.0 <= t <= 1.0 and off <= 0.02 + 0.05 * L:
            out[a], out[b] = max(out[a], W * (1 - t)), max(out[b], W * t)
    return out


def _rate(mx: Mixed, mass: float, mode: str = "rigid") -> None:
    """``planned``, the lift points' ``rows`` and the words."""
    h = mx.wrap.hang
    sup = supports(mx)
    legs = dict(sup)
    up = verticals(sup, np.asarray(h.cogs[0], float), mass * G, mode)
    paths = {p.name: p for p in mx.wrap.paths}
    n = len(sup)
    under = any(p.port is not None for p in mx.points)
    # C3's second look (``lifting.multi_leg``, ``lifting_set.multi_factor``): the whole against its marked rating, 2.1 / 1.5
    # x one leg – with "equalised" and "dnv" more than the equal share
    f = None if under or n < 3 else LS.multi_factor(n, max(lg.angle for _n, lgs in sup for lg in lgs), mode)
    least = 0.0 if f is None or mode == "rigid" else mass * G / f
    for e in mx.ends:
        p = paths[e.name]
        lgs = legs[e.name]
        own = LW.carried_by(e.hitch, lgs, e.across) * G
        cos = 1.0 if e.hitch == "basket" else max(0.1, math.cos(math.radians(max(lg.angle for lg in lgs))))
        mx.planned[e.name] = max(own, up[e.name] / cos, least * (
            math.cos(math.radians(max(lg.angle for lg in lgs))) if e.hitch == "basket" else 1.0))
        if n >= 3 and p.rating is not None and p.rating.wll:
            use = mx.planned[e.name] / G / p.rating.wll
            if use >= 0.8 and mx.planned[e.name] > 1.005 * own:
                mx.words.append((f"Sling {e.name}: {use * 100:.0f} % of its rating, as planned for {n} supports",
                                 "bad" if use > 1 + 1e-9 else "warn"))
    for p in mx.points:
        lg = legs[p.hang][0]
        F = max(lg.force, up[p.hang] / max(0.1, math.cos(math.radians(lg.angle))), least)
        mx.planned[p.hang] = F
        row = {"node": p.node, "name": p.name, "force": lg.force, "planned": F, "angle": lg.angle, "taut": lg.taut,
               "length": p.length, "words": [], "status": "ok", "side_angle": None, "share": 1.0, "use": None,
               "reds": []}                               # (reds: what no number of the rating says)
        uses = [("the sling", F / G / p.wll)] if p.wll else []
        if p.shackle is not None:
            sn = SN.snap(SN.hanging(p.point, h.poses[0]), p.shackle, lg.top)
            row["side_angle"], row["share"] = sn.side_angle, sn.share
            row["words"] += [(f"Point {w}", "bad" if st == "red" else "warn") for st, w in sn.fit]
            if sn.share <= 0:
                row["words"].append((f"Point {p.name}: the leg pulls {ut.deg(sn.side_angle, 0)} out of the shackle's "
                                     "plane – not allowed", "bad"))
            else:
                if sn.share < 1.0 - 1e-9:
                    row["words"].append((f"Point {p.name}: the leg pulls the shackle {ut.deg(sn.side_angle, 0)} sideways – "
                                         f"it carries {sn.share * 100:.0f} %", "warn"))
                uses.append(("the shackle", F / G / (p.shackle.wll * sn.share)))
            if sn.padeye_angle > lifting.SIDE_LOAD_ANGLE:
                row["words"].append((f"Point {p.name}: {SN.PADEYE_NOTE}", "ok"))
        elif 0.0 < p.point.hole < p.end - 1e-6:          # (its own end in the hole: does it go through?)
            row["words"].append((f"Point {p.name}: {END_WORDS.get(p.kind, 'the end of its sling')} ({ut.mm(p.end, 0)}) does "
                                 f"not go through the hole ({ut.mm(p.point.hole, 0)}) – put a shackle between", "bad"))
        if p.wll <= 0:
            row["words"].append((f"Point {p.name}: the WLL of its sling is not known – it is not judged", "warn"))
        row["reds"] = [w for w, s in row["words"] if s == "bad"]
        if uses:
            what, row["use"] = max(uses, key=lambda x: x[1])
            if row["use"] >= 0.8:
                row["words"].append((f"Point {p.name}: {what} is used {row['use'] * 100:.0f} %",
                                     "bad" if row["use"] > 1 + 1e-9 else "warn"))
        if lg.angle > lifting.MAX_LEG_ANGLE + 1e-6:
            row["words"].append((f"Point {p.name}: the leg stands {ut.deg(lg.angle, 0)} from the vertical – not rated above "
                                 f"{ut.angle(lifting.MAX_LEG_ANGLE)}", "bad"))
        elif under and lg.angle > LW.SPREADER_PLUMB:
            row["words"].append((f"Point {p.name}: its sling hangs {ut.deg(lg.angle, 0)} off the plumb from the spreader's "
                                 "padeye: it pulls the padeye sideways – use the padeye over the point", "warn"))
        if not lg.taut:
            row["words"].append((f"Point {p.name}: its sling is {SLACK}", "warn"))
        st = {s for _w, s in row["words"]}
        row["status"] = "bad" if "bad" in st else "warn" if "warn" in st else "ok"
        mx.rows.append(row)
        mx.words += row["words"]
    if n >= 3:
        mx.words.append((f"{n} supports on a rigid load: planned as " + {
            "rigid": "two carrying it", "equalised": "an equal share each", "dnv": "1.25 × an equal share"}[mode], "ok"))
