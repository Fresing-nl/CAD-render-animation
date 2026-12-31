"""A set of lifting gear as a GRAPH of nodes and links (task 0479, Lifting G1; study 0458, owner's pick 2 D) – plain
Python, no Blender.

The owner's "node set-up maker": a set starts at a lifting location (a crane's hook, a hoist's hook, a fixed point),
runs through connectors, legs, spreaders and hoists, and ends at lift points on the load. The five template cards of
the coming Lifting gear window (G2) are ready-made starting graphs (``template``). G2 builds its node canvas from this
data and writes it back; G3 puts hoists into assemblies. Nothing here is stored in a project yet.

**The format** (``rigging.graph`` of a library item of kind ``rigging_set``, or a set kept once on a load)::

    {"nodes": [
        {"id": "n1", "kind": "crane_hook", "pos": [0, 0]},
        {"id": "n2", "kind": "quad_set", "ref": "builtin:QS8-10"},
        {"id": "n3", "kind": "chain", "grade": 8, "diameter": 10, "length": 2.5, "shorten_links": 0},
        {"id": "n4", "kind": "shackle", "wll": 4.75, "style": "bow", "pin": "safety"},
        {"id": "n5", "kind": "lift_point"}, ...],
     "links": [{"from": "n1", "to": "n2"}, {"from": "n2", "to": "n3", "port": 0}, ...],
     "next": 18,                               # the next free id number: ids are never used again in a set
     "method": "uniform"}                      # or "trig" (the rating method; uniform when missing)

* A node has an ``id`` (stable, never re-used), a ``kind`` (``KINDS``), inline numbers **or** a ``ref`` to a library
  item ("builtin:<class>" or a path of the user's library – inline numbers win over the item's) and an optional
  ``name``. ``pos`` (its place on G1's canvas ``[x, y]``) is **no longer used** (task 0545: the canvas lays itself out
  from the links' order): a file that has it is read and keeps it, nothing writes or needs it. Units of inline numbers:
  WLL in t, masses in kg, lengths in m, chain / rope diameters in mm.
* A link runs from the node nearer the start (``from``) to the one nearer the load (``to``); ``port`` names which out
  of a node with several (a quad set's legs 0–3: 0 and 1 hang from its first intermediate link, 2 and 3 from the second;
  a spreader's bottom padeyes 0 …; a group's ends). **A node's children are in port order** (links without a port after
  those with one, in their order in the list) – the canvas draws them left to right in that order (task 0545).
* **A frame hung by two** (task 0545, format 1.1 – only an addition): a spreader may hang from up to as many LEGS as it
  has top padeyes (``top``; 2 when it says none); each such link names the top padeye it hangs on with ``in`` (0 …).
  ``rate`` rates the legs above it as one sling of n legs (their angles), the frame carries everything below it. An
  older app reads such a file and says "Two ways meet again …" in plain words.
* **Round a part** (task 0602; offered from task 0604b): an end node ``round_part`` below a round sling, web sling or
  chain, with its own choices ``hitch`` (choke / basket), ``wraps`` (1 / 2), ``turn`` and ``choke_at`` (degrees),
  ``pads`` (yes / no). Its keys ``part`` and ``spot`` (the part's uid and the spot, world m) live **only in a solving
  copy** (``blender/lifting_wrap.filled``): the load's own set and a set saved to the library never carry them – the
  spot is the project's (``FRLiftWrap``). A set may have lift points and ends round a part together (task 0656a), to
  one hook or below one spreader; what is not hung is refused (``wrap_refusals``).
* **A basket across two padeyes** (task 0655e, format 1.1 – only an addition): a round sling or web sling right above an
  end round a part whose ``hitch`` is basket may hang from TWO bottom padeyes of one spreader – two links in, each with
  its end of the sling as ``in`` (0 / 1), straight from the padeyes or through a shackle of its own each. It is ONE
  sling: ``rate`` counts it once. An older app reads such a file and says "Two ways meet again …" in plain words.
* **A sling's size from a table** (task 0657a, format 1.1 – only additions): a ``round_sling`` / ``web_sling`` node may
  carry the row of a sling table it was picked from, stamped in (``core/sling_standard.stamp``): ``colour`` (an EN
  1492 name or "#RRGGBB"), ``width`` and ``thickness`` (mm), a web sling's ``eye`` (mm) and ``stripes``, and ``std`` =
  ``{"id", "name", "version"}`` of the table (none for the built-in EN code). A newer table or a missing folder
  changes nothing. If the stamped version declares conflicting units, the leg keeps its look but cannot be rated.
  An older app reads such a set and ignores the extra keys.
* **A chain's or wire rope's size from a table** (task 0657e, only additions): the leg's own ``diameter`` / ``grade`` /
  ``wll`` (as before 0657e) are the row's, with ``wll2`` / ``wll4`` (t: what the company marks on a sling of 2 and of 3 or 4
  legs up to 45°), ``colour`` (its TAG's colour) and ``std``. ``rate`` reads ``wll2`` / ``wll4`` as a ceiling: such a sling is
  never rated higher than its tag. A leg without them is rated as ever; an older app leaves the ceiling out.
* Several start nodes are allowed in the format (two hoists or two cranes on one load); ``problems`` with
  ``solving=True`` says "two starts: multi-crane lifts come next" (tandem is its own task).

**Refused in plain words** (``problems``: a list of sentences, never an exception): a loop, a path that splits and joins
again ("not solved yet"), a leg straight into a leg, a node with no way to a start, an end that is not a lift point,
more or fewer ends than picked points ("pick which 4 points"), a kind this version does not know (made with a newer app).
A spreader hung by two legs (``in`` ports) is not "joined again" (task 0545).

**Ratings** (``rate``): the uniform load method of EN 818-4 (chain), EN 13414-1 (wire rope) and EN 1492-1 / -2 (web /
round slings) – one mode factor per leg count and the largest leg angle – and the trigonometric method (ASME B30.9 /
LEEA: T = W / (n·cos β), two legs carry on a rigid load with 3 or 4) behind a switch. Mixed leg WLLs: the smallest
counts. Every node's need and use %; the weakest item named ("limited by shackle A").

Sources of the factors (checked 3 Dec 2026 through public pages; the standards' own texts were not read – they are
sold, and the web machine's network does not reach the pages themselves; see the task report):
* Uniform load method, 1 leg 1.0; 2 legs 1.4 (0–45° to the vertical) / 1.0 (45–60°); 3 and 4 legs 2.1 / 1.5; above
  60° not rated; a 4-leg sling is rated as a 3-leg one: LEEA COPSULE 1.A5.4 "Principles for the selection of slings"
  (copsule.leeaint.com), the LEEA foundation guide "Uniform load method – multi-leg slings" (open-exam-prep.com), and
  makers' EN 13414-1 / EN 1492-2 tables (Certex load diagrams, Mennens round sling sheets: 1.4 / 1.0 basket and 2-leg
  factors). The same factors were already used by ``core/lifting.assembly_factor`` (task 0182, study 0180 [S…]).
* Trigonometric method: T = (W / N) / cos β, N = 2 for a rigid load on 3 or 4 legs (LEEA foundation guide
  "Trigonometric method"; NSW "Selecting the connection method": "two, three and four leg slings … only ever rely on
  the capacity of 2 legs"; Hoist magazine "Sling geometry").
* Grade 10 ≈ 1.25 × grade 8 at the same chain size (Certex "Benefits of grade 10"; Crosby: "EN 818-4:2008 WLL + 25 %").
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field

from . import units_text as ut

G = 9.80665

# ---------------------------------------------------------------------------------------------------------------------
# Kinds

STARTS = ("crane_hook", "hoist_hook", "fixed_point")
CONNECTORS = ("master_link", "quad_set", "shackle", "hook", "swivel")
# Task 0602 (slings round a part W1, study 0504): a flat web sling (EN 1492-1) and the end "Round a part", worked out by
# ``core/lifting_wrap.py``. Task 0604b: the gear window offers both (canvas, pictures, strip) – they are kinds like
# every other one now.
WEB_SLING = "web_sling"
ROUND_PART = "round_part"
LEGS = ("chain", "wire", "round_sling", WEB_SLING)
HEAVE_UNIT = "heave_unit"           # task 0858g: the passive heave unit (``core/gear_swell``), in line under the hook
OTHERS = ("spreader", "hoist", "lift_point", ROUND_PART, "group", HEAVE_UNIT)
KINDS = STARTS + CONNECTORS + LEGS + OTHERS
LATER: tuple = ()                   # kinds known to the format but not offered yet (none since task 0604b)
KNOWN = KINDS + LATER               # every kind this version reads
SLINGS = LEGS                       # every leg kind
END_KINDS = ("lift_point", ROUND_PART)
WRAP_SLINGS = ("round_sling", WEB_SLING, "chain")    # what goes round a part (no wire rope for now)
HITCHES = ("choke", "basket")
# Task 0604b (owner's answers of 11 Dec 1 and 2): what the canvas, the window and the solver refuse, in one wording.
WRAP_UNDER_SPREADER = "Slings round a part from a spreader's hooks come later – hang them from the hook for now."
# ^ task 0655b: no longer said – slings round a part may hang from a spreader's padeyes (W4); kept for older callers
ROUND_PART_IS_END = "Round a part is an end: nothing hangs below it."

TITLES = {
    "crane_hook": "Crane hook", "hoist_hook": "Hoist hook", "fixed_point": "Fixed point",
    "master_link": "Master link", "quad_set": "Quad set", "shackle": "Shackle", "hook": "Hook", "swivel": "Swivel",
    "chain": "Chain leg", "wire": "Wire rope leg", "round_sling": "Round sling", "spreader": "Spreader",
    "hoist": "Hoist", "lift_point": "Lift point", "group": "Group",
    "web_sling": "Web sling", "round_part": "Round a part", "heave_unit": "Passive heave unit",
}
# how many outs a kind may have (None: as many as its item says – a spreader's bottom padeyes, a group's ends)
MAX_OUTS = {"crane_hook": 4, "hoist_hook": 4, "fixed_point": 1, "master_link": 2, "quad_set": 4, "shackle": 1,
            "hook": 1, "swivel": 1, "chain": 1, "wire": 1, "round_sling": 1, "spreader": None, "hoist": 1,
            "lift_point": 0, "group": None, "web_sling": 1, "round_part": 0, "heave_unit": 1}
# how many pieces a kind may hang from (task 0545): a spreader / frame from as many legs as it has top padeyes
MAX_INS = {"spreader": None}
METHODS = ("uniform", "trig")
MAX_BETA = 60.0                 # degrees to the vertical: above it a leg is not rated (both methods)

# Uniform load method (EN 818-4, EN 13414-1, EN 1492-1/-2; LEEA COPSULE 1.A5.4): (largest angle to the vertical,
# mode factor × one leg's WLL) per leg count. 4 legs = 3 legs.
UNIFORM = {1: ((MAX_BETA, 1.0),), 2: ((45.0, 1.4), (60.0, 1.0)), 3: ((45.0, 2.1), (60.0, 1.5)),
           4: ((45.0, 2.1), (60.0, 1.5))}
# Trigonometric method (ASME B30.9 / LEEA): legs that carry on a rigid load.
TRIG_CARRY = {1: 1, 2: 2, 3: 2, 4: 2}

GRADE10 = 1.25                  # grade 10 ≈ 1.25 × grade 8 at the same size (makers: EN 818-4 WLL + 25 %)


def factor(legs: int, beta: float, method: str = "uniform") -> float | None:
    """The rating of ``legs`` legs that meet at one node, as a multiple of ONE leg's WLL, at a largest leg angle
    ``beta`` (degrees to the vertical). None = not rated (above 60°). More than 4 legs count as 4."""
    if method not in METHODS:
        raise ValueError(f"Unknown rating method '{method}': uniform or trig.")
    if beta is None or beta > MAX_BETA + 1e-9:
        return None
    n = max(1, min(int(legs), 4))
    if method == "uniform":
        for top, f in UNIFORM[n]:
            if beta <= top + 1e-9:
                return f
        return None
    return TRIG_CARRY[n] * math.cos(math.radians(max(0.0, beta)))


# ---------------------------------------------------------------------------------------------------------------------
# The graph

class Graph:
    """A set: nodes (dicts, in the order given) and links. ``data()`` gives the JSON form back without loss."""

    def __init__(self, data: dict | None = None):
        d = data if isinstance(data, dict) else {}
        self.extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in ("nodes", "links", "next", "method")}
        self.nodes: list[dict] = [copy.deepcopy(n) for n in (d.get("nodes") or []) if isinstance(n, dict)]
        self.links: list[dict] = [copy.deepcopy(k) for k in (d.get("links") or []) if isinstance(k, dict)]
        self.method = d.get("method", "uniform")
        nums = [_id_number(n.get("id")) for n in self.nodes]
        self.next = max([int(d.get("next", 1)) if isinstance(d.get("next"), int) else 1] + [x + 1 for x in nums if x])
        self.bad_input = [] if isinstance(data, dict) or data is None else ["The set is not a table of nodes and links."]
        self._ver, self._ix = 0, None

    def _index(self):
        """{id: node}, {id: links out}, {id: links in} – made again when the set changed (task 0545: a set of 190
        nodes asked them ~3,000 times per drop, each a pass over every link). Changes through ``add`` / ``link`` /
        ``remove`` count; so does any change of the lists' length or a new list (``touch()`` after a ``from`` / ``to``
        / ``id`` changed in place; a port changed in place needs none: ``outs`` sorts as it reads)."""
        key = (self._ver, id(self.links), len(self.links), id(self.nodes), len(self.nodes))
        if self._ix is None or self._ix[0] != key:
            by, outs, ins = {}, {}, {}
            for n in self.nodes:
                by.setdefault(n.get("id"), n)
            for k in self.links:
                outs.setdefault(k.get("from"), []).append(k)
                ins.setdefault(k.get("to"), []).append(k)
            self._ix = (key, by, outs, ins)
        return self._ix

    def touch(self) -> None:
        """Say that a node's id or a link's ``from`` / ``to`` was changed in place."""
        self._ver += 1

    # -- reading -------------------------------------------------------------------------------------------------------
    def node(self, nid: str) -> dict | None:
        return self._index()[1].get(nid)

    def outs(self, nid: str) -> list[dict]:
        """The links leaving a node, by port (links without a port after those with one, in their order)."""
        return sorted(self._index()[2].get(nid, ()),
                      key=lambda k: (k.get("port") is None, k.get("port") if isinstance(k.get("port"), int) else 0))

    def ins(self, nid: str) -> list[dict]:
        return list(self._index()[3].get(nid, ()))

    def children(self, nid: str) -> list[str]:
        return [k["to"] for k in self.outs(nid)]

    def parent(self, nid: str) -> str | None:
        i = self.ins(nid)
        return i[0]["from"] if i else None

    def starts(self) -> list[dict]:
        return [n for n in self.nodes if n.get("kind") in STARTS]

    def ends(self) -> list[dict]:
        """The set's ends: lift points and (task 0602) ends round a part."""
        return [n for n in self.nodes if n.get("kind") in END_KINDS]

    def kind(self, nid: str) -> str:
        n = self.node(nid)
        return n.get("kind", "") if n else ""

    def title(self, nid: str) -> str:
        """'shackle A', 'chain leg B', 'master link' – how a sentence names a node."""
        n = self.node(nid) or {}
        word = TITLES.get(n.get("kind", ""), n.get("kind", "item")).lower()
        name = n.get("name") or _end_name(self, nid)
        return f"{word} {name}".strip() if name else word

    # -- writing -------------------------------------------------------------------------------------------------------
    def new_id(self) -> str:
        nid = f"n{self.next}"
        self.next += 1
        while self.node(nid) is not None:
            nid = f"n{self.next}"
            self.next += 1
        return nid

    def add(self, kind: str, **numbers) -> str:
        """Add a node; returns its new id (never one used before in this set)."""
        nid = self.new_id()
        self.nodes.append({"id": nid, "kind": kind, **numbers})
        self._ver += 1
        return nid

    def link(self, a: str, b: str, port: int | None = None) -> None:
        k = {"from": a, "to": b}
        if port is not None:
            k["port"] = int(port)
        self.links.append(k)
        self._ver += 1

    def remove(self, nid: str) -> None:
        """Take a node and its links out (its id is not used again)."""
        self.nodes = [n for n in self.nodes if n.get("id") != nid]
        self.links = [k for k in self.links if nid not in (k.get("from"), k.get("to"))]
        self._ver += 1

    def data(self) -> dict:
        d = copy.deepcopy(self.extra)
        d.update({"nodes": copy.deepcopy(self.nodes), "links": copy.deepcopy(self.links), "next": self.next,
                  "method": self.method})
        return d

    def to_json(self) -> str:
        return json.dumps(self.data(), ensure_ascii=False, allow_nan=False)

    @classmethod
    def from_json(cls, text: str) -> "Graph":
        def no_const(name):
            raise ValueError(f"{name} is not a number")
        return cls(json.loads(text, parse_constant=no_const))


