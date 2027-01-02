"""Check this street. Temporary cards, no paths, pixels or Blender data. Only the accepted differences become hand rows."""
from __future__ import annotations

import math

from . import world_edits as E, world_rules

OPTIONS = {
    "levels": tuple(range(1, 21)), "upper": tuple(range(13)), "ground": tuple(range(13)),
    "door": ("left", "centre", "right", "none"), "wall": ("brick", "render", "concrete", "boards"),
    "colour": ("red", "brown", "yellow", "cream", "white", "blue", "grey", "dark"),
    "roof": ("gable", "peak", "hip", "flat"), "cap": ("dark", "red", "brown", "black"), "dormers": tuple(range(5)), "shop": (False, True),
}
FAMILIES = {"render": "render_smooth", "boards": "boards_upright"}
OPENINGS = {"ground", "upper", "door", "shop"}
MEASURED = {"levels": ("storeys", "eaves"), "roof": ("roof", "pitch", "roof_look"), "cap": ("roof_look",),
            "wall": ("walls",), "colour": ("walls",), "dormers": ("pitch", "roof"), "door": ("windows",),
            "ground": ("windows",), "upper": ("windows",), "shop": ("windows", "shop")}


def _pattern(lines):
    ground = lines[0]
    pos = ground.find("D")
    door = "none" if pos < 0 else "left" if pos == 0 and len(ground)>1 else "right" if pos == len(ground)-1 and pos else "centre"
    return dict(door=door, ground=sum(c not in "D-" for c in ground), shop="S" in ground,
                upper=sum(c != "-" for c in lines[1]) if len(lines)>1 else 0)


def _mapped(p, edge, walls, levels):
    """The actual mapped bays, seen from outside. Bare shells have no observed windows."""
    a, b = edge[2:]
    for start, end, bays in walls.get(p.refs["rooms"][0], ()):
        reverse = math.dist(a, end) < .05 and math.dist(b, start) < .05
        if not reverse and (math.dist(a, start) >= .05 or math.dist(b, end) >= .05):
            continue
        lines = [[] for _ in range(levels)]
        for u, width, z, top, kind in bays:
            i = min(levels-1, max(0, int(z*levels / max(1, p.values["eaves"]))))
            lines[i].append((1-u if reverse else u, "D" if kind == "door" else "W"))
        return ["".join(c for _, c in sorted(line)) or "-" for line in lines]
    return ["-"]*levels


