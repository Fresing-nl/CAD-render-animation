"""Task 1021a: a sample place's map changed a little at a time, the way real maps change – with the true origin of every thing kept
in a tag of its own, so a test can say which name must have stayed."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import make_test_places as made  # noqa: E402

from fresing_render.core import mapdata, real_place, terrain, world_edits as WE  # noqa: E402

TRUTH = "fr:truth"


class Changing:
    """The map of a sample place; ``change()`` makes one small change by chance."""

    def __init__(self, name: str, seed: int = 1):
        self.name, self.r = name, random.Random(seed)
        d = json.loads((made.FOLDER / f"{name}.json").read_text(encoding="utf-8"))
        self.nodes = {e["id"]: e for e in d["elements"] if e["type"] == "node"}
        self.ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
        self.rels = [e for e in d["elements"] if e["type"] == "relation"]
        self.head = {k: v for k, v in d.items() if k != "elements"}
        for kind, all_ in (("way", self.ways.values()), ("relation", self.rels), ("node", self.nodes.values())):
            for e in all_:
                if e.get("tags"):
                    e["tags"][TRUTH] = f"{kind[0]}{e['id']}"
        self.next = 900_000
        self.in_rel = {m["ref"] for e in self.rels for m in e["members"]}
        self.removed: set = set()

    def data(self) -> dict:
        els = [*self.nodes.values(), *self.ways.values(), *self.rels]
        self.r.shuffle(els)                                # (the order of a file says nothing)
        return {**self.head, "elements": els}

    def _id(self) -> int:
        self.next += 1
        return self.next

    def _way(self, tag: str):
        got = [w for w in self.ways.values() if tag in w.get("tags", {}) and w["id"] not in self.in_rel]
        return self.r.choice(got) if got else None

    def change(self) -> str:
        r = self.r
        what = r.choice(("node", "node", "node", "id", "id", "id_street", "take", "add", "tag", "corner", "split", "name"))
        if what == "node":
            n = r.choice(list(self.nodes.values()))
            n["lat"] += r.uniform(-4e-6, 4e-6)             # up to 0.45 m
            n["lon"] += r.uniform(-4e-6, 4e-6)
        elif what in ("id", "id_street"):
            w = self._way("building" if what == "id" else "highway")
            if w is not None:
                self.ways.pop(w["id"])
                w["id"] = self._id()
                self.ways[w["id"]] = w
        elif what == "take":
            w = self._way("building")
            if w is not None:
                self.removed.add(w["tags"][TRUTH])
                self.ways.pop(w["id"])
        elif what == "add":
            lat, lon = made.LAT + r.uniform(-1.5e-3, 1.5e-3), made.LON + r.uniform(-1.5e-3, 1.5e-3)
            ids = []
            for a, b in ((0, 0), (0, 9e-5), (7e-5, 9e-5), (7e-5, 0)):
                n = {"type": "node", "id": self._id(), "lat": lat + a, "lon": lon + b}
                self.nodes[n["id"]] = n
                ids.append(n["id"])
            i = self._id()
            self.ways[i] = {"type": "way", "id": i, "nodes": [*ids, ids[0]], "tags": {"building": "yes", TRUTH: f"new{i}"}}
        elif what == "tag":
            w = self._way("building")
            if w is not None:
                w["tags"].update(r.choice(({"building:levels": str(r.randint(1, 5))}, {"roof:shape": "flat"}, {"building": "house"},
                                           {"start_date": "1931"}, {"addr:housenumber": "7"})))
        elif what == "name":
            w = self._way("highway")
            if w is not None:
                w["tags"]["name"] = f"Changed Street {self._id()}"
        elif what in ("corner", "split"):
            w = self._way("building" if what == "corner" else "highway")
            if w is None:
                return what
            k = r.randrange(len(w["nodes"]) - 1) if what == "corner" else len(w["nodes"]) // 2
            if what == "corner":
                a, b = (self.nodes[n] for n in w["nodes"][k:k + 2])
                n = {"type": "node", "id": self._id(), "lat": (a["lat"] + b["lat"]) / 2, "lon": (a["lon"] + b["lon"]) / 2}
                self.nodes[n["id"]] = n
                w["nodes"].insert(k + 1, n["id"])
            elif 1 <= k < len(w["nodes"]) - 1:
                i = self._id()
                self.ways[i] = {"type": "way", "id": i, "nodes": w["nodes"][k:], "tags": dict(w["tags"])}
                w["nodes"] = w["nodes"][:k + 1]
        return what

    def book(self, known=None):
        """(the place, its map, its book)."""
        m = mapdata.read(json.dumps(self.data()).encode())
        side = made.SIZE[self.name]
        t = terrain.Terrain.new(side, side, 1.0)
        X, Y = t.grid(t.whole())
        pl = real_place.make(m, made.LAT, made.LON, side, step=1.0, ground=made.ground(self.name, X, Y))
        return pl, m, WE.catalogue(pl, m, known)

    @staticmethod
    def truth(m, book) -> dict:
        """{(kind of piece, origin): names}."""
        of = {th.id: th.tags.get(TRUTH, "") for th in m.things}
        out: dict = {}
        for p in book:
            fam = "land" if p.kind in ("trees", "yard", "ground") else p.kind
            for w in {of.get(w, "") for w in (p.ways or (p.thing,))} - {""}:
                out.setdefault((fam, w), set()).add(p.name)
        return out


def place(name: str):
    """(place, map, book) of a sample place as it is."""
    c = Changing(name)
    return c.book()


def houses(book, front: bool = True) -> list:
    return [p for p in book if p.kind == "building" and (p.front or not front) and len(p.walls) >= 4]