def _id_number(nid) -> int | None:
    if isinstance(nid, str) and nid[:1] == "n" and nid[1:].isdigit():
        return int(nid[1:])
    return None


def _end_name(g: Graph, nid: str) -> str:
    """The letter of the end a node leads to (a leg's or a shackle's), when it leads to exactly one."""
    seen, cur = set(), nid
    while cur and cur not in seen:
        seen.add(cur)
        n = g.node(cur)
        if n is None:
            return ""
        if n.get("kind") in END_KINDS:
            return n.get("name", "")
        ch = g.children(cur)
        if len(ch) != 1:
            return ""
        cur = ch[0]
    return ""


def as_graph(x) -> Graph:
    return x if isinstance(x, Graph) else Graph(x)


# ---------------------------------------------------------------------------------------------------------------------
# Problems

NEWER = "Made with a newer Fresing Render – update the app"


def problems(graph, points: int | None = None, solving: bool = True, groups=None, lookup=None) -> list[str]:
    """Everything that keeps a set from being used, in plain sentences (empty: fine).

    ``points``: the number of picked lift points – the set's ends must be as many. ``solving``: also what this
    version's solver cannot do yet (two starts). ``groups``: a function ref -> graph data for group nodes (default:
    none known – a group must then carry its own ``graph``)."""
    g = as_graph(graph)
    out = list(g.bad_input)
    ids = [n.get("id") for n in g.nodes]
    seen = set()
    for n in g.nodes:
        nid = n.get("id")
        if not isinstance(nid, str) or not nid:
            out.append("A node has no id.")
            continue
        if nid in seen:
            out.append(f"Two nodes share the id '{nid}': every node needs its own.")
        seen.add(nid)
        k = n.get("kind")
        if k not in KNOWN:
            out.append(f"{NEWER}: the kind '{k}' of node '{nid}' is not known here.")
        pos = n.get("pos")
        if pos is not None and not (isinstance(pos, list) and len(pos) == 2 and all(_num(v) for v in pos)):
            out.append(f"Node '{nid}': its place on the canvas must be [x, y].")
    if g.method not in METHODS:
        out.append(f"Unknown rating method '{g.method}': uniform or trig.")
    if not g.nodes:
        return out + ["The set is empty: start with a crane hook, a hoist's hook or a fixed point."]
    for k in g.links:
        a, b = k.get("from"), k.get("to")
        if a not in ids or b not in ids:
            out.append(f"A link from '{a}' to '{b}' names a node that is not in the set.")
        elif a == b:
            out.append(f"'{g.title(a)}' is linked to itself.")
        p = k.get("port")
        if p is not None and (not isinstance(p, int) or isinstance(p, bool) or p < 0):
            out.append(f"The link from '{a}' to '{b}': its port must be a whole number 0 or more.")
        p = k.get("in")
        if p is not None and (not isinstance(p, int) or isinstance(p, bool) or p < 0):
            out.append(f"The link from '{a}' to '{b}': its top padeye ('in') must be a whole number 0 or more.")
    if out:
        return out
    starts = g.starts()
    if not starts:
        out.append("The set has no start: add a crane hook, a hoist's hook or a fixed point at the top.")
    elif len(starts) > 1 and solving:
        out.append(f"{len(starts)} starts (" + ", ".join(g.title(s['id']) for s in starts)
                   + "): two hoists or cranes on one load. Set it up with Multi-crane lift… (8 Lifting plan > Rigging).")
    # loops (a way round back to a node)
    loop = _loop(g)
    if loop:
        out.append("The set goes round in a loop (" + " → ".join(g.title(x) for x in loop)
                   + "): gear hangs from the start down to the load.")
        return out
    for n in g.nodes:
        nid, k = n["id"], n.get("kind")
        ins, outs = g.ins(nid), g.outs(nid)
        if k in STARTS and ins:
            out.append(f"The {g.title(nid)} is a start: nothing hangs above it.")
        if len(ins) > 1 and k in SLINGS_ACROSS:
            out += _sling_across_problems(g, n, ins)
        elif len(ins) > 1 and k not in MAX_INS:
            out.append(f"Two ways meet again at the {g.title(nid)} (from " + " and ".join(g.title(x['from'])
                       for x in ins) + "): a set that splits and joins again is not solved yet.")
        elif len(ins) > 1:
            out += _hung_by_several(g, n, ins)
        cap = _max_outs(g, n, groups, lookup)
        if k == ROUND_PART:
            out += _round_part_problems(g, n, ins, outs, solving)
        elif cap is not None and len(outs) > cap:
            out.append(f"The {g.title(nid)} takes {cap} {'link' if cap == 1 else 'links'} below it, not {len(outs)}."
                       + (" A set with 3 or 4 legs needs a quad set." if k == "master_link" else ""))
        ports = [x.get("port") for x in outs if x.get("port") is not None]
        if len(ports) != len(set(ports)):
            out.append(f"Two links use the same port of the {g.title(nid)}.")
        if cap is not None and any(p >= max(cap, 1) for p in ports):
            out.append(f"The {g.title(nid)} has ports 0 to {max(cap, 1) - 1}.")
        if k in SLINGS:
            for x in outs:
                if g.kind(x["to"]) in SLINGS:
                    out.append(f"The {g.title(nid)} runs straight into the {g.title(x['to'])}: put a connector "
                               "(a master link, a shackle or a hook) between two legs.")
        if not outs and k not in END_KINDS and k in KNOWN:
            out.append(f"The {g.title(nid)} ends in the air: give it an end – a lift point on the load.")
        if k == "group":
            ref_ok = _group_data(n, groups)
            if ref_ok is None:
                out.append(f"The group '{n.get('name') or n.get('ref') or nid}' cannot be found: load its saved set "
                           "again, or take it out.")
            else:
                inner = problems(ref_ok, None, solving=True, groups=groups)
                if inner:
                    out.append(f"In the group '{n.get('name') or nid}': " + inner[0])
                if len(Graph(ref_ok).starts()) != 1:
                    out.append(f"The group '{n.get('name') or nid}' needs exactly one start.")
    # every node can be reached from a start
    reach = set()
    todo = [s["id"] for s in starts]
    while todo:
        x = todo.pop()
        if x in reach:
            continue
        reach.add(x)
        todo += g.children(x)
    lost = [n["id"] for n in g.nodes if n["id"] not in reach]
    if starts and lost:
        out.append("No way up to the start from " + ", ".join(f"the {g.title(x)}" for x in lost)
                   + ": link it to the gear above it, or take it out.")
    out += _unit_problems(g)
    if solving:
        try:
            out += wrap_refusals(g, groups, lookup)
        except Exception:  # noqa: BLE001 – a group that cannot be opened is said above
            pass
    if solving and not out:                  # each item's own numbers (a size not in the table, a leg shortened away)
        for n in flatten(g, groups).nodes:
            if n.get("kind") in STARTS + END_KINDS + ("group",):
                continue
            if n.get("kind") == HEAVE_UNIT:
                from . import gear_swell
                out += [f"The passive heave unit: {p}." for p in gear_swell.unit_of(n, lookup).problems]
            nm = numbers(n, lookup)
            out += [f"The {g.title(n['id']) if g.node(n['id']) else TITLES.get(n.get('kind'), n.get('kind'))}: "
                    + (p[p.index(': ') + 2:] if ': ' in p else p) for p in nm.problems]
    if points is not None and not out:
        e = len([x for x in ends_of(g, groups) if x.get("kind") == "lift_point"])
        if e != points:
            out.append(f"The set has {e} {'end' if e == 1 else 'ends'} for {points} picked "
                       f"{'point' if points == 1 else 'points'}: pick which {e} {'point' if e == 1 else 'points'} it "
                       "goes on." if e < points else
                       f"The set has {e} ends for {points} picked {'point' if points == 1 else 'points'}: pick "
                       f"{e} points, or take {e - points} {'leg' if e - points == 1 else 'legs'} off.")
    return out