class Card:
    def __init__(self, p, v, walls, rules):
        self.piece = p
        self.side = p.front[0]
        self.edge = next(w for w in p.walls if w[0] == self.side)
        self.width = math.dist(*self.edge[2:])
        self.roofs = rules.roofs_of(p)
        family, _, colour = v.get("walls", "").partition(" ")
        self.old = v
        self.lines = world_rules.wall_rows(p, v).get(self.side) or _mapped(p, self.edge, walls, v["storeys"])
        self.original = dict(levels=v["storeys"], **_pattern(self.lines),
                             wall=next((k for k, f in FAMILIES.items() if f == family), family or "unknown"),
                             colour=colour.split()[0] if colour else "unknown", roof="peak" if v.get("gable_end", {}).get(self.side) and v["roof"] == "gable" else v["roof"],
                             cap=v.get("roof_look", "").partition(" ")[2] or "unknown",
                             dormers=v.get("dormers", {}).get(self.side, 0))
        self.known = {k for k, names in MEASURED.items() if any(p.sources.get(f) in E.KNOWN for f in names)}
        self.reset()

    def reset(self):
        self.values = self.original.copy()
        self.confirmed = {}
        self.confidence = {}

    def set(self, field, value):
        if field not in OPTIONS or type(value) is not type(OPTIONS[field][0]) or value not in OPTIONS[field]:
            raise ValueError("Choose a value from the card.")
        if field == "roof" and ("gable" if value == "peak" else value) not in self.roofs:
            raise ValueError("That roof does not fit this outline.")
        self.values[field] = value
        self.confidence.pop(field, None)
        if field == "roof" and value != "gable":
            self.values["dormers"] = 0
            self.confidence.pop("dormers", None)

    @property
    def changed(self):
        return {k for k, v in self.values.items() if v != self.original[k]}

    def pending(self):
        return sorted(k for k in self.changed & self.known if self.confirmed.get(k) != self.values[k])

    def confirm(self):
        self.confirmed = self.values.copy()

    def pattern(self):
        v = self.values
        lines = list(self.lines[:v["levels"]])
        while len(lines) < v["levels"]:
            lines.append("W"*v["upper"] or "-")
        if self.changed & {"ground", "door", "shop"}:
            row = ("S" if v["shop"] else "W") * v["ground"]
            if v["door"] != "none":
                # A blank bay keeps a door on the selected side even without a window.
                if v["door"] == "centre" and len(row) % 2:
                    row += "-"
                elif v["door"] != "centre" and not row:
                    row = "-"
                i = {"left": 0, "centre": len(row)//2, "right": len(row)}[v["door"]]
                row = row[:i] + "D" + row[i:]
            lines[0] = row or "-"
        if "upper" in self.changed:
            lines[1:] = ["W"*v["upper"] or "-"]*(v["levels"]-1)
        return lines

    def edits(self):
        v, dirty = self.values, self.changed
        if self.pending():
            raise ValueError("Confirm the map values first.")
        if "levels" in dirty:
            yield "storeys", v["levels"], ""
        if "roof" in dirty:
            yield "roof", "gable" if v["roof"] == "peak" else v["roof"], ""
            if v["roof"] in ("peak", "gable") or self.original["roof"] == "peak":
                yield "gable_end", v["roof"] == "peak", self.side
        if "cap" in dirty or "roof" in dirty and v["cap"] in OPTIONS["cap"]:
            yield "roof_look", ("sheet " if v["roof"] == "flat" else "tiles_pan ") + v["cap"], ""
        if dirty & {"wall", "colour"}:
            family = FAMILIES.get(v["wall"], v["wall"])
            yield "walls", family + (" " + v["colour"] if v["colour"] != "unknown" else ""), ""
        if dirty & OPENINGS or "levels" in dirty and any(s != "-" for s in self.lines):
            if v["shop"] and not v["ground"]:
                raise ValueError("Give the shop at least one display window.")
            if v["levels"] == 1 and "upper" in dirty and v["upper"]:
                raise ValueError("Add another level for the upper windows.")
            if self.old.get("shop", {}).get(self.side):
                yield "shop", False, self.side
            yield "windows", self.pattern(), self.side
        if "dormers" in dirty:
            if v["dormers"] and (v["roof"] != "gable" or self.width < 1.8*v["dormers"]):
                raise ValueError("Dormers need a gable roof and 1.8 m of front each.")
            yield "dormers", v["dormers"], self.side


def cards(book, layer, ws):
    laid = E.lay(book, layer)
    by_edge = {frozenset((w.a, w.b)): w for w in ws.walls}
    walls = {}
    for r in ws.rooms:
        for a, b in zip(r.nodes, r.nodes[1:] + r.nodes[:1]):
            w = by_edge.get(frozenset((a, b)))
            if w and w.more.get("place_bays"):
                walls.setdefault(r.id, []).append((ws.nodes[w.a], ws.nodes[w.b], w.more["place_bays"]))
    streets = {p.street for p in book if p.kind == "building" and p.front and p.front[0]}
    out = []
    for street in sorted(streets):
        for _, _, _, p in book.along(street, kinds=("building",)):
            if p.street == street and p.front and p.front[0] and p.name not in laid.gone and len(p.refs["rooms"]) == 1:
                out.append(Card(p, laid.values(p.name), walls, laid.rules))
    return out


def batch(book, layer, cards, run):
    """Validate all the rows before modifying the layer. The caller owns a fresh copy."""
    laid = E.lay(book, layer)
    rows = []
    for c in cards:
        if not c.changed:
            continue
        p = book.piece(c.piece.name)
        if p is None or p.front != c.piece.front or p.walls != c.piece.walls or p.values != c.piece.values:
            raise ValueError("The map changed. Open the street again.")
        edits = list(c.edits())
        changes = {}
        for field, value, side in edits:
            changes[field] = {side: value} if side else value
            rows.append(E.make_row(book, laid, p.name, field, value, "Check this street", "hand", "sure", "hand", side))
        now = E._follow(p, {**laid.changed.get(p.name, {}), **changes})
        fault = laid.rules.building_fault(p, {k: v for k, v in now.items() if v is not None})
        if fault:
            raise ValueError(fault[2])
    return layer.add(rows, run, {"ask": "Check this street"})
