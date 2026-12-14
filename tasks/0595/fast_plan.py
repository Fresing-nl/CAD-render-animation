"""Study 0595: the 0104 planner with indexes instead of whole-list searches (same answers, scratch only).

Patches four places of tools/inventor/prototype/motion_plan.py that search every occurrence or every constraint per
item (children of a node, the leaves under it, a level's constraints, the DOF check)."""
import sys
from collections import defaultdict
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools", "inventor", "prototype"))
import motion_plan as mp
import numpy as np

_init = mp.Model.__init__


def _model_init(self, data):
    _init(self, data)
    self._kids = defaultdict(list)
    for p in self.live:
        self._kids[p[:-1]].append(p)
    self._leaves = {}
    self._by_asm = defaultdict(list)
    self._by_side = defaultdict(list)
    for c in self.items:
        self._by_asm[tuple(c.get("assembly", ()))].append(c)
        a, b = mp.side_path(c, "one"), mp.side_path(c, "two")
        self._by_side[a].append(c)
        if b != a:
            self._by_side[b].append(c)


def _children(self, path):
    return list(self._kids.get(path, ()))


def _leaves(self, path):
    r = self._leaves.get(path)
    if r is None:
        o = self.live.get(path)
        r = [path] if (o is not None and o["kind"] == "part") else [lf for c in self.children(path) for lf in self.leaves(c)]
        self._leaves[path] = r
    return r


_linit = mp.Level.__init__


def _level_init(self, model, path):
    self.model, self.path = model, path
    self.assemblies = [path]
    self.bodies = []
    self.own = None
    self.exact = set()
    self._collect(path)
    self.items = [c for a in self.assemblies for c in model._by_asm.get(a, ())]
    if any(mp.side_path(c, s) == path for c in self.items for s in ("one", "two")):
        self.own = len(self.bodies)
        self.bodies.append([path])
    self._node_body = {}
    for i, nodes in enumerate(self.bodies):
        if (self.own is not None and i == self.own) or i in self.exact:
            continue
        for n in nodes:
            self._node_body.setdefault(n, i)


def _body_of(self, p):
    if p == self.path:
        return self.own
    for i in self.exact:
        if self.bodies[i][0] == p:
            return i
    for k in range(len(p), 0, -1):
        i = self._node_body.get(p[:k])
        if i is not None:
            return i
    return None


def _check_dof(model, out):
    for p, o in model.live.items():
        dof = o.get("dof")
        if dof is None or o["kind"] != "part":
            continue
        mine_items = model._by_side.get(p, ())
        if not mine_items:
            continue
        rows = []
        for c in mine_items:
            if c.get("suppressed") or c["type"] in ("rotate_rotate", "rotate_translate"):
                continue
            if mp.side_path(c, "one") != mp.side_path(c, "two"):
                rows += [mp._shift(r, model.centre) for r in mp.constraint_rows(c, with_limited=True)[0]]
        mine = mp.free_twists(rows).shape[1]
        theirs = len(dof.get("translations", [])) + len(dof.get("rotations", []))
        if mine != theirs:
            out["notes"].append(f"check: {p[-1]} – Inventor counts {theirs} free motions, the file's constraints "
                                f"give {mine}: a constraint was read wrongly")


mp.Model.__init__ = _model_init
mp.Model.children = _children
mp.Model.leaves = _leaves
mp.Level.__init__ = _level_init
mp.Level.body_of = _body_of
mp._check_dof = _check_dof
