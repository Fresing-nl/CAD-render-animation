"""The printed plan's gear list (task 0547, Lifting G2c) – plain Python, no Blender.

A set from the Lifting gear window (``lifting_set.Graph``) is named and listed on the plan sheet: its name (the card's or
the saved set's, else worked out from what hangs in it – never a path or a ``builtin:`` code) and one row per kind of
item, repeats counted: **Item · WLL · Use % · Count · Mass**. The use % is G1's ``rate`` at the plan's angles and load
– the same numbers the window shows (``blender/gear_nodes.solve``); the weakest item is marked, over 100 % is red.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import lifting_set as LS
from . import units_text as UT
from .words import plural

SKIP = ("lift_point", "group", LS.ROUND_PART)   # (task 0604e: an end round a part is no gear: its sling says the hitch)          # points on the load have no WLL; groups are flattened before the list is made
COLS = [("Item", 62.0), ("WLL", 20.0), ("Use", 16.0), ("Count", 14.0), ("Mass", 18.0)]   # mm; the sheet scales to its width
WEAKEST = "weakest"
CODES = ("builtin", "own", "project")      # the prefixes of a library code
NOT_GEAR = ("crane_hook",)            # task 0690: the crane's own hook is the crane's, not gear the plan's user brings


@dataclass
class Item:
    kind: str
    label: str
    wll: float | None            # kg
    count: int = 1
    use: float | None = None     # the largest use of the group (None: not rated)
    mass: float = 0.0            # kg, all of them
    weakest: bool = False


@dataclass
class Gear:
    name: str = ""
    items: list = field(default_factory=list)
    problem: str = ""            # the window's problem sentence (empty: rated)
    summary: str = ""            # 'Rating 6.0 t · load 1.1 t'
    mass: float = 0.0            # kg, the whole set
    over: bool = False           # task 0833a: the summary says a red thing (over the rating, a hitch that is not rated)


def clean(text) -> str:
    """A name for a sheet: never a path or a library code ('builtin:CH8-2L-10', 'own:…', 'C:\\x\\y.json')."""
    t = str(text or "").strip()
    head, sep, rest = t.partition(":")
    if sep and head.strip().lower() in CODES:         # task 0690: only the library's own codes, never "Skid: 4 legs"
        t = rest
    t = t.replace("\\", "/").rsplit("/", 1)[-1]
    if t.lower().endswith(".json"):
        t = t[:-5]
    return t.strip()


def _t(kg) -> str:
    return UT.t(kg / 1000.0)                 # task 0536k: in the units the sheet is written in (``units.using``)


def label(kind: str, node: dict) -> str:
    """'Bow shackle 4.75 t' / 'Chain leg 10 mm' – one item's words (no codes)."""
    title = LS.TITLES.get(kind, kind)
    if kind == "shackle":
        return ("D shackle" if node.get("style") == "d" else "Bow shackle")
    if kind in ("chain", "wire") and node.get("diameter"):
        words = f"{title} {float(node['diameter']):g} mm"     # a name keeps its size in mm (0536e: names stay metric)
        std = node.get("std")
        if isinstance(std, dict) and clean(std.get("name")):      # task 0657e: a company's own size
            words += (f" grade {node['grade']}" if kind == "chain" and node.get("grade") else "") + f" – {clean(std['name'])}"
        return words
    if kind == "hoist":
        ref = str(node.get("ref") or "")
        return "Lever hoist" if clean(ref).startswith("LH") else "Chain hoist"
    if kind == "heave_unit":                                  # task 0858g
        from . import gear_swell
        u = gear_swell.unit_of(node)
        return f"Passive heave unit, {UT.t(u.load_max / 1000)}" if u.load_max else "Passive heave unit"
    if kind == "spreader":
        b = node.get("bottom")
        return f"Spreader, {len(b)} eyes" if isinstance(b, list) and b else "Spreader"
    std = node.get("std")
    if kind in ("round_sling", "web_sling") and isinstance(std, dict) and clean(std.get("name")):
        return f"{title}, {table_colour(node.get('colour'))} – {clean(std['name'])}"   # task 0657b: a company's code
    return title


def table_colour(colour) -> str:
    """A stamped sling's colour in words: an EN 1492 name ('blue'), a company's "#RRGGBB" by its plain name."""
    from . import sling_standard as SS
    if not SS.is_colour(colour):
        return "own colour"
    c = str(colour).strip()
    if not c.startswith("#"):
        return c.lower()
    from . import colour_words as CW
    try:
        return CW.plain(SS.screen_hex(c)).lower() or c.upper()
    except Exception:  # noqa: BLE001
        return c.upper()


def shape(g) -> str:
    """What a set is made of: how many of each piece hang under what – its sizes and lengths do not count (task 0930b)."""
    g = LS.flatten(LS.as_graph(g))
    pairs = [f"{g.kind(g.parent(n['id'])) if g.parent(n['id']) else ''}>{n.get('kind', '')}" for n in g.nodes]
    return ",".join(f"{p}*{pairs.count(p)}" for p in sorted(set(pairs)))


def named(g, name: str) -> None:
    """Start a set as ``name`` (a card's title, a saved set's): it keeps that name while it is made of the same pieces."""
    g.extra["name"], g.extra["name_of"] = name, shape(g)


