"""One parent → children map and one object → collections map per operation (task 0431, 0414 G3 / point 21).

Blender works ``ob.children``, ``ob.children_recursive`` and ``ob.users_collection`` out by looking at every object
(or collection) of the file, once per call: ~2.5 ms for ``children`` and ~0.7 ms for ``users_collection`` on an
11,000-part model (measured, ``tasks/0414/p21_children.py``). Asked per part, an operation grows with the square of
the part count. A ``Maps`` is made in one pass, the first time it is asked (~6 ms on 11,000 objects), and lives for
one operation only: it is never kept across edits – make a new one (or call ``forget``) after objects were made,
parented or linked.

Two ways to use it:

* hand a ``Maps()`` down (``maps.children(ob)``), or
* ``with tree_maps.operation():`` round the operation; inside it the module's ``children`` / ``children_recursive`` /
  ``collections`` ask the operation's maps, outside it they ask Blender (one call = one walk, as before).

The lists come in the order Blender gives them: children in the order of ``bpy.data.objects`` (as ``ob.children``),
``children_recursive`` depth first.
"""
from __future__ import annotations

from contextlib import contextmanager

import bpy

SCANS = [0]                    # + 1 per pass over the file (children or collections): the speed guard of the tests
_ACTIVE: list = []             # the maps of the operations under way (innermost last)


class Maps:
    """The maps of one operation, each made at its first use."""

    def __init__(self, reads: bool = False):
        self.reads = reads                      # the operation only looks: nothing is made or parented meanwhile
        self._kids: dict | None = None
        self._cols: dict | None = None

    def forget(self) -> None:
        """Objects were made, removed, parented or linked: the next question makes the maps again."""
        self._kids = None
        self._cols = None

    # -- children ------------------------------------------------------------
    def _children_map(self) -> dict:
        if self._kids is None:
            SCANS[0] += 1
            out: dict = {}
            for o in bpy.data.objects:
                p = o.parent
                if p is not None:
                    out.setdefault(p, []).append(o)
            self._kids = out
        return self._kids

    def children(self, ob) -> list:
        """``ob.children`` (a new list)."""
        return list(self._children_map().get(ob, ()))

    def children_recursive(self, ob) -> list:
        """``ob.children_recursive``: every object below ``ob``, depth first."""
        m = self._children_map()
        out: list = []
        todo = list(reversed(m.get(ob, ())))
        seen = set()
        while todo:
            o = todo.pop()
            if o in seen:
                continue
            seen.add(o)
            out.append(o)
            todo.extend(reversed(m.get(o, ())))
        return out

    # -- collections ---------------------------------------------------------
    def _collections_map(self) -> dict:
        if self._cols is None:
            SCANS[0] += 1
            out: dict = {}
            for c in bpy.data.collections:
                for o in c.objects:
                    out.setdefault(o, []).append(c)
            for sc in bpy.data.scenes:
                top = sc.collection
                for o in top.objects:
                    out.setdefault(o, []).append(top)
            self._cols = out
        return self._cols

    def collections(self, ob) -> list:
        """``ob.users_collection``: the collections ``ob`` is linked in, a scene's own collection too."""
        return list(self._collections_map().get(ob, ()))


@contextmanager
def operation(reads: bool = False):
    """The maps of one operation (``with tree_maps.operation() as maps:``). Nested: the inner one gets its own maps,
    so an inner step that made objects never reads an outer step's old map. ``reads``: the operation makes, removes and
    parents nothing, so the readers that otherwise make a map of their own may take this one (``reading``)."""
    m = Maps(reads)
    _ACTIVE.append(m)
    try:
        yield m
    finally:
        _ACTIVE.remove(m)


def reading() -> Maps:
    """The maps of the operation under way when it only looks (``operation(reads=True)``), else new ones."""
    m = active()
    return m if m is not None and m.reads else Maps()


def active() -> Maps | None:
    return _ACTIVE[-1] if _ACTIVE else None


def children(ob) -> list:
    m = active()
    return m.children(ob) if m is not None else list(ob.children)


def children_recursive(ob) -> list:
    m = active()
    return m.children_recursive(ob) if m is not None else list(ob.children_recursive)


def collections(ob) -> list:
    m = active()
    return m.collections(ob) if m is not None else list(ob.users_collection)