def wrap_refusals(graph, groups=None, lookup=None) -> list[str]:
    """What a set with ends round a part cannot do yet, in the same words on the canvas (``gear_layout.decide``), in the
    window and here (``problems`` with ``solving``). Task 0655b: ends round a part may hang from a spreader's padeyes –
    only what W4 does not hang is refused (``core/lifting_wrap.spreader_plan``'s words: two spreaders, some ends under
    it and some not). Task 0656a: lift points beside them are fine and count in those two rules. Task 0655c:
    ``lookup`` reads a spreader kept in the project (0607), else the library's."""
    g = flatten(graph, groups)
    kinds = {n.get("kind") for n in g.nodes}
    out = []
    if ROUND_PART in kinds and "spreader" in kinds:
        from . import lifting_wrap as LW                # imports this module: here, not at the top
        try:
            LW.spreader_plan(g, lookup=lookup)
        except LW.WrapError as exc:
            out.append(str(exc))
        except Exception:  # noqa: BLE001 – a spreader the library cannot give: its own problem is said elsewhere
            pass
    return out


UNIT_PLACE = ("The passive heave unit hangs right under the hook: move it up, above the slings and the spreader.")
UNIT_ONE = "One passive heave unit in a set."


def _unit_problems(g: Graph) -> list:
    """Task 0858g: the unit hangs between the hook and the load – only hooks, links, shackles above it, one a set."""
    units = [n["id"] for n in g.nodes if n.get("kind") == HEAVE_UNIT]
    out = [UNIT_ONE] if len(units) > 1 else []
    if any(g.kind(x) in SLINGS + ("spreader",) for u in units for x in path_up(g, u)[1:]):
        out.append(UNIT_PLACE)
    return out


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _loop(g: Graph) -> list | None:
    """A directed cycle as a list of ids (first repeated at the end), or None."""
    colour = {}
    for s in [n["id"] for n in g.nodes]:
        if s in colour:
            continue
        stack = [(s, iter(g.children(s)))]
        path = [s]
        colour[s] = 1
        while stack:
            nid, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                colour[nid] = 2
                stack.pop()
                path.pop()
                continue
            c = colour.get(nxt, 0)
            if c == 1:
                return path[path.index(nxt):] + [nxt]
            if c == 0:
                colour[nxt] = 1
                stack.append((nxt, iter(g.children(nxt))))
                path.append(nxt)
    return None


def _group_data(node: dict, groups=None) -> dict | None:
    if isinstance(node.get("graph"), dict):
        return node["graph"]
    ref = node.get("ref")
    if ref and groups is not None:
        d = groups(ref)
        if isinstance(d, dict):
            return d.get("rigging", {}).get("graph", d) if "rigging" in d else d
    return None


def position_row(node: dict, d) -> dict | None:
    """Task 0607: the row of the position a spreader node names (``position``: 0 = the first) in its item's data
    (``rigging.positions``, format 1.1), or None – no key, an item without positions, or a position it does not have
    (the item's own ``rigging.position`` then counts, as an older app reads it)."""
    at = node.get("position")
    if not isinstance(at, int) or isinstance(at, bool) or not isinstance(d, dict):
        return None
    rows = (d.get("rigging") or {}).get("positions")
    if isinstance(rows, list) and 0 <= at < len(rows) and isinstance(rows[at], dict):
        return rows[at]
    return None


def spreader_bottom(node: dict, lookup=None) -> list:
    """A spreader node's bottom padeyes [x, y, z] (m, its own frame): its own, else its library item's (task 0607: the
    position the node names, else the item's position in use)."""
    b = node.get("bottom")
    if isinstance(b, list) and b:
        return b
    if node.get("ref"):
        d = (lookup or default_lookup)(node["ref"])
        if isinstance(d, dict):
            row = position_row(node, d)
            if row is not None and isinstance(row.get("bottom"), list) and row["bottom"]:
                return list(row["bottom"])
            return list((d.get("rigging") or {}).get("bottom") or [])
    return []


def spreader_top(node: dict, lookup=None) -> list:
    """A spreader node's top padeyes [x, y, z] (m, its own frame): its own, else its library item's (may be empty)."""
    t = node.get("top")
    if isinstance(t, list) and t:
        return t
    if node.get("ref"):
        try:
            d = (lookup or default_lookup)(node["ref"])
        except Exception:  # noqa: BLE001 – a library not found: no top padeyes known
            d = None
        if isinstance(d, dict):
            return list((d.get("rigging") or {}).get("top") or [])
    return []


def max_ins(node: dict, lookup=None) -> int:
    """How many pieces a node may hang from (task 0545): 1, or a spreader's top padeyes (2 when it names none)."""
    if node.get("kind") not in MAX_INS:
        return 1
    return max(2, len(spreader_top(node, lookup)))


ACROSS_FACTOR = 1.4                              # a basket across two padeyes until its hang gives its angles: the legs up
                                                 # to 45° (EN 1492), not the parallel legs' 2.0 (task 0655e)
SLINGS_ACROSS = ("round_sling", WEB_SLING)       # what may hang from two padeyes, one end each (task 0655e; no chain)


def sling_ways(g: Graph, nid: str) -> list[tuple]:
    """Task 0655e: the ways up from a sling to the spreader above it, one per link in (by ``in``): [(spreader id,
    bottom padeye, [the connectors between, the one next to the sling first])]. A way that meets no spreader gives
    (None, 0, [connectors])."""
    out = []
    for k in ins_in_order(g, nid):
        between, seen = [], {nid}
        a, port = k["from"], k.get("port")
        while a is not None and a not in seen and g.kind(a) in CONNECTORS:
            seen.add(a)
            between.append(a)
            up = g.ins(a)
            a, port = (up[0]["from"], up[0].get("port")) if up else (None, None)
        out.append((a, int(port or 0), between) if a is not None and g.kind(a) == "spreader" else (None, 0, between))
    return out


def across(g: Graph, nid: str) -> bool:
    """True when the sling ``nid`` – or the sling right above the end ``nid`` – hangs from two padeyes (task 0655e)."""
    if g.kind(nid) == ROUND_PART:
        nid = g.parent(nid) or ""
    return g.kind(nid) in SLINGS_ACROSS and len(g.ins(nid)) > 1


def _sling_across_problems(g: Graph, n: dict, ins: list) -> list[str]:
    """A sling with both its ends up (task 0655e): a basket round a part, two different bottom padeyes of ONE spreader,
    each link naming its end of the sling."""
    nid = n["id"]
    who = g.title(nid)
    kids_ = [g.node(c) or {} for c in g.children(nid)]
    if len(ins) > 2:
        return [f"The {who} has two ends: it hangs from two padeyes at most, not {len(ins)}."]
    if any(c.get("kind") != ROUND_PART or c.get("hitch", "choke") != "basket" for c in kids_) or not kids_:
        return [f"Two ways meet again at the {who} (from " + " and ".join(g.title(x['from']) for x in ins)
                + "): only a basket round a part hangs from two padeyes, one end of the sling on each."]
    ways = sling_ways(g, nid)
    if any(w[0] is None for w in ways) or ways[0][0] != ways[1][0]:
        return [f"The {who} hangs from two pieces: both its ends go up to bottom padeyes of one spreader."]
    many = next((c for w in ways for c in w[2] if len(g.outs(c)) > 1), None)
    if many is not None:
        return [f"The {g.title(many)} holds one end of the {who} and something else: give that end a padeye of its own."]
    if ways[0][1] == ways[1][1]:
        return [f"Both ends of the {who} are on the same padeye of the {g.title(ways[0][0])}: put them on two."]
    if sorted(str(x.get("in")) for x in ins) != ["0", "1"]:
        return [f"The {who} hangs from two padeyes: say which end of the sling is on each ('in' 0 and 1)."]
    return []


def _hung_by_several(g: Graph, n: dict, ins: list) -> list[str]:
    """A frame hung by two or more (task 0545): legs only, no more than its top padeyes, each on its own one."""
    out = []
    nid = n["id"]
    cap = max_ins(n)
    if len(ins) > cap:
        out.append(f"The {g.title(nid)} has {cap} top padeyes: it hangs from {cap} legs at most, not {len(ins)}.")
    bad = [x["from"] for x in ins if g.kind(x["from"]) not in SLINGS]
    if bad:
        out.append(f"The {g.title(nid)} hangs from {len(ins)} pieces: each must be a leg (a chain, a wire rope or a "
                   f"round or web sling), not the {g.title(bad[0])}.")
    ports = [x.get("in") for x in ins]
    if any(p is None for p in ports):
        out.append(f"The {g.title(nid)} hangs from {len(ins)} legs: say which top padeye each one is on.")
    elif len(set(ports)) != len(ports):
        out.append(f"Two legs hang on the same top padeye of the {g.title(nid)}.")
    elif any(p >= cap for p in ports):
        out.append(f"The {g.title(nid)} has top padeyes 0 to {cap - 1}.")
    return out


def ins_in_order(g: Graph, nid: str) -> list[dict]:
    """The links a node hangs from, by top padeye (``in``; links without one after, in their order)."""
    return sorted(g.ins(nid), key=lambda k: (not isinstance(k.get("in"), int), k.get("in")
                                             if isinstance(k.get("in"), int) else 0))


def _round_part_problems(g: Graph, n: dict, ins: list, outs: list, solving: bool) -> list[str]:
    """An end round a part (task 0602): a sling right above it, nothing below it, its choices readable."""
    out = []
    nid = n["id"]
    who = g.title(nid)
    Who = who[:1].upper() + who[1:]
    if outs:
        out.append(f"{Who} is an end: nothing hangs below it.")
    up = [x["from"] for x in ins]
    if up:
        kind = g.kind(up[0])
        if kind == "wire":
            out.append(f"{Who}: a wire rope sling round a part is not offered yet – use a round sling, a web sling "
                       "or a chain.")
        elif kind not in WRAP_SLINGS:
            out.append(f"Put a sling above {who}: a sling goes round the part, a {TITLES.get(kind, kind).lower()} "
                       "does not.")
    hitch = n.get("hitch", "choke")
    if hitch not in HITCHES:
        out.append(f"{Who}: its hitch must be choke or basket, not '{hitch}'.")
    elif hitch == "basket" and up and g.kind(up[0]) == "chain":
        out.append("A chain sling is not used in a basket here: choke it, or use a round or web sling.")
    w = n.get("wraps", 1)
    if w not in (1, 2) or isinstance(w, bool):
        out.append(f"{Who}: a sling goes round a part once or twice (double wrap).")
    for key in ("turn", "choke_at"):
        v = n.get(key)
        if v is not None and not _num(v):
            out.append(f"{Who}: its {'turn' if key == 'turn' else 'choke place'} must be a number of degrees.")
    if "pads" in n and not isinstance(n["pads"], bool):
        out.append(f"{Who}: 'pads' is yes or no.")
    spot = n.get("spot")
    if spot is not None and not (isinstance(spot, list) and len(spot) == 3 and all(_num(v) for v in spot)):
        out.append(f"{Who}: its spot must be [x, y, z] in metres.")
    if solving and (not n.get("part") or spot is None):
        out.append(f"{Who}: pick the spot on the part.")
    return out


def _max_outs(g: Graph, n: dict, groups=None, lookup=None) -> int | None:
    k = n.get("kind")
    cap = MAX_OUTS.get(k)
    if k == "spreader":
        b = spreader_bottom(n, lookup)
        return len(b) if b else None
    if k == "group":
        d = _group_data(n, groups)
        return len(Graph(d).ends()) if d else None
    return cap


