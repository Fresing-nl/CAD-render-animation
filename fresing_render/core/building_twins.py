"""Plan visible choices on new buildings, once, before drawing (1018x).

A face collects the front walls looking in one direction. A choice can affect many places (one letter on
several floors, or a construction shared by both halves of a semi). Compare
small lists of shapes, never the letters, catalogue ids or building numbers.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from itertools import product

from . import building as B
from . import building_gen as G
from . import building_kinds as K
from . import building_life as L
from . import building_styles as ST

RADIUS = 30.0
STRUCTURE = frozenset(("window", "bay", "roof", "balcony", "rail"))
FAMILIES = STRUCTURE | {"entrance", "shutters", "shop", "terrace", "shade", "fence"}


@dataclass(frozen=True, slots=True)
class Repeat:
    family: str
    here: tuple
    other: tuple
    metres: float
    reason: str
    intentional: bool


class _Choice:
    """One finite style list. A trial changes only the comparison, never a building."""
    def __init__(self, options):
        self.options = options
        self.index = 0
        self.places = []
        self.targets = []
        self.edges = []

    def set(self, index):
        self.index = index
        for row, at, shapes in self.places:
            row[at] = shapes[index]

    def apply(self):
        if self.index:
            patch = self.options[self.index]
            for dest in self.targets:
                dest.update(patch)


class _Face:
    def __init__(self, b, p, i, groups, fixed):
        self.b = b
        a, c = B.to_world(b, B.wall_edges(p)[i])
        self.xy = ((a[0]+c[0])/2, (a[1]+c[1])/2)
        self.place = (*self.xy, b.style, b.kind, B.number_of(b), p.id, i)
        self.groups = groups
        self.fixed = fixed
        self.layers = {}
        self.moves = defaultdict(list)

    def put(self, family, shape, choice=None):
        row = self.layers.setdefault(family, [])
        if choice is None:
            row.append(shape)
        else:
            choice.places.append((row, len(row), shape))
            if choice not in self.moves[family]:
                self.moves[family].append(choice)
            row.append(shape[0])


def _window(w, width):
    if w.get("division"):
        # The fitted post and rail pattern replaces the style's leaves and bars.
        return ("division", w["division"], w.get("lintel", "none"), w.get("surround", "none"))
    head = w.get("head", "flat")
    flat = head == "flat"
    limit = int((width-min(w.get("frame", .06), width*.2))/.22) if flat else int(width/.3)
    return (head, max(1, min(w.get("leaves", 1), limit)), flat and w.get("top", 0) > .05,
            flat and w.get("opens") == "sash", w.get("bars", 0), w.get("bars_across", 0),
            w.get("glass") in ("leaded", "stained"), w.get("lintel", "none"), w.get("surround", "none"))


def _entry(w, width, height):
    n = max(1, min(w.get("leaves", 1), int((width-2*min(w.get("frame", .06), .08))/.4)))
    panel = w.get("panel", "flush")
    head = w.get("head", "flat")
    over = w.get("over", "none")
    # A deep arch already has glass above the straight leaf (doors._shapes).
    # Naming the fanlight again adds no visible division.
    arch = head in ("round", "pointed") or head == "segment" and width*.14 > .25
    if arch and over == "fanlight":
        over = "none"
    tall = panel == "panelled" and height >= 2.4 and not arch and over != "fanlight"
    if w.get("joinery"):
        from .building_pieces import doors
        frame = min(w.get("frame", .06), .08)
        leaf = doors.fitted(w["joinery"], (width-2*frame)/n-.003, height-frame)
        if leaf:
            panel, tall = ("joinery", leaf), False
    return head, n, panel, w.get("beside", "none"), over, tall


def _shade(w, width, kind, seed):
    form = "drop" if width < 1.65 or seed % 4 == 1 else "folding"
    if kind == "window" and seed % 3 == 1:
        form = "roller"
    out = w.get("extension", (1, .82, 1, .37, 1, .95, 0, .68, 1, .18, 1, .44)[seed])
    return w.get("shade", form), (0 if out == 0 else 1 if out < .5 else 2 if out < .9 else 3)


def _faces(b, groups, fixed, shared, pinned=()):
    spec = K.spec(b.kind, *ST._style_of(b))
    det = {**spec["details"], **b.details}
    words, choices = {}, {}
    edited = set()
    for path in b.edits:
        if path.startswith("openings/"):
            edited.add(path.split("/")[1])
    out = []
    directions = {}
    care = B.CARE.index(b.care) if b.care in B.CARE else 1
    life = spec.get("life", {})
    awning = L.WHAT["awning"][2][care]*life.get("awning", 1) if spec["use"] in ("home", "shop") else 0
    close = L.WHAT["shutters closed"][2][care]*life.get("shutters closed", 1)
    number = B.number_of(b)
    extended = b.made.get("varied")
    if extended:
        from .building_pieces import life, roof_parts, shell, shops, windows
        sections = shell.constructions(b)
        facade = None
    for p in b.parts:
        for i, wall in enumerate(p.walls):
            if wall.role != "front":
                continue
            # A projecting gable is part of the same view as the door behind it.
            # Corner houses still have separate views onto the two pavements.
            a, c = B.wall_edges(p)[i]
            angle = round(math.atan2(c[1]-a[1], c[0]-a[0]), 5)
            f = directions.get(angle)
            if f is None:
                f = directions[angle] = _Face(b, p, i, groups, fixed)
                out.append(f)
            roof = p.roof
            f.put("outline", (len(p.heights), det.get("form"), det.get("ground"), det.get("bands")))
            outline = f.layers.setdefault("layout", [])
            slots = B.openings(b, p, i)
            fitted, options = {}, {}
            if extended and spec["use"] in ("home", "farm", "shop"):
                holes = [(q, q.slot(p.id, i), ST.piece(b, q.letter)) for q in slots]
                options = windows.select(b, holes)
                fitted = {key: w for q, key, w in holes}
            if b.edits:
                edited.update(q.letter for q in slots if q.slot(p.id, i) in b.edits)
            for q in slots:
                ch, kind = q.letter, q.kind
                slot = q.slot(p.id, i)
                o = b.openings[ch]
                if slot in fitted:
                    w = fitted[slot]
                else:
                    if ch not in words:
                        words[ch] = ST.piece(b, ch)
                    w = words[ch]
                width, height = round((q.u1-q.u0)/.05)*.05, o.h
                outline.append((q.storey, q.bay, kind))
                src = spec["openings"].get(ch, {})

                def add(family, keys, describe):
                    layer = family.split()[0]
                    name = (ch, layer)
                    if name not in choices:
                        opts = [] if fixed or ch in edited else G.shape_choices(src, w, keys)
                        if layer == "entrance" and slot in options and not fixed and ch not in edited:
                            opts = (opts or [{}]) + [{"joinery": k} for k in options[slot]]
                        move = None
                        if opts:
                            group = groups.get(layer)
                            if group is None:
                                move = _Choice(opts)
                            elif (group, layer) not in pinned:
                                # Different shapes, e.g. a later replacement, never take one another's choices.
                                key = (group, name, tuple(tuple(opt.items()) for opt in opts))
                                move = shared.setdefault(key, _Choice(opts))
                            if move:
                                move.targets.append(o.words)
                        choices[name] = move
                    move = choices[name]
                    if move:
                        f.put(family, [describe({**w, **patch}) for patch in move.options], move)
                    else:
                        f.put(family, describe(w))

                if kind == "window":
                    if w.get("box"):
                        box = w["box"]
                        add("bay", ("glass", "apron"), lambda v: (box.get("form"), box.get("roof"),
                                                                  v.get("apron"), _window(v, width)))
                    elif slot in options and ch not in edited:
                        # Keep a storey's windows together, including both halves of a shared design.
                        layer = f"window {q.storey}"
                        key = f"{q.storey}/{ch}"
                        group = groups.get("window")
                        name = (key, tuple(options[slot]))
                        if name not in choices:
                            move = None
                            if not fixed and (group, "window") not in pinned:
                                opts = [{}] + [{key: k} for k in options[slot]]
                                move = _Choice(opts)
                                if group is not None:
                                    move = shared.setdefault((group, "division", name), move)
                                move.targets.append(b.made["divisions"])
                            choices[name] = move
                        move = choices[name]
                        current = _window(w, width)
                        if move:
                            shapes = [_window({**w, "division": k}, width) for k in options[slot]]
                            f.put(layer, [current, *shapes], move)
                        else:
                            f.put(layer, current)
                    else:
                        add(f"window {q.storey}", ("leaves", "bars", "bars_across", "glass", "head", "lintel", "surround"),
                            lambda v: _window(v, width))
                elif kind in ("door", "gate"):
                    add("entrance", ("head", "over", "panel", "beside", "leaves"),
                        lambda v: (kind, _entry(v, width, height)))
                elif kind == "balcony":
                    if extended and p.id == "main":
                        # Use the same support clearance and joined-deck rules as the drawing.
                        if facade is None:
                            from . import building_draw
                            facade = building_draw._House(b, building_draw.LIGHT)
                            shell.Shell(facade, p)
                        w = facade.words(ch)
                    balcony = w.get("balcony", {})
                    form = balcony.get("form", "French")
                    support = w.get("_support") if balcony.get("d", 0) >= .52 and width >= 1 else None
                    f.put("balcony", (form, support) if support else form)
                    rail = balcony.get("rail", w.get("rail", "none"))
                    if rail != "none":
                        guard = w.get("_guard") if rail in ("bars", "ornate") else None
                        f.put("rail", (rail, guard) if guard else rail)
                shutter = w.get("shutters", "none")
                thing = b.things.get(slot)
                if shutter != "none" and kind in ("window", "balcony"):
                    if shutter == "roller":
                        state = "down" if B.place_number(number, slot+"/shutter") > .75 else "up"
                    else:
                        shut = thing == "shutters closed" if thing is not None else (
                            kind == "window" and B.place_number(number, slot+"/shutters") < min(.97, close))
                        state = ("half" if B.place_number(number, slot+"/shutter") < .3 else "closed") if shut else "open"
                        if shut:
                            thing = "shutters closed"
                    # Never create variety by taking away an occupied place.
                    if isinstance(src.get("shutters"), dict) and "none" in src["shutters"]:
                        f.put("shutters", (shutter, state))
                    else:
                        add("shutters", ("shutters",), lambda v: (v["shutters"], state))
                if (thing is None and awning and kind == "window" and not w.get("box") and q.storey >= 0
                        and B.place_number(number, slot+"/window") < min(.97, awning)):
                    thing = "awning"
                shade = w.get("over") == "awning" or thing == "awning" and w.get("over", "none") == "none"
                if kind == "shop" or shade:
                    seed = int(12*B.place_number(B.number_of(b), slot))
                    if kind == "shop":
                        hand = q.bay*2 + 1 - len(wall.rows[q.storey]) if 0 <= q.storey < len(wall.rows) else 0
                        hand = (hand > 0) - (hand < 0)
                        floor = life.shop_floor(w, q.z0) if extended else 0

                        def shop(v):
                            head = v.get("head", "flat")
                            entry = v.get("opens") == "leaf" or head != "flat" and q.z0 < .35
                            if extended:
                                if shops.entry(v, floor):
                                    return hand, True, head, v.get("leaves", 1)
                                return hand, False, head, shops.section(v, width, floor), v.get("stock")
                            return hand, entry, head, v.get("leaves", 1), q.z0 < .2, q.z0 < .4, None if entry else seed % 2
                        add("shop", ("head", "leaves"), shop)
                        a, c = B.wall_edges(p)[i]
                        if (q.storey == 0 and p is b.parts[0] and len(b.parts) == 1 and
                                w.get("opens") != "leaf" and q.u1-q.u0 >= 2.4 and b.plot.get("front", 0) >= 4.3
                                and c[0]-a[0] > .95*math.dist(a, c)):
                            if extended:
                                if (not shops.entry(w, floor) and shops.section(w, width, floor) not in ("centre", "lobby")
                                        and b.plot.get("fence", "none") == "none" and w.get("stock") != "paper"):
                                    f.put("terrace", (hand, life.terrace_choice(w["frontage"], slot, w)))
                            else:
                                which = (seed*7+3) % 10
                                f.put("terrace", (hand, "stacked" if not which % 5 else 1 + (round(q.u1-q.u0, 2) >= 4.12), which % 2))
                    if shade:
                        form, reach = _shade(w, width, kind, seed)
                        if b.style == "nl_thirties" and seed % 3 == 0:
                            form = w.get("shade", "hood")
                        name = (ch, "shade")
                        if name not in choices:
                            kinds = ["drop"]
                            if width >= 1.65:
                                kinds.append("folding")
                            if kind == "window":
                                kinds.append("roller")
                            if b.style == "nl_thirties":
                                kinds.append("hood")
                            opts = [{}] + [{"shade": x} for x in kinds]
                            move = None
                            if not (fixed or ch in edited or "shade" in groups or slot in b.things or extended and "shade" in w):
                                move = _Choice(opts)
                                move.targets.append(o.words)
                            choices[name] = move
                        move = choices[name]
                        if move:
                            f.put("shade", [(opt.get("shade", form), reach) for opt in move.options], move)
                        else:
                            f.put("shade", (form, reach))

            if p is b.parts[0] and i == 0 and b.plot.get("front", 0) >= .8 and b.plot.get("fence", "none") != "none":
                word = b.plot["fence"]
                others = [x for x, share in spec["fence"].items() if share and x not in ("none", word)]

                def boundary(word):
                    if extended and word in ("timber", "hedge", "low wall", "iron"):
                        return word, sections.get("boundary")
                    return word

                if others and not fixed and "plot/fence" not in b.edits and "fence" not in groups:
                    move = _Choice([{"fence": x} for x in [word, *others]])
                    move.targets.append(b.plot)
                    f.put("fence", [boundary(v) for v in (word, *others)], move)
                else:
                    f.put("fence", boundary(word))
            base = (roof.type, i in roof.ends, tuple(d["form"] for d in roof.dormers if d["wall"] == i),
                    len(roof.chimneys), det.get("chimney_top") if roof.chimneys else None)
            if extended and p.id == "main":
                fittings = tuple(roof_parts.terminal(b, f"{p.id}/chimney/{k}") for k in range(len(roof.chimneys)))
                dormers = tuple(roof_parts.brow(b, d, k) for k, d in enumerate(roof.dormers) if d["wall"] == i)
                covering = p.looks.get("roof") or b.looks.get("roof", "")
                base += (fittings, dormers, roof_parts.covering(b, covering.partition(" ")[0]))
                if i not in roof.ends and det.get("eaves") != "none":
                    pipe = det.get("downpipes") != "none" and not p.on and p.body == "walls" and math.dist(a, c) >= 2.2
                    base += (roof_parts.trough(b), roof_parts.drop(b, i) if pipe else None)
            if "roof" not in choices:
                opts = [] if fixed or "details/eaves" in b.edits else G.shape_choices(spec["details"], det, ("eaves",))
                choices["roof"] = _Choice(opts) if opts and "roof" not in groups else None
                if choices["roof"]:
                    choices["roof"].targets.append(b.details)
            move = choices["roof"]
            if move:
                f.put("roof", [(*base, opt["eaves"], det.get("downpipes")) for opt in move.options], move)
            else:
                f.put("roof", (*base, det.get("eaves"), det.get("downpipes")))
    return out


def describe(b):
    """Comparison keys by front, suitable for counts before or after a plan."""
    return {f.place[-2:]: {k: tuple(v) for k, v in f.layers.items()} for f in _faces(b, {}, True, {})}


def _links(faces, by_house, runs):
    """Distances in plan, including opposite pavements. A wide plot still has a next door."""
    links = {}
    grid = defaultdict(list)
    for f in faces:
        x, y = f.xy
        i, j = math.floor(x/RADIUS), math.floor(y/RADIUS)
        for u in range(i-1, i+2):
            for v in range(j-1, j+2):
                for g in grid.get((u, v), ()):
                    if f.b is not g.b and math.dist(f.xy, g.xy) < RADIUS:
                        links[g, f] = False
        grid[i, j].append(f)
    for run in runs:
        run = list(run)
        if any(id(b) not in by_house for b in run):
            raise B.BuildingError("A pavement contains a building outside this plan.")
        for a, b in zip(run, run[1:]):
            if a is b or not by_house[id(a)] or not by_house[id(b)]:
                continue
            pair = min(product(by_house[id(a)], by_house[id(b)]), key=lambda ab: math.dist(ab[0].xy, ab[1].xy))
            g, f = sorted(pair, key=lambda x: x.place)
            links[g, f] = True
    return links


def _shop_fronts(faces, links):
    """Choose handed shop plans before fittings. A table must stay occupied.
    The two legal layouts may give different close fittings at their slots."""
    neighbours = defaultdict(list)
    for (a, b), side in links.items():
        if "shop" in a.layers and "shop" in b.layers:
            neighbours[b].append((a, side))
            if b.fixed or b.b.edits:
                neighbours[a].append((b, side))
    for f in faces:
        if f not in neighbours or f.fixed or f.groups:
            continue

        def cost(layers):
            n = 0
            for other, adjacent in neighbours[f]:
                if adjacent:
                    for k in ("terrace", "shop", "shade"):
                        if k in layers and layers[k] == other.layers.get(k):
                            n += 1
                n += layers == other.layers
            return n

        before = cost(f.layers)
        if not before or not G.shop_ends(f.b):
            continue
        rows = f.b.parts[0].walls[0].rows
        rows[0] = rows[0][::-1]
        alt = _faces(f.b, f.groups, False, {})[0]
        if (cost(alt.layers) < before and
                [x[1] for x in alt.layers.get("terrace", ())] == [x[1] for x in f.layers.get("terrace", ())]):
            f.layers, f.moves = alt.layers, alt.moves
            f.b.made.update(planned=True, shop_end=True)
        else:
            rows[0] = rows[0][::-1]


def _common(a, b, family):
    group = a.groups.get(family)
    return group is not None and group == b.groups.get(family)


def _cost(move):
    adjacent = whole = 0
    for a, b, keys, near in move.edges:
        for k in keys:
            adjacent += a.layers[k] == b.layers[k]
        if near:
            whole += a.layers == b.layers
    return adjacent, whole


def _choose(move):
    best = _cost(move)
    if best == (0, 0):
        return
    chosen = old = move.index
    for i in range(len(move.options)):
        if i != old:
            move.set(i)
            cost = _cost(move)
            if cost < best:
                chosen, best = i, cost
                if best == (0, 0):
                    break
    move.set(chosen)


def _repair(a, b, layer):
    """Try local combinations. Only accept a change if every displaced
    match can be cleared too. Bound the work on a saturated street."""
    remaining = 64
    changed = {}

    def visit(todo):
        nonlocal remaining
        while todo:
            x, y, key = todo[0]
            if (x.layers == y.layers if key == "front" else x.layers[key] == y.layers[key]):
                break
            todo = todo[1:]
        else:
            return True
        if len(changed) >= 5:
            return False
        for face in (y, x):
            lists = face.moves.values() if key == "front" else (face.moves.get(key, ()),)
            for options in lists:
                for move in options:
                    if move in changed:
                        continue
                    old = changed[move] = move.index
                    for i in range(len(move.options)):
                        if not remaining:
                            break
                        if i == old:
                            continue
                        remaining -= 1
                        move.set(i)
                        if (x.layers == y.layers if key == "front" else x.layers[key] == y.layers[key]):
                            continue
                        conflicts = []
                        for left, right, keys, near in move.edges:
                            for k in keys:
                                if left.layers[k] == right.layers[k]:
                                    conflicts.append((left, right, k))
                            if near and left.layers == right.layers:
                                conflicts.append((left, right, "front"))
                        if visit(conflicts + todo[1:]):
                            return True
                    move.set(changed.pop(move))
        return False

    visit([(a, b, layer)])


def _solve(faces, edges):
    # Choose the least flexible layers first. This leaves the most ways
    # to avoid a whole-front repeat after e.g. a two-way fence decision.
    moves = {}
    for f in faces:
        for move in sorted((m for options in f.moves.values() for m in options), key=lambda m: len(m.options)):
            moves.setdefault(move, f)
    for a, b, keys, near in edges:
        affected = {}
        for f in (a, b):
            for family, options in f.moves.items():
                if family in keys or near:
                    for move in options:
                        layers = affected.setdefault(move, [])
                        if family in keys and family not in layers:
                            layers.append(family)
        for move, layers in affected.items():
            move.edges.append((a, b, layers, near))
    # Future fronts with a choice can still adapt. Fixed neighbours on
    # either side count from the start. Revisit with both sides in view.
    for move, here in moves.items():
        all_edges = move.edges
        move.edges = [(a, b, keys, near) for a, b, keys, near in all_edges
                      if b.place <= here.place or not b.moves or
                      keys and not any(b.moves.get(k) for k in keys)]
        _choose(move)
        move.edges = all_edges
    for move in reversed(moves):
        _choose(move)
    for a, b, keys, near in edges:
        for k in keys:
            if a.layers[k] == b.layers[k] and (k in a.moves or k in b.moves):
                _repair(a, b, k)
        if near and a.layers == b.layers:
            _repair(a, b, "front")
    for move in moves:
        move.apply()
        move.edges.clear()


def plan(buildings, *, runs=(), fixed=(), groups=(), audit=False):
    """Plan new houses in place. Runs list physical neighbours in pavement order.
    Pass all touching streets/tiles together. Fixed houses are read-only context.
    groups contains (families, buildings) for known shared construction.
    Return every exception and exhausted choice, with both locations in metres.
    """
    bs = {id(b): b for b in buildings}.values()
    pinned = {id(b) for b in fixed}
    known = defaultdict(dict)
    for n, (layers, members) in enumerate(groups):
        for layer in layers:
            if layer not in FAMILIES:
                raise B.BuildingError(f"Unknown shared building layer {layer!r}.")
            for b in members:
                known[id(b)][layer] = n
    by_house, shared = {}, {}
    pinned_layers = set()
    for b in bs:
        spec = K.spec(b.kind, *ST._style_of(b))
        same = known[id(b)]
        if "design" in b.made and spec["alike"]:
            own = spec.get("own", ())
            layers = STRUCTURE.difference(own) | {k[6:] for k in own if k.startswith("share/")}
            for layer in layers:
                same.setdefault(layer, (b.style, b.kind, b.made["design"]))
        if not b.made or "growth" in b.more:
            pinned.add(id(b))
        if id(b) in pinned:
            pinned_layers.update((group, layer) for layer, group in same.items())
    for b in bs:
        by_house[id(b)] = _faces(b, known[id(b)], id(b) in pinned, shared, pinned_layers)
    faces = sorted((f for fs in by_house.values() for f in fs), key=lambda f: f.place)
    links = _links(faces, by_house, runs)
    if not audit and any("shop" in f.layers for f in faces):
        _shop_fronts(faces, links)
    edges = []
    intentional = []
    for (a, b), side in sorted(links.items(), key=lambda item: (item[0][1].place, item[0][0].place)):
        d = math.dist(a.xy, b.xy)
        keys = []
        if side:
            for k in a.layers:
                if k not in b.layers or k in ("outline", "layout"):
                    continue
                if _common(a, b, k.split()[0]):
                    intentional.append((a, b, d, k))
                else:
                    keys.append(k)
        near = (d < RADIUS and a.layers["layout"] == b.layers["layout"]
                and a.layers["outline"] == b.layers["outline"] and a.layers.keys() == b.layers.keys())
        if keys or near:
            edges.append((a, b, keys, near))
    if not audit:
        _solve(faces, edges)
        for f in faces:
            if any(move.index for options in f.moves.values() for move in options):
                f.b.made["planned"] = True
    # A shared choice may have moved to avoid a match at either end of the run.
    matches = [Repeat(k, b.place, a.place, d, "shared construction", True)
               for a, b, d, k in intentional if a.layers[k] == b.layers[k]]
    for a, b, keys, near in edges:
        for k in keys:
            if a.layers[k] == b.layers[k]:
                if a.b.edits or b.b.edits:
                    reason = "hand edits kept"
                elif a.fixed or b.fixed:
                    reason = "fixed context"
                elif k not in a.moves and k not in b.moves:
                    reason = "one compatible construction"
                else:
                    reason = "alternatives conflict with neighbours"
                matches.append(Repeat(k, b.place, a.place, math.dist(a.xy, b.xy), reason, False))
        if near and a.layers == b.layers:
            reason = "fixed fronts" if a.fixed and b.fixed else "no distinct combination found"
            matches.append(Repeat("front", b.place, a.place, math.dist(a.xy, b.xy), reason, False))
    return matches