def set_name(g) -> str:
    """The set's name: the one it was started with (a card, a saved set) while it is still made of the same pieces, else
    what it is – '4-leg chain set'."""
    g = LS.as_graph(g)
    own = clean(g.extra.get("name"))
    if own and g.extra.get("name_of") in (None, shape(g)):
        return own
    kinds = [n.get("kind") for n in g.nodes]
    legs = [n for n in g.nodes if n.get("kind") in LS.LEGS]
    if "spreader" in kinds:
        return f"Spreader set, {len(legs)} legs" if legs else "Spreader set"
    if "hoist" in kinds:
        return "Hoist set" + (f", {len(legs)} legs" if legs else "")
    if legs:
        of = {n.get("kind") for n in legs}
        word = {"chain": "chain", "wire": "wire rope", "round_sling": "round sling",
                "web_sling": "web sling"}.get(legs[0].get("kind"), "") if len(of) == 1 else ""
        return f"{len(legs)}-leg {word} set".replace("  ", " ")
    return "Lifting gear set" if g.nodes else "no set"


def use_text(u) -> str:
    return "–" if u is None else f"{u * 100:.0f} %"


def wrap_label(base: str, end: dict, factor, across: bool = False) -> str:
    """Task 0604e: a sling round a part – 'Web sling – choke × 0.80' (the hitch, twice for a double wrap, and its factor
    on the sling's straight WLL: the hang's own once it hangs, else the hitch's). ``across`` (task 0655e): its two ends
    on two padeyes."""
    hitch = (str(end.get("hitch", "choke")) + (" twice" if int(end.get("wraps", 1) or 1) >= 2 else "")
             + (" across two padeyes" if across else ""))
    return f"{base} – {hitch} × {factor:.2f}" if factor is not None else f"{base} – {hitch}, not rated"


def gear(graph, angles=30.0, load_kg: float | None = None, name: str | None = None, lookup=None,
         hitch: dict | None = None, multi: str = "rigid", rating=None, words=None) -> Gear:
    """The set's list. ``angles`` / ``load_kg`` as ``lifting_set.rate``'s (the window's: the Put-on angles, the load's
    mass); ``name`` overrides the set's own. ``hitch`` (task 0604e): {end id: factor} of the slings round a part as
    the hang worked them out (``lifting_set.rate``'s) – each such sling is listed with its hitch and factor.
    Task 0833a: ``rating()`` gives the ``lifting_set.Rating`` instead and ``words(rating)`` its (summary line, state) –
    ``blender/gear_rating``'s, the same the window shows."""
    g0 = LS.as_graph(graph)
    out = Gear(name=clean(name) or set_name(g0))
    g = LS.flatten(g0)
    probs = LS.problems(g, solving=True, lookup=lookup) if g.nodes else []
    r = None
    if g.nodes and not probs:
        try:
            r = rating() if rating is not None else LS.rate(g, angles=angles, load=load_kg, lookup=lookup, hitch=hitch,
                                                            multi=multi)   # task 0689
        except Exception as exc:  # noqa: BLE001 – a set G1 cannot rate: said, never a crash
            probs = [f"Not rated: {exc}"]
    if r is not None and not r.rating:
        probs = [r.words]
    out.problem = probs[0] if probs else ""
    if r is not None and r.rating:
        out.summary = f"Rating {UT.t(r.rating / 1000, 2)}" + (f" · load {UT.t(load_kg / 1000)}" if load_kg else "")
        if LS.weakest_words(r):
            out.summary += " · " + LS.weakest_words(r)
        if words is not None:
            out.summary, st = words(r)
            out.over = st == "bad"
        elif r.not_checked:
            out.summary += " · " + LS.not_checked_words(r.not_checked)
    wrapped = {leg: (end, f) for leg, end, f in LS._wrapped_legs(g, hitch)}
    groups: dict = {}
    for n in g.nodes:
        k = n.get("kind", "")
        if k in SKIP or k in NOT_GEAR:
            continue
        nm = LS.numbers(n, lookup)
        lab = label(k, n)
        if n["id"] in wrapped:
            lab = wrap_label(lab, *wrapped[n["id"]], across=LS.across(g, n["id"]))
        wll = nm.wll
        use = None
        row = r.row(n["id"]) if r is not None else None
        if probs:
            use = None
        elif row is not None:
            use = row.use if load_kg else None
        elif k in LS.STARTS and wll and load_kg:      # a hook: its own use of its own WLL (the window does the same)
            use = (load_kg + (r.own if r is not None else 0.0)) / wll
        key = (k, lab, round(wll, 3) if wll else None)
        it = groups.get(key)
        if it is None:
            it = groups[key] = Item(k, key[1], wll, 0, None, 0.0, False)
        it.count += 1
        it.mass += nm.mass
        if use is not None and (it.use is None or use > it.use):
            it.use = use
        if r is not None and n["id"] == r.weakest:
            it.weakest = True
    out.items = list(groups.values())
    out.mass = sum(i.mass for i in out.items)
    return out


def rows(gr: Gear) -> list:
    """[[Item, WLL, Use, Count, Mass]] for the sheet's table (SI → t / kg words)."""
    res = []
    for it in gr.items:
        res.append([it.label + (" (weakest)" if it.weakest else ""), "–" if it.wll is None else _t(it.wll),
                    use_text(it.use), f"{it.count}", UT.kg(it.mass, "g") if it.mass else "–"])
    return res


def marks(gr: Gear) -> list:
    """Per row: 'bad' (use over 100 % – red), 'weakest' (bold) or ''."""
    return ["bad" if (it.use is not None and it.use > 1.0 + 1e-9) else (WEAKEST if it.weakest else "")
            for it in gr.items]


def words(gr: Gear | None, fallback: str = "") -> str:
    """The sheet's 'Rigging' line: the name and what is in it."""
    if gr is None or not gr.items:
        return fallback
    n = sum(i.count for i in gr.items)
    return f"{gr.name} – {plural(n, 'item')}, {UT.kg(gr.mass, 'g')}" if gr.mass else f"{gr.name} – {plural(n, 'item')}"