# ---------------------------------------------------------------------------------------------------------------------
# Flattening groups, ends, paths

def flatten(graph, groups=None) -> Graph:
    """The set with every group node replaced by its own nodes (ids ``<group id>/<inner id>``): the group's start goes,
    its first gear hangs where the group hung, and its ends (lift points) become the group's outs, by port in the order
    of the inner set's ends."""
    g = as_graph(graph)
    out = Graph(g.data())
    for _ in range(16):                                   # groups in groups, a few deep
        grp = next((n for n in out.nodes if n.get("kind") == "group"), None)
        if grp is None:
            break
        inner = Graph(_group_data(grp, groups) or {})
        gid = grp["id"]
        pre = lambda x: f"{gid}/{x}"                      # noqa: E731
        start = inner.starts()[0]["id"] if inner.starts() else None
        top_children = inner.children(start) if start else []
        ends = [e["id"] for e in inner.ends()]
        above = out.ins(gid)
        below = out.outs(gid)
        out.nodes = [n for n in out.nodes if n.get("id") != gid]
        out.links = [k for k in out.links if gid not in (k.get("from"), k.get("to"))]
        for n in inner.nodes:
            if n["id"] == start or n["id"] in ends:
                continue
            m = copy.deepcopy(n)
            m["id"] = pre(n["id"])
            m["group"] = gid
            out.nodes.append(m)
        end_parent = {}
        for k in inner.links:
            a, b = k["from"], k["to"]
            if b in ends:
                end_parent[b] = (a, k.get("port"))
                continue
            if a == start:
                for up in above:
                    out.links.append({**({"port": up["port"]} if "port" in up else {}),
                                      **({"in": k["in"]} if "in" in k else {}), "from": up["from"], "to": pre(b)})
                continue
            out.links.append({**{x: v for x, v in k.items() if x not in ("from", "to")}, "from": pre(a),
                              "to": pre(b)})
        for k in below:
            port = k.get("port")
            idx = port if isinstance(port, int) else below.index(k)
            if idx < len(ends) and ends[idx] in end_parent:
                a, p = end_parent[ends[idx]]
                way_in = {"in": k["in"]} if "in" in k else {}      # which end of a sling / top padeye hangs there
                if a == start:                            # an end straight under the group's start
                    for up in above:
                        out.links.append({**way_in, "from": up["from"], "to": k["to"]})
                    continue
                out.links.append({**({"port": p} if p is not None else {}), **way_in, "from": pre(a), "to": k["to"]})
        _ = top_children
    return out


def ends_of(graph, groups=None) -> list[dict]:
    """The lift-point nodes of a set (groups opened), in the order of the paths from the start."""
    g = flatten(graph, groups)
    starts = g.starts()
    order = []
    todo = [s["id"] for s in starts][::-1]
    seen = set()
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        if g.kind(x) in END_KINDS:
            order.append(g.node(x))
        todo += g.children(x)[::-1]
    return order + [e for e in g.ends() if e not in order]


def path_up(g: Graph, nid: str) -> list[str]:
    """The ids from a node up to its start (the node first)."""
    out, seen = [], set()
    cur = nid
    while cur and cur not in seen:
        seen.add(cur)
        out.append(cur)
        cur = g.parent(cur)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Numbers of a node (inline, or a library item's)

def _gear():
    from . import lifting_gear as LG
    return LG


def _own_wll(x) -> bool:
    from . import lifting_library as LL
    return LL._own_num(x) and float(x) > 0


def chain_lookup(*lookups):
    """Task 0607: one lookup from several – the first that knows a ref answers (the app: the project's own copies →
    the user's library → the built-ins and the catalogue). A lookup that fails is passed over."""
    found = [f for f in lookups if f is not None]

    def look(ref):
        for f in found:
            try:
                d = f(ref)
            except Exception:  # noqa: BLE001 – a library that cannot be read: the next one
                d = None
            if d is not None:
                return d
        return None
    return look


def default_lookup(ref: str):
    """A library item's data by its path ("builtin:<class>"): the built-ins and the catalogue of task 0479."""
    LG = _gear()
    for it in LG.catalogue():
        if ref in (it.path, it.folder):
            return it.data
    return None


@dataclass
class Numbers:
    """A node's numbers, SI: WLL and masses in kg, lengths in m."""
    wll: float | None = None
    mass: float = 0.0
    weighed: bool = True          # task 0833a: False = the item says no mass of its own (``mass`` is then 0)
    length: float = 0.0           # legs: the length that carries (shortened by whole links)
    nominal: float = 0.0          # legs: the length as made
    mass_per_m: float = 0.0
    diameter: float = 0.0         # m
    grade: int = 0
    pitch: float = 0.0            # m, a chain's link pitch (3 d)
    wll2: float = 0.0             # kg marked on a sling of 2 such legs up to 45° (task 0657e; 0 = not said)
    wll4: float = 0.0             # … of 3 or 4 legs
    problems: list = field(default_factory=list)


def numbers(node: dict, lookup=None) -> Numbers:
    """The numbers of one node: its library item's (``ref``), then its own inline numbers over them."""
    LG = _gear()
    lookup = lookup or default_lookup
    k = node.get("kind", "")
    base = {}
    if node.get("ref") and k != "group":
        d = lookup(node["ref"])
        if d is None:
            return Numbers(problems=[f"'{node['ref']}' is not in the library: pick the item again."])
        from . import lifting_library as LL
        try:
            base = _item_numbers(d)
        except LL.LibraryError as e:
            return Numbers(problems=[str(e)])
        row = position_row(node, d) if k == "spreader" else None
        if row is not None and _own_wll(row.get("wll")):        # task 0607: the WLL of the position in use
            from . import lifting
            base["wll"] = float(row["wll"]) * lifting.MASS_UNITS[LL.units_of(d)[0]] / 1000.0
    d = {**base, **{x: node[x] for x in node if x not in ("id", "kind", "ref", "pos", "name", "group")}}
    out = Numbers()
    try:
        if k in SLINGS:
            _leg_numbers(k, d, out, LG)
            # A saved leg keeps its geometry and mass, even when its table cannot certify a WLL.
            check = getattr(lookup, "stamp_conflict", None)
            if node.get("std") and check:
                why = check(node["std"])
                if why:
                    out.wll, out.wll2, out.wll4 = None, 0.0, 0.0
                    out.problems.append(why)
        else:
            if d.get("wll") is not None:
                out.wll = float(d["wll"]) * 1000.0
            out.mass = float(d.get("mass") or 0.0)
            out.weighed = out.mass > 0.0
    except (TypeError, ValueError) as e:
        out.problems.append(f"{TITLES.get(k, k)}: {e}")
    return out


def _item_numbers(d: dict) -> dict:
    """A library file's data as inline numbers (t, kg, m, mm)."""
    from . import lifting
    from . import lifting_library as LL
    fm = lifting.MASS_UNITS[LL.units_of(d)[0]]
    out = dict(d.get("rigging") or {})
    w = d.get("wll")
    if isinstance(w, dict):
        w = w.get("straight", next(iter(w.values()), None))
    if w is not None:
        out["wll"] = w * fm / 1000.0
    m = d.get("mass", 0.0)
    m = sum(m.values()) if isinstance(m, dict) else m
    out["mass"] = float(m) * fm
    return out


def _leg_numbers(k: str, d: dict, out: Numbers, LG) -> None:
    if k == "chain":
        dia = float(d.get("diameter", 10))
        grade = int(d.get("grade", 8))
        if grade not in (8, 10):
            raise ValueError("chain grade 8 or 10")
        row = next((r for r in (LG.CHAIN10 if grade == 10 else LG.CHAIN_LEGS) if abs(r[0] - dia) < 1e-6), None)
        if d.get("wll") is not None:
            w = float(d["wll"])
        elif row is None:
            raise ValueError(f"no grade {grade} chain of {ut.size(dia / 1000.0, "g")} in the table: give its WLL")
        else:
            w = row[1]
        kgm = row[2] if row else 0.0
        out.wll = w * 1000.0
        out.diameter = dia / 1000.0
        out.grade = grade
        out.pitch = 3.0 * dia / 1000.0               # EN 818-2 short-link chain: inside length 3 d
        out.mass_per_m = float(d.get("mass_per_m", kgm))
    elif k == "wire":
        dia = float(d.get("diameter", 16))
        row = next((r for r in LG.WIRE if abs(r[0] - dia) < 1e-6), None)
        if d.get("wll") is None and row is None:
            raise ValueError(f"no wire rope of {ut.size(dia / 1000.0, "g")} in the table: give its WLL")
        out.wll = float(d.get("wll", row[1] if row else 0.0)) * 1000.0
        out.diameter = dia / 1000.0
        out.mass_per_m = float(d.get("mass_per_m", row[2] if row else 1.0))
    elif k == WEB_SLING:                             # task 0602: a flat web sling (EN 1492-1)
        w = float(d.get("wll", 2.0))
        out.wll = w * 1000.0
        out.mass_per_m = float(d.get("mass_per_m", round(0.35 * w, 3)))
        out.diameter = 0.0
    else:                                            # round sling
        w = float(d.get("wll", 2.0))
        out.wll = w * 1000.0
        out.mass_per_m = float(d.get("mass_per_m", round(0.12 + 0.14 * w, 3)))
        out.diameter = float(d.get("diameter", 28 + 6 * w)) / 1000.0
    if k in ("chain", "wire"):                       # task 0657e: what a company's table marks on 2 and on 3 or 4 legs
        out.wll2, out.wll4 = (max(0.0, float(d.get(x) or 0.0)) * 1000.0 for x in ("wll2", "wll4"))
    L = float(d.get("length", LG.DEFAULT_LENGTH))
    if not L > 0:
        raise ValueError("the leg's length must be above 0")
    out.nominal = L
    k_links = int(d.get("shorten_links", 0))
    if k_links and k != "chain":
        raise ValueError("only a chain leg is shortened by whole links")
    if k_links < 0:
        raise ValueError("shortened by 0 links or more")
    out.length = L - k_links * out.pitch
    if not out.length > 0:
        raise ValueError(f"shortened by {k_links} links the leg has no length left")
    out.mass = L * out.mass_per_m


def mass(graph, lookup=None, groups=None) -> float:
    """The set's own mass (kg): every item and every leg's length."""
    g = flatten(graph, groups)
    return sum(numbers(n, lookup).mass for n in g.nodes if n.get("kind") not in STARTS + END_KINDS)


# ---------------------------------------------------------------------------------------------------------------------
# Ratings

@dataclass
class Row:
    node: str
    title: str
    need: float | None            # kg it must carry when the set carries its rating
    wll: float | None             # kg (after a derating, e.g. a shackle's side angle)
    use: float | None             # need / wll at the rating; with a load: at that load
    share: float = 1.0            # the part of the set's load through this node (equal shares)
    note: str = ""


@dataclass
class Rating:
    rating: float | None          # kg: what the set may lift at these angles (None: not rated)
    method: str
    weakest: str | None           # node id
    words: str                    # plain sentence: how it was worked out
    rows: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    groups: list = field(default_factory=list)   # (parent id, [leg ids], beta, factor, smallest leg WLL kg)
    limit: str = ""               # task 0689: what limits it when that is a group of alike legs ("the 4 chain legs")
    not_checked: list = field(default_factory=list)     # task 0833a: what the rating could not count, in plain words
    own: float = 0.0              # kg: the heavy pieces of the set (spreaders, hoists) counted for what hangs above them

    def row(self, nid: str) -> Row | None:
        return next((r for r in self.rows if r.node == nid), None)


def _most(A, b) -> list | None:
    """The largest each unknown can be in A·x = b, x ≥ 0, over every set of at most three of them that holds by itself."""
    import itertools

    import numpy as np
    n = A.shape[1]
    best = [None] * n
    for k in (1, 2, 3):
        for idx in itertools.combinations(range(n), k):
            M = A[:, list(idx)]
            if np.linalg.matrix_rank(M, tol=1e-6) < k:
                continue
            x = np.linalg.lstsq(M, b, rcond=None)[0]
            if float(np.abs(M @ x - b).max()) > 5e-3 or float(x.min()) < -1e-9:
                continue
            for i, v in zip(idx, x):
                best[i] = max(best[i] or 0.0, float(v))
    return None if all(v is None for v in best) else [v or 0.0 for v in best]


def _even(A, b) -> list | None:
    """The most even x ≥ 0 with A·x = b (least squares; what would push goes slack); ``_most`` when none is found."""
    import numpy as np
    on = list(range(A.shape[1]))
    while on:
        x = np.linalg.lstsq(A[:, on], b, rcond=None)[0]
        if float(np.abs(A[:, on] @ x - b).max()) > 5e-3:
            break
        if float(x.min()) >= -1e-9:
            out = [0.0] * A.shape[1]
            for i, v in zip(on, x):
                out[i] = max(0.0, float(v))
            return out
        on.pop(int(np.argmin(x)))
    return _most(A, b)


def most_shares(points, centre, even: bool = False) -> list | None:
    """Statics of a rigid load on 3 or more upright legs – the drops of a spreader (task 0833a): the largest share of the
    load each can have to carry, whichever hang slack: every set of at most three that holds the load about ``centre``
    (x, y of the CoG). Four with the CoG in the middle: 0.5 each ("two legs carry"); with the CoG beside it more.
    ``even``: equalisers fitted, as even as the CoG allows. None: the centre lies outside the points."""
    import numpy as np
    P = np.asarray(points, float)[:, :2] - np.asarray(centre, float)[:2]
    A = np.vstack([np.ones(len(P)), P.T / max(1e-9, float(np.abs(P).max()))])
    return (_even if even else _most)(A, np.array([1.0, 0.0, 0.0]))


def most_pulls(ups, even: bool = False) -> list | None:
    """The same for legs to one hook: the largest pull of each leg per unit of the weight, from the balance of the forces
    that meet at the hook. ``ups``: each leg's direction, from its bottom to the hook."""
    import numpy as np
    U = np.asarray(ups, float)
    A = (U / np.linalg.norm(U, axis=1)[:, None]).T
    return (_even if even else _most)(A, np.array([0.0, 0.0, 1.0]))


def leg_groups(g: Graph) -> list[tuple[str, list[str]]]:
    """Legs that hang from the same node: (that node, [the legs]) – each such group is rated as one sling."""
    out = []
    for n in g.nodes:
        legs = [c for c in g.children(n["id"]) if g.kind(c) in SLINGS]
        if any(len(g.ins(c)) > 1 for c in legs):        # a basket across two padeyes: one sling of the spreader
            legs = [c for c in legs if len(g.ins(c)) < 2]
        if n.get("kind") == "spreader":
            legs = list(dict.fromkeys(legs + [c for c in _across_below(g, n["id"])]))
        if legs:
            out.append((n["id"], legs))
    return out


def _across_below(g: Graph, sid: str) -> list[str]:
    """The slings that hang from two padeyes of the spreader ``sid`` (task 0655e), in the set's order."""
    return [n["id"] for n in g.nodes if n.get("kind") in SLINGS_ACROSS and len(g.ins(n["id"])) > 1
            and any(w[0] == sid for w in sling_ways(g, n["id"]))]


def _drops(g: Graph, sid: str) -> dict:
    """{child of the spreader ``sid``: its part of one drop}: 1, or a half for each of the two padeyes one sling hangs
    from (task 0655e), per link to it – ``_drop_count`` is their number."""
    half = {}
    for x in _across_below(g, sid):
        for w, k in zip(sling_ways(g, x), ins_in_order(g, x)):
            if w[0] == sid:
                half[w[2][-1] if w[2] else k["to"]] = 0.5
    return {c: half.get(c, 1.0) for c in g.children(sid)}


def _drop_count(g: Graph, sid: str) -> float:
    """How many drops the spreader ``sid`` has: per link, as a basket hung straight on two padeyes is one child with two
    halves (task 0816: the sum of ``_drops``' values counted it as half a drop)."""
    part = _drops(g, sid)
    return sum(part[c] for c in g.children(sid))


def _shares(g: Graph) -> dict:
    """The part of the load through each node: a node's load splits equally over its children (the uniform view of
    a set; the hang solver gives the real forces). A basket across two padeyes counts as one drop of its spreader."""
    sh = {}
    for s in g.starts():
        todo = [(s["id"], 1.0 / max(1, len(g.starts())))]
        while todo:
            x, v = todo.pop()
            sh[x] = sh.get(x, 0.0) + v
            ch = g.children(x)
            part = _drops(g, x) if g.kind(x) == "spreader" else {}
            whole = sum(part.get(c, 1.0) for c in ch)
            for c in ch:
                todo.append((c, v * part.get(c, 1.0) / whole))
    return sh


def _way_part(ways: int, method: str, multi: str) -> float:
    """The part of its load one of ``ways`` ways down from a node (not a spreader) is planned for, before the leg's
    angle: 3 or more on a rigid load – two carry; ``equalised`` an equal share, ``dnv`` that × 1.25 (as C3)."""
    if ways < 3:
        return 1.0 / max(1, ways)
    if method == "trig" or multi == "rigid":
        return 0.5
    return (SKEW_DNV if multi == "dnv" else 1.0) / ways


def _planned(g: Graph, method: str, multi: str) -> dict:
    """Task 0812: the part of the load each node is PLANNED for – ``_shares``, but where three or more ways part each
    way (and everything in it) carries what the "3 / 4 legs" rule gives it, not a third or a quarter: from a spreader
    two drops carry. Never below ``_shares``. Where ways meet again (a frame hung by several legs) no more comes
    together than was above them."""
    out: dict = {}
    above: dict = {}                                # node -> the nodes above it
    todo = [n["id"] for n in g.nodes]
    starts = [s["id"] for s in g.starts()]
    while todo:
        ready = [x for x in todo if all(k["from"] in out for k in g.ins(x))]
        if not ready:                               # (a loop: ``problems`` refuses it before)
            break
        for x in ready:
            ups = [k["from"] for k in g.ins(x)]
            above[x] = set().union(*[above[u] | {u} for u in ups]) if ups else set()
            v = 0.0 if ups else 1.0 / max(1, len(starts))
            for u in ups:
                ch = g.children(u)
                if g.kind(u) == "spreader":
                    part = _drops(g, u)
                    n = _drop_count(g, u)
                    v += out[u] * part.get(x, 1.0) * (0.5 if round(n) >= 3 else 1.0 / n)
                else:
                    v += out[u] * _way_part(len(ch), method, multi)
            if len(ups) > 1:
                both = set.intersection(*[above[u] | {u} for u in ups])
                v = min([v] + [out[b] for b in both])
            out[x] = v
        todo = [x for x in todo if x not in out]
    return out


HEAVY = ("spreader", "hoist", HEAVE_UNIT)      # task 0833a: their own mass hangs on everything above them


def _above_shares(g: Graph, nid: str, method: str, multi: str) -> dict:
    """Task 0833a: {node above ``nid``: the part of ``nid``'s own mass it is planned for} – ``_planned`` on the ways that
    lead to it: one leg above a spreader carries all of its mass, each of two half."""
    up = {nid}
    todo = [nid]
    while todo:
        for k in g.ins(todo.pop()):
            if k["from"] not in up:
                up.add(k["from"])
                todo.append(k["from"])
    d = g.data()
    d["nodes"] = [n for n in d["nodes"] if n.get("id") in up]
    d["links"] = [k for k in d["links"] if k.get("from") in up and k.get("to") in up]
    out = _planned(Graph(d), method, multi)
    out.pop(nid, None)
    return out


def _is_piece(g: Graph, nid: str) -> bool:
    """A shackle, hook, swivel, link, hoist – or a spreader with one drop – with one thing above and one below it: the
    pull goes straight through it."""
    return (g.kind(nid) in CONNECTORS + ("hoist", "spreader", HEAVE_UNIT) and len(g.children(nid)) == 1 and len(g.ins(nid)) <= 1)


def _way_leg(g: Graph, nid: str) -> tuple[str | None, list]:
    """Down from ``nid`` through the pieces with one thing below them: (the sling met first, [the pieces above it]) –
    a leg with a shackle, hook, swivel, link or hoist on top. None: no sling before the end or where ways part."""
    x, between = nid, []
    while x not in between and _is_piece(g, x):
        between.append(x)
        x = g.children(x)[0]
    return (x if g.kind(x) in SLINGS and len(g.ins(x)) == 1 else None), between


def _in_line(g: Graph) -> dict:
    """Task 0824: {the top sling of a leg: [the slings below it in the same leg, from above]} – sling, shackle, sling …
    with nothing parting between them. They all carry the leg's pull. Only legs of two slings or more. A ring that parts
    below a sling ends the leg: the legs below that ring are a set of their own."""
    below = {}
    for n in g.nodes:
        if n.get("kind") in SLINGS and len(g.children(n["id"])) == 1:
            x, _between = _way_leg(g, g.children(n["id"])[0])
            if x is not None:
                below[n["id"]] = x
    out = {}
    for top in below:
        if top in below.values():
            continue
        out[top], x = [], top
        while x in below:
            x = below[x]
            out[top].append(x)
    return out


def _shackled_groups(g: Graph) -> list[tuple]:
    """Tasks 0812 and 0816: the nodes two or more ways part at – a spreader: three or more, two drops hang straight and
    each carries half –, with a leg that hangs from it through a shackle (or another piece): [(node, [every leg, in
    order], [legs through a piece], {piece above a leg: that leg})]. Such legs are legs of that node as much as those
    hung straight on it."""
    out = []
    for n in g.nodes:
        ch = g.children(n["id"])
        ways = round(_drop_count(g, n["id"])) if n.get("kind") == "spreader" else len(ch)
        if ways < (3 if n.get("kind") == "spreader" else 2):
            continue
        legs, through, pieces = [], [], {}
        for c in ch:
            leg, between = _way_leg(g, c)
            if leg is None:
                continue
            legs.append(leg)
            if between:
                through.append(leg)
                pieces.update({b: leg for b in between})
        if through:
            out.append((n["id"], legs, through, pieces))
    return out


def two_shackled(graph, groups=None) -> bool:
    """True for a set that was rated wrongly before task 0816: two ways part at a hook or a ring and a leg of them hangs
    through a shackle (or another piece) – or two or more such legs part below another sling or a frame hung by several
    (their shackles lost the angle), or a basket hangs straight on two padeyes beside other drops (counted as half a
    drop). Since task 0824 also: a leg of two slings in line where ways part (the lower one lost the angle), and a basket
    on two padeyes through shackles when its spreader hangs below a sling or by several (they lost the basket's angle). A hang kept
    from then is out of date (``lifting_rig``)."""
    g = flatten(graph, groups)
    for top in _in_line(g):
        p = g.parent(top)
        while p is not None and _is_piece(g, p):
            p = g.parent(p)
        if g.method == "trig" or (p is not None and g.kind(p) != "spreader" and len(g.children(p)) > 1):
            return True
    if any(g.kind(n["id"]) in CONNECTORS and _sling_below(g, n["id"])
           and any(g.kind(x) in SLINGS or len(g.ins(x)) > 1 for x in path_up(g, n["id"])) for n in g.nodes):
        return True
    for n in g.nodes:
        ch = g.children(n["id"])
        if n.get("kind") == "spreader" and len(ch) > 2 and len(set(ch)) < len(ch):
            return True
    for p, _legs, _through, pieces in _shackled_groups(g):
        if any(g.kind(x) == "spreader" for x in pieces):        # one drop: a piece of the leg since task 0824
            return True
        if g.kind(p) != "spreader" and len(g.children(p)) == 2:
            return True
        if any(g.kind(x) in SLINGS or len(g.ins(x)) > 1 for x in [p] + path_up(g, p)):
            return True
    return False


def _sling_below(g: Graph, nid: str) -> str | None:
    """The sling hanging from two padeyes that the connector ``nid`` holds one end of (task 0655e), or None."""
    x, seen = nid, set()
    while x not in seen and g.kind(x) in CONNECTORS:
        seen.add(x)
        ch = g.children(x)
        if len(ch) != 1:
            return None
        x = ch[0]
    return x if g.kind(x) in SLINGS_ACROSS and len(g.ins(x)) > 1 else None


def multi_factor(legs: int, beta: float, mode: str = "rigid") -> float | None:
    """Task 0689 (review 0667 gear #1, the owner's pick 1): 3 or 4 legs at one node on a rigid load, as the plan's C3
    row rates them (``lifting.multi_leg``) – the assembly's marked rating (the uniform load method, 2.1 / 1.5 × one
    leg's WLL) AND the leg force by the project's "3 / 4 legs" rule: ``rigid`` two legs carry (T = (W/2) / cos β), so
    the set lifts at most 2 cos β × one leg; ``equalised`` n cos β; ``dnv`` n cos β / 1.25. The smaller counts: the gear
    window and the gear list are never greener than the sheet's C3 row. None above 60°."""
    f = factor(legs, beta, "uniform")
    n = max(1, min(int(legs), 4))
    if f is None or n < 3:
        return f
    c = math.cos(math.radians(max(0.0, beta)))
    leg = {"rigid": 2.0 * c, "equalised": n * c, "dnv": n * c / SKEW_DNV}.get(mode)
    if leg is None:
        raise ValueError(f"Unknown 3 / 4 legs rule '{mode}': rigid, equalised or dnv.")
    return min(f, leg)


MULTI_MODES = ("rigid", "equalised", "dnv")
SKEW_DNV = 1.25                 # DNV's skew factor on an equal share (``lifting.SKEW_FACTOR_DNV``)
TWO_CARRY = "two legs carry (rigid load, as the plan's C3)"


def rate(graph, angles=0.0, method: str | None = None, load: float | None = None, lookup=None, groups=None,
         derate: dict | None = None, hitch: dict | None = None, multi: str = "rigid", pull: dict | None = None,
         tops: dict | None = None) -> Rating:
    """The set's rating (kg) at its legs' angles and each node's need and use.

    ``angles``: one angle for every leg (degrees to the vertical), or {leg id: angle}. ``method``: "uniform" (EN) or
    "trig" (ASME B30.9); default the set's own. ``load``: kg – the uses are then at that load (else at the rating).
    ``derate``: {node id: share of its WLL} – a shackle loaded out of its bow's plane (``lifting_snap``).
    ``hitch`` (task 0602): {end id: factor} – a sling round a part is rated at its straight WLL × that factor (the
    hitch's mode factor × the choke-angle share × a chain's edge share, ``lifting_wrap``'s ``Result.factors()``); an
    end not named takes its hitch's own mode factor (``hitch_factor``: choke 0.8, basket 2.0 with parallel legs).
    ``multi`` (task 0689): the project's "3 / 4 legs" rule of the plan's C3 row – 3 or 4 legs at one node by the uniform
    method are rated ``multi_factor`` (rigid: two legs carry), so the window is never greener than the sheet.
    ``pull`` (task 0833a): {leg id: its pull in the hang ÷ the weight below it} – with the CoG beside the middle one leg
    pulls more than the tables' equal legs; no leg is rated for less than it pulls. ``tops`` (task 0833a): {spreader id:
    the same for the hardest of its OWN top slings} – a spreader hung straight on the hook by slings that are no items
    of the set (its ``top_length``): they are taken as the weakest sling of the set, as the plan's C2 row takes them.

    Task 0833a: a spreader's and a hoist's own mass hangs on everything above it (``Rating.own``): the rating is what the
    LOAD may weigh, a use counts both. Slings, shackles and rings are not counted (as the plan's rows). A heavy piece
    without a mass and a piece without a WLL are named in ``Rating.not_checked``.

    A group of n legs under one node is rated factor(n, β) × its smallest leg WLL; the set's rating is the smallest
    any group allows for its share of the load. A leg that hangs through a shackle (or a hook, a hoist …) is a leg of the
    node that shackle hangs on when two or more ways part there (tasks 0812, 0816: two shackled legs are rated as the
    same two legs without shackles; under a spreader from three drops on), and everything in one of three or more
    ways carries what that way is planned for (``_planned``). Slings in one line (sling – shackle – sling) are ONE leg
    (task 0824): each carries the leg's pull at the largest angle given for any of them (the hang gives the lowest one's),
    so the weaker one counts, wherever it hangs. Every other node must carry its share of that rating: a
    node above a group the whole share through it, an item in a leg's way (a shackle, a hook at the end) that leg's rated share
    (the rating / factor) – as EN 818-4 rates end fittings by the leg. The rating is cut down to what the weakest
    item carries and that item is named."""
    g = flatten(graph, groups)
    method = method or g.method or "uniform"
    if method not in METHODS:
        raise ValueError(f"Unknown rating method '{method}': uniform or trig.")
    probs = problems(g, None, solving=False, groups=groups)
    if probs:
        return Rating(None, method, None, probs[0], problems=probs)
    derate = derate or {}
    nums = {n["id"]: numbers(n, lookup) for n in g.nodes}
    bad = [f"{g.title(i)}: {p}" for i, nm in nums.items() for p in nm.problems]
    if bad:
        return Rating(None, method, None, bad[0], problems=bad)
    if multi not in MULTI_MODES:
        raise ValueError(f"Unknown 3 / 4 legs rule '{multi}': rigid, equalised or dnv.")
    shares = _shares(g)
    plan = _planned(g, method, multi)               # task 0812: what each node is planned for (3 or more: two carry)
    lg = leg_groups(g)
    shackled = _shackled_groups(g)
    hitch_words = []
    # task 0657e: {leg: (2 legs, 3 or 4 legs)} marked by the company's table, × the leg's own straight WLL
    marked = {i: (nm.wll2 / nm.wll, nm.wll4 / nm.wll) for i, nm in nums.items() if nm.wll and (nm.wll2 or nm.wll4)}
    for leg_id, end, f in _wrapped_legs(g, hitch):
        if f is None:
            return Rating(None, method, leg_id, "A chain sling is not used in a basket here.", problems=[
                "A chain sling is not used in a basket here: choke it, or use a round or web sling."])
        nums[leg_id].wll = nums[leg_id].wll * f
        hitch_words.append(f"{g.title(leg_id)} {end.get('hitch', 'choke')} {f:.3g}")

    line = _in_line(g)                              # task 0824: a leg's top sling -> the slings below it in the leg

    def beta(leg):
        return max(_beta(x) for x in [leg] + line.get(leg, []))

    def _beta(leg):
        if isinstance(angles, dict):
            return float(angles.get(leg, 0.0))
        return float(angles or 0.0)

    rating = math.inf
    words, notes, grp = [], [], []
    leg_share = {}                                  # leg id -> rating multiplier of its rated share (1 / factor)
    groups_ = []
    # rated below as legs of the node above; where two ways part also the leg hung straight on it: one sling of two
    # legs, whichever of them is shackled (task 0816)
    own = {x for p, legs, through, _b in shackled for x in (legs if len(g.children(p)) == 2 else through)}
    pieces = {b: leg for _p, _l, _t, between in shackled for b, leg in between.items()}
    own |= {x for below in line.values() for x in below}        # task 0824: part of the leg above, no leg of their own
    for parent, legs in lg:
        if set(legs) <= own:
            continue
        if g.kind(parent) == "spreader":
            # drops from a spreader's padeyes are single legs; on a rigid load with 3 or more of them, plan that two
            # carry (study 0180 C3, ``lifting.multi_leg`` 'rigid'), else an equal share
            both = _across_below(g, parent)
            n = round(_drop_count(g, parent)) if both else len(legs)
            if both:
                words.append(", ".join(f"{g.title(x)} across two padeyes" for x in both))
            for x in legs:
                groups_.append((parent, [x], 0.5 if n >= 3 else 1.0 / n))
        else:
            groups_.append((parent, legs, None))
    for parent, legs, through, _between in shackled:
        if g.kind(parent) == "spreader":
            groups_ += [(parent, [x], 0.5) for x in through]
        elif len(legs) == len(g.children(parent)) or len(g.children(parent)) == 2:
            # every way is a leg: one sling of so many legs. One leg beside a way that is none (task 0816): rated as
            # that leg without its shackle, as if it carried everything – up to 60° its pull is never more
            groups_.append((parent, legs, None))
        else:                                       # some ways are not legs: each leg by itself, at its way's part
            groups_ += [(parent, [x], _way_part(len(g.children(parent)), method, multi)) for x in through]
    pulled = set()                                  # task 0833a: legs that pull more in the hang than the tables give
    two = []                                        # groups whose rating "two legs carry" set (task 0689)
    for parent, legs, part in groups_:
        b = max(beta(x) for x in legs)
        f = factor(len(legs), b, method)
        if method == "uniform" and part is None and len(legs) >= 3:
            fm = multi_factor(len(legs), b, multi)
            if f is not None and fm is not None and fm < f - 1e-12:
                two.append(parent)
            f = fm
        tag = 0.0
        if f is not None and part is None and len(legs) >= 2:       # task 0657e: never more than the sling's own tag
            col = 0 if len(legs) == 2 else 1
            tag = min((marked[x][col] for y in legs for x in [y] + line.get(y, []) if x in marked and marked[x][col]),
                      default=0.0)
            if tag and tag < f - 1e-12:
                f = tag
                two = [p for p in two if p != parent]
            else:
                tag = 0.0
        if f is not None and part is not None and g.kind(parent) != "spreader":
            f *= math.cos(math.radians(max(0.0, b)))        # a leg by itself in one of 3 or more ways: its pull
        wl = [nums[x].wll for x in legs]
        if f is None:
            return Rating(None, method, legs[0], f"A leg of the {g.title(parent)}'s sling stands {ut.deg(b, 1)} from the "
                          f"vertical: above {ut.angle(MAX_BETA)} a sling is not rated.", problems=[
                              f"A leg stands {ut.deg(b, 1)} from the vertical: above {ut.angle(MAX_BETA)} it is not rated."])
        if any(w is None for w in wl + [nums[y].wll for x in legs for y in line.get(x, ())]):
            return Rating(None, method, legs[0], "A leg has no WLL.", problems=["A leg has no WLL."])
        smallest = min(wl)
        through = plan.get(parent, 1.0) * (part if part is not None else 1.0)
        r = f * smallest / through
        grp.append((parent, list(legs), b, f, smallest))
        for x in legs:
            leg_share[x] = max(leg_share.get(x, 0.0), through / f)
            for y in line.get(x, ()):               # a drop of a spreader hangs straight: its own planned share
                planned = plan.get(y, 1.0) if g.kind(parent) == "spreader" else through
                leg_share[y] = max(leg_share.get(y, 0.0), planned / f)
        if r < rating:
            rating = r
        for x in legs:                              # task 0833a: never less than the hang says it pulls
            one = [x] + line.get(x, [])             # slings in one line pull the same: the largest given for any of them
            most = max((float(pull[y]) for y in one if y in pull), default=0.0) if pull else 0.0
            for y in one:
                if most > leg_share[y] * (1.0 + 1e-6):
                    leg_share[y] = most
                    pulled.add(y)
        if part is not None:
            if parent not in [x[0] for x in grp[:-1]]:
                words.append(f"drops from the {g.title(parent)}: each a single leg"
                             + (", two of them carry (rigid load)" if part == 0.5 else ""))
            continue
        if len(set(round(w, 6) for w in wl)) > 1:
            notes.append(f"Legs of different WLL under the {g.title(parent)} ("
                         + ", ".join(ut.t(w / 1000) for w in sorted(set(wl))) + "): the smallest counts.")
        how = (f"{f:.3g} × {ut.t(smallest / 1000)} ({len(legs)} {'leg' if len(legs) == 1 else 'legs'} up to {ut.deg(b, 0)}")
        if tag:
            how += ", as your table marks it)"
        elif parent in two:
            how += ", " + ({"rigid": TWO_CARRY, "equalised": "equal share (equalisers fitted, as the plan's C3)",
                            "dnv": "equal share × 1.25 (as the plan's C3)"}[multi]) + ")"
        else:
            how += ", uniform load method)" if method == "uniform" else ", trigonometric method)"
        words.append(how)
    if not lg:                                      # a set without legs (a hook straight in a padeye): items only
        rating = math.inf
    # the share each node must carry, as a multiple of the set's rating
    mult = {}
    for n in g.nodes:
        nid, k = n["id"], n.get("kind")
        if k in STARTS + END_KINDS:
            continue
        if k in SLINGS:
            mult[nid] = leg_share[nid]
            continue
        # on top of one of 2 or more legs: that leg's pull (tasks 0812, 0816), also when the node they part at hangs below
        # another sling or a frame itself – there never less than what that sling hands down
        own_pull = leg_share[pieces[nid]] if nid in pieces else 0.0
        sl = _sling_below(g, nid)
        if sl is not None:                          # at one end of a basket across two padeyes: its leg's pull, also
            #                                         when the spreader hangs below another sling (task 0824)
            own_pull = plan.get(nid, 1.0) / max(0.1, math.cos(math.radians(beta(sl))))
        up = next((x for x in path_up(g, nid) if g.kind(x) in SLINGS or len(g.ins(x)) > 1), None)
        if up is not None and g.kind(up) not in SLINGS:
            mult[nid] = max(own_pull, plan.get(nid, 1.0))       # a frame hung by two, or below it: its share of the load (task 0545)
            continue
        if up is not None:                          # in a leg's way below it: that leg's rated share
            mult[nid] = max(own_pull, leg_share[up] * plan.get(nid, 0.0) / max(1e-12, plan.get(up, 1.0)))
        else:                                       # above the legs: everything through it
            mult[nid] = own_pull or plan.get(nid, 1.0)
    extra, own = _own_masses(g, nums, mult, plan, method, multi)
    not_checked = _not_checked(g, nums, mult, extra)
    if isinstance(angles, dict):                    # task 0833a: a leg beside another that nobody gave an angle (slings
        #                                             above rings with legs of their own) is not simply upright
        for parent, legs, _part in groups_:
            if len(g.children(parent)) > 1 and g.kind(parent) != "spreader":
                not_checked += [f"the angle of the {g.title(x)}" for x in legs
                                if not any(y in angles for y in [x] + line.get(x, []))]
    top_rows = []
    if tops:                                        # task 0833a: a spreader's own top slings, as strong as the set's
        have = [nums[n["id"]].wll for n in g.nodes if n.get("kind") in SLINGS and nums[n["id"]].wll]
        for sid, ratio in tops.items():
            if g.node(sid) is None:
                continue
            if any(e.get("kind") == ROUND_PART for e in g.ends()) or not have:
                not_checked.append(f"the {g.title(sid)}'s own top slings have no WLL")     # as the plan's row says
                continue
            key = sid + TOP_SLINGS
            mult[key] = plan.get(sid, 1.0) * float(ratio)
            extra[key] = nums[sid].mass * float(ratio)
            top_rows.append((key, sid, min(have)))
    rows = []
    worst, weakest = 0.0, None
    over = None                                     # a piece the set's own mass alone overloads
    for nid, title, w in ([(n["id"], g.title(n["id"]), nums[n["id"]].wll) for n in g.nodes if n["id"] in mult]
                          + [(key, f"the {g.title(sid)}'s own top slings", w) for key, sid, w in top_rows]):
        if w is not None and nid in derate:
            w = w * float(derate[nid])
        rows.append(Row(nid, title, None, w, None, shares.get(nid, 0.0)))
        if w is not None and extra.get(nid):        # what is left of it for the load
            if w <= extra[nid] + 1e-9:
                over = over or nid
                continue
            w = w - extra[nid]
        if w is not None and math.isfinite(rating):
            u = rating * mult[nid] / w
            if u > worst + 1e-12:
                worst, weakest = u, nid
        elif w is not None and not lg:
            u = mult[nid] / w                       # use per kg: the smallest WLL / share sets the rating
            if weakest is None or u > worst:
                worst, weakest = u, nid
    if over is not None:
        row = next(r for r in rows if r.node == over)
        text = (f"The {row.title.removeprefix('the ')} cannot carry the set's own mass above the load: "
                f"{ut.t(extra[over] / 1000, 2)} on {ut.t((row.wll or 0.0) / 1000, 2)}.")
        return Rating(None, method, over, text, rows=rows, problems=[text], not_checked=not_checked, own=own)
    if not lg:
        if weakest is None:
            return Rating(None, method, None, "No item of the set has a WLL.", rows=rows,
                          problems=["No item of the set has a WLL."])
        rating = 1.0 / worst
        worst = 1.0
        words.append(f"no legs: the {g.title(weakest)} sets it")
    top_key = {key: (sid, w) for key, sid, w in top_rows}
    if worst > 1.0 + 1e-9:
        rating = rating / worst
        if weakest in top_key:
            sid, w = top_key[weakest]
            words.append(f"limited by the {g.title(sid)}'s own top slings, taken as the set's weakest sling "
                         f"({ut.t(w / 1000)}), to {ut.t(rating / 1000, 2)}")
        else:
            words.append(f"limited by the {g.title(weakest)} ({ut.t(nums[weakest].wll / 1000)}"
                         + (f" × {derate[weakest]:.0%}" if weakest in derate else "")
                         + (f", {ut.kg(extra[weakest])} of it for the set's own mass" if extra.get(weakest) else "")
                         + f") to {ut.t(rating / 1000, 2)}")
    elif weakest is None:
        weakest = lg[0][1][0] if lg else None
    for r in rows:
        r.need = rating * mult[r.node] + extra.get(r.node, 0.0)
        if r.wll:
            r.use = (r.need if load is None else load * mult[r.node] + extra.get(r.node, 0.0)) / r.wll
    w = "; ".join(words + (["round a part: " + ", ".join(hitch_words)] if hitch_words else []))
    return Rating(rating, method, weakest, f"Rating {ut.t(rating / 1000, 2)}: {w}.", rows=rows, notes=notes,
                  groups=grp, limit="" if weakest in top_key or _alone(weakest, pulled, grp, line, leg_share)
                  else _alike_legs(g, grp, two, weakest, nums, line), not_checked=not_checked, own=own)


TOP_SLINGS = ":top"                 # a row of ``Rating.rows`` that is no node: "<spreader id>:top" (task 0833a)


def _own_masses(g: Graph, nums: dict, mult: dict, plan: dict, method: str, multi: str) -> tuple[dict, float]:
    """Task 0833a: ({node: kg of its WLL that the set's own heavy pieces below it take}, their mass together). Over a
    sling round a part the spreader and what hangs above it carry the slings and shackles below it too, as the plan's
    rows count them (``gear_window.spreader_carries``)."""
    extra: dict = {}
    own = 0.0
    for n in g.nodes:
        if n.get("kind") not in HEAVY:
            continue
        nid = n["id"]
        below = 0.0
        if n.get("kind") == "spreader":
            under = [m["id"] for m in g.nodes if m["id"] != nid and nid in path_up(g, m["id"])]
            if any(g.kind(x) == ROUND_PART for x in under):
                below = sum(nums[x].mass for x in under if g.kind(x) not in END_KINDS + HEAVY)
                if nid in mult:
                    extra[nid] = extra.get(nid, 0.0) + below
        m = nums[nid].mass + below
        own += m
        if m <= 0.0:
            continue
        for x, part in _above_shares(g, nid, method, multi).items():
            if x in mult:
                extra[x] = extra.get(x, 0.0) + m * part * mult[x] / max(1e-12, plan.get(x, 1.0))
    return extra, own


def _not_checked(g: Graph, nums: dict, mult: dict, extra: dict) -> list:
    """Task 0833a: what a rating leaves out, one plain piece of a sentence each: a heavy piece without a mass (what hangs
    above it carries more than counted) and a piece without a WLL."""
    out = [f"the {g.title(n['id'])} has no mass" for n in g.nodes
           if n.get("kind") in HEAVY and not nums[n["id"]].weighed]
    return out + [f"the {g.title(x)} has no WLL" for x in mult if not nums[x].wll]


def not_checked_words(items) -> str:
    """'Not checked: the spreader has no mass; the shackle A has no WLL.' – '' for nothing."""
    items = list(dict.fromkeys(items or []))
    if not items:
        return ""
    more = f" and {len(items) - 3} more" if len(items) > 4 else ""
    return "Not checked: " + "; ".join(items[:3] if more else items) + more


def _alone(weakest, pulled: set, grp: list, line: dict, leg_share: dict) -> bool:
    """Task 0833a: does this one leg pull harder in the hang than those beside it (over 1 %)? Then it is named, not "the
    2 chain legs"."""
    if weakest not in pulled:
        return False
    for _parent, tops, _b, _f, _w in grp:
        for row in [tops] + [list(x) for x in zip(*[line.get(t, []) for t in tops])]:
            if weakest in row and len(row) > 1:
                return min(leg_share[x] for x in row) < 0.99 * leg_share[weakest]
    return True


def _alike_legs(g: Graph, grp: list, two: list, weakest, nums: dict, line: dict) -> str:
    """Task 0689 (review 0667 gear #2): when the weakest is a leg of a group of alike legs (same WLL), the group sets
    the rating, not that one leg – naming the first ("chain leg A") read wrong when the hang had left leg A slack.
    Returns 'the 4 chain legs' (+ ', two carry'), or '' when one item is weaker than the rest. In legs of slings in line
    (task 0824) those at the same place: 'the 2 lower round slings'."""
    if weakest is None or g.kind(weakest) not in SLINGS:
        return ""
    for parent, tops, _b, _f, smallest in grp:
        legs, where = tops, ""
        if weakest not in tops:                     # below another sling of its leg (task 0824): the ones beside it
            k = next((line[x].index(weakest) for x in tops if weakest in line.get(x, ())), None)
            if k is None:
                continue
            if any(len(line.get(x, ())) <= k for x in tops):
                return ""
            legs = [line[x][k] for x in tops]
            where = "lower " if all(len(line[x]) == k + 1 for x in tops) else "middle "
        if len(legs) < 2:
            continue
        if len({round(float(nums[x].wll or smallest), 6) for x in legs}) > 1:
            return ""
        word = TITLES.get(g.kind(weakest), "leg").lower()
        return f"the {len(legs)} {where}{word}s" + (", two carry" if parent in two else "")
    return ""


def hitch_factor(end: dict, leg_kind: str) -> float | None:
    """A sling's factor round a part from its end's hitch alone (task 0602; EN 1492-1/-2, EN 818-4): choke 0.8, basket
    2.0 (legs parallel); a chain in a basket None. The real factor comes from the wrap's geometry (``lifting_wrap``)."""
    from . import lifting_gear as LG
    modes = {"chain": LG.MODES_CHAIN, WEB_SLING: LG.MODES_WEB}.get(leg_kind, LG.MODES_ROUND)
    return modes.get(end.get("hitch", "choke"))


def _wrapped_legs(g: Graph, hitch: dict | None) -> list:
    """(leg id, end node, factor) for each sling right above an end round a part."""
    out = []
    for n in g.nodes:
        if n.get("kind") != ROUND_PART:
            continue
        leg = g.parent(n["id"])
        if leg is None or g.kind(leg) not in SLINGS:
            continue
        f = (hitch or {}).get(n["id"])
        if f is None and across(g, leg):
            f = ACROSS_FACTOR
        out.append((leg, n, float(f) if f is not None else hitch_factor(n, g.kind(leg))))
    return out


def weakest_words(r: Rating, g=None) -> str:
    """'limited by shackle A' – the weakest item in words (empty when the legs themselves set the rating)."""
    if r.weakest is None or not r.rows:
        return ""
    if r.limit:
        return f"limited by {r.limit}"
    row = r.row(r.weakest)
    return f"limited by {row.title}" if row.use is not None else ""


# ---------------------------------------------------------------------------------------------------------------------
# Templates (the five cards of the window)

def _leg(material: str, diameter: float, length: float, grade: int = 8, wll: float | None = None) -> dict:
    if material == "chain":
        return {"kind": "chain", "grade": grade, "diameter": diameter, "length": length, "shorten_links": 0}
    if material == "wire":
        d = {"kind": "wire", "diameter": diameter, "length": length}
        if wll is not None:
            d["wll"] = wll
        return d
    return {"kind": "round_sling", "wll": wll if wll is not None else 2.0, "length": length}


def _chain_class(material: str, grade: int, diameter: float) -> str:
    return f"{grade}-{diameter:g}" if material == "chain" else ""


def template(name: str, material: str = "chain", diameter: float = 10, length: float = 2.5, grade: int = 8,
             shackle: float | None = 4.75, wll: float | None = None, hoist: str = "CH-5",
             spreader: str | None = None, sling: str = "round_sling") -> Graph:
    """A template card as a starting graph: "1 leg", "2 legs", "4 legs" (+ master link: a quad set), "spreader" (+ 4)
    or "hoist" (+ 2 legs). ``shackle``: each end's shackle WLL (t; None = no shackles: the leg's hook goes in the
    padeye). ``spreader``: a library spreader with 4 bottom padeyes (default: an invented 2.0 x 1.2 m 10 t frame
    inline). Task 0604b: "round part" / "2 round part" = 1 or 2 slings choked round a part (``round_part_set``;
    ``sling``: round_sling, web_sling or chain; ``wll`` / ``length`` of a textile sling, ``diameter`` / ``grade`` of a
    chain) – the spot is picked in the window."""
    if name == BEAM_ROUND:
        return beam_round_part_set()
    if name == PADEYE_ROUND:
        return padeye_round_set()
    if name in ROUND_TEMPLATES:
        return round_part_set(2 if name.startswith("2") else 1, sling, "choke",
                              wll if wll is not None else 2.0, 3.0 if length == 2.5 else length, diameter, grade)
    g = Graph()
    if name == "hoist":
        top = g.add("fixed_point")
        h = g.add("hoist", ref=f"builtin:{hoist}", chain_out=1.0)
        g.link(top, h)
        top, depth = h, 2
    else:
        top = g.add("crane_hook")
        depth = 1
    if name == "1 leg":
        legs, under = 1, top
    elif name in ("2 legs", "hoist"):
        legs = 2
        under = g.add("master_link", ref=f"builtin:ML{grade}-{diameter:g}" if material == "chain" else None)
        if material != "chain":
            g.node(under).pop("ref")
            g.node(under)["wll"] = round(1.4 * (wll or 2.0), 2)
            g.node(under)["mass"] = 2.0
        g.link(top, under)
        depth += 1
    elif name == "4 legs":
        legs = 4
        under = g.add("quad_set", ref=f"builtin:QS{grade}-{diameter:g}" if material == "chain" else None)
        if material != "chain":
            g.node(under).pop("ref")
            g.node(under)["wll"] = round(2.1 * (wll or 2.0), 2)
            g.node(under)["mass"] = 4.0
        g.link(top, under)
        depth += 1
    elif name == "frame on 2 legs":                      # task 0545: a frame hung by two legs from a master link
        legs = 4
        ml = g.add("master_link", ref=f"builtin:ML{grade}-{diameter:g}" if material == "chain" else None)
        if material != "chain":
            g.node(ml).pop("ref")
            g.node(ml)["wll"] = round(1.4 * (wll or 2.0), 2)
            g.node(ml)["mass"] = 2.0
        g.link(top, ml)
        frame = {"wll": 10.0, "mass": 350.0, "top": [[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]],
                 "bottom": [[-1.0, -0.6, -0.15], [1.0, -0.6, -0.15], [1.0, 0.6, -0.15], [-1.0, 0.6, -0.15]],
                 "height": 0.3, "cog": [0.0, 0.0, 0.0]}
        under = g.add("spreader", **({"ref": spreader} if spreader else frame))
        for i in range(2):
            up = g.add(**_leg(material, diameter, length, grade, wll))
            g.link(ml, up, i)
            g.link(up, under)
            g.links[-1]["in"] = i
    elif name == "spreader":
        legs = 4
        frame = {"wll": 10.0, "mass": 350.0, "top": [[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]],
                 "bottom": [[-1.0, -0.6, -0.15], [1.0, -0.6, -0.15], [1.0, 0.6, -0.15], [-1.0, 0.6, -0.15]],
                 "height": 0.3, "cog": [0.0, 0.0, 0.0]}
        under = g.add("spreader", **({"ref": spreader} if spreader else frame), top_length=2.0)
        g.link(top, under)
        depth += 1
    else:
        raise ValueError(f"Unknown template '{name}': 1 leg, 2 legs, 4 legs, spreader, hoist, frame on 2 legs, round "
                         "part, 2 round part or beam 2 round part.")
    for i in range(legs):
        leg = g.add(**_leg(material, diameter, length, grade, wll))
        g.link(under, leg, i if legs > 1 else None)
        last = leg
        if shackle:
            s = g.add("shackle", wll=shackle, style="bow", pin="safety")
            sh = _shackle_mass(shackle)
            g.node(s)["mass"] = sh
            g.link(leg, s)
            last = s
        p = g.add("lift_point", name=chr(ord("A") + i))
        g.link(last, p)
    return g


TEMPLATES = ("1 leg", "2 legs", "4 legs", "spreader", "hoist")
MORE_TEMPLATES = ("frame on 2 legs",)              # task 0545: a frame hung by two legs (the mock-up's "Spreader + 4")
BEAM_ROUND = "beam 2 round part"                  # task 0655b (owner's answer 1 of 14 Dec): Beam + 2 slings round a part
ROUND_TEMPLATES = ("round part", "2 round part", BEAM_ROUND)   # task 0604b: slings choked round a part (0604d's cards)
PADEYE_ROUND = "padeye and round part"           # task 0656b: a lift point's chain and a sling round a part


def beam_round_part_set(spreader: str = "builtin:SB-10", kind: str = WEB_SLING, wll: float = 1.0,
                        length: float = 2.0, pads: bool = True) -> Graph:
    """Task 0655b: the card "Beam + 2 slings round a part" – a crane hook, a spreader beam (default the built-in
    SB-10, 4 m, 10 t) and from each of its two bottom padeyes a sling choked round the part (default web slings 1 t x
    2 m with pads). The ends' part and spot are clicked in the window."""
    g = Graph()
    top = g.add("crane_hook")
    sp = g.add("spreader", ref=spreader)
    g.link(top, sp)
    for i in range(2):
        leg = g.add(kind, wll=wll, length=length)
        g.link(sp, leg, i)
        end = g.add(ROUND_PART, name=chr(ord("A") + i), hitch="choke", wraps=1, turn=0.0, pads=pads)
        g.link(leg, end)
    return g


def padeye_round_set(wll: float = 2.0, length: float = 5.0, chain: float = 4.0, shackle: float = 3.25) -> Graph:
    """Task 0656b: the card "Padeye + sling round a part" – a crane hook, a master link and under it a web sling choked
    round the part (``wll`` t x ``length`` m, with pads) and a 10 mm grade-8 chain (``chain`` m long; Put on the load
    shortens it until the load hangs level) with a ``shackle`` t bow shackle on a lift point. The hole and the sling's
    spot are clicked on the load in the window."""
    g = Graph()
    top = g.add("crane_hook")
    ml = g.add("master_link", wll=round(1.4 * wll, 2), mass=2.0)
    g.link(top, ml)
    web = g.add(WEB_SLING, wll=wll, length=length)
    g.link(ml, web, 0)
    end = g.add(ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=True)
    g.link(web, end)
    leg = g.add(**_leg("chain", 10, chain, 8, None))
    g.link(ml, leg, 1)
    s = g.add("shackle", wll=shackle, style="bow", pin="safety")
    g.node(s)["mass"] = _shackle_mass(shackle)
    g.link(leg, s)
    g.link(s, g.add("lift_point", name="1"))
    return g


def round_part_set(slings: int = 1, kind: str = "round_sling", hitch: str = "choke", wll: float = 2.0,
                   length: float = 3.0, diameter: float = 10, grade: int = 8, wraps: int = 1) -> Graph:
    """Task 0602: a crane hook and 1 or 2 slings (2: under a master link) each ending round a part – the ends' part
    and spot are picked later (0604). ``kind``: round_sling, web_sling or chain (``diameter`` / ``grade``)."""
    g = Graph()
    top = g.add("crane_hook")
    under = top
    if slings == 2:
        under = g.add("master_link", wll=round(1.4 * wll, 2), mass=2.0)
        g.link(top, under)
    elif slings != 1:
        raise ValueError("1 or 2 slings round a part")
    for i in range(slings):
        if kind == "chain":
            leg = g.add("chain", grade=grade, diameter=diameter, length=length, shorten_links=0)
        elif kind in ("round_sling", WEB_SLING):
            leg = g.add(kind, wll=wll, length=length)
        else:
            raise ValueError(f"'{kind}' does not go round a part: round_sling, web_sling or chain")
        g.link(under, leg, i if slings > 1 else None)
        end = g.add(ROUND_PART, name=chr(ord("A") + i), hitch=hitch, wraps=wraps, turn=0.0, pads=False)
        g.link(leg, end)
    return g


def _shackle_mass(wll_t: float) -> float:
    """kg, the built-in samples' rule (core/lifting_gear: 0.12 × WLL^1.55)."""
    return round(0.12 * wll_t ** 1.55, 2)


# ---------------------------------------------------------------------------------------------------------------------
# Old sets: a library 1.0 sling set, today's three fields

def from_old(sling=None, shackle=None, spreader=None) -> Graph:
    """Today's rigging (task 0232: a sling set, a shackle, a spreader – library items' data or their ``Item``s; any may
    be None) read as a graph: crane hook → (spreader →) master link → N legs (→ shackles) → lift points. The files
    are not changed."""
    def data(x):
        return getattr(x, "data", x) if x is not None else None
    sl, sh, sp = data(sling), data(shackle), data(spreader)
    g = Graph()
    top = g.add("crane_hook")
    depth = 1
    legs = 1
    r = (sl or {}).get("rigging") or {}
    if sl is not None:
        legs = int(r.get("legs", 1))
    if sp is not None:
        spr = sp.get("rigging") or {}
        bottom = spr.get("bottom") or []
        n = g.add("spreader", **_ref_or_inline(sp))
        g.link(top, n)
        depth += 1
        for i in range(len(bottom)):
            last = n
            if sl is not None:
                leg = g.add(**_old_leg(sl, r))
                g.link(last, leg, i)
                last = leg
            if sh is not None:
                s = g.add("shackle", **_ref_or_inline(sh))
                g.link(last, s, None if last != n else i)
                last = s
            p = g.add("lift_point", name=chr(ord("A") + i))
            g.link(last, p, None if last != n else i)
        return g
    under = top
    if sl is not None and legs > 1:
        ml = g.add("master_link" if legs <= 2 else "quad_set", mass=float(r.get("master_link", 0.0)))
        g.link(top, ml)
        under = ml
        depth += 1
    for i in range(legs):
        last = under
        if sl is not None:
            leg = g.add(**_old_leg(sl, r))
            g.link(under, leg, i if legs > 1 else None)
            last = leg
        if sh is not None:
            s = g.add("shackle", **_ref_or_inline(sh))
            g.link(last, s)
            last = s
        p = g.add("lift_point", name=chr(ord("A") + i))
        g.link(last, p)
    return g


def _ref_or_inline(d: dict) -> dict:
    """A library item as a node's numbers: its built-in path when it is one, else its numbers inline (t, kg, m)."""
    if d.get("sample") and d.get("class"):
        from . import lifting_gear as LG
        if any(it.data.get("class") == d["class"] for it in LG.catalogue()):
            return {"ref": "builtin:" + d["class"]}
    n = _item_numbers(d)
    return {k: v for k, v in n.items() if k in ("wll", "mass", "top", "bottom", "height", "cog", "span", "pin",
                                                 "inside_width", "inside_length", "bow")}


def _old_leg(sl: dict, r: dict) -> dict:
    from . import lifting
    from . import lifting_library as LL
    fm = lifting.MASS_UNITS[LL.units_of(sl)[0]]
    w = sl.get("wll")
    if isinstance(w, dict):
        w = w.get("straight", next(iter(w.values())))
    mat = r.get("material", "chain")
    kind = {"chain": "chain", "wire": "wire", "round": "round_sling"}.get(mat, "chain")
    d = {"kind": kind, "wll": round(float(w) * fm / 1000.0, 6), "length": float(r.get("length", 3.0)),
         "mass_per_m": float(r.get("mass_per_m", 0.0))}
    if kind in ("chain", "wire"):
        d["diameter"] = float(r.get("diameter", 16.0))
    if kind == "chain":
        d["grade"] = 8
    return d
