"""Where an exploded view puts things (task 1000a): one place for the window, the film, the web page and the PDF.

**The rule.** While a view plays, a piece goes its own way and nothing else moves it: not the joint, cylinder or
mechanism that carries it. Each piece's place = where it stands without the view + its own offset + the offsets of the
sub-assemblies of the CAD file above it, each at its own share of the slider.

**Why it needs saying.** A part a joint carries hangs in Blender on the joint's empties, and those hang on the part the
joint sits on. When the view moves *that* part, the empties went along: a cylinder between two moving pins turned and
slid its rod sideways through its tube (0996d), a trolley got the way of the girder on top of its own. So the topmost
empty on each part (its **holder**) is moved back by what the view moves that part: the joints, cylinders and
mechanisms stand still, and their values, limits and drivers work as ever – at 0 % nothing is moved, so there is no jump
before or after the view.

* **Carried parts** (``fr_cad_parent``) are followed up through their empties, the targets of their constraints and of
  their drivers (a cylinder's rod pin sits on another part than its barrel) to the holders: one **chain** each.
* A chain goes along with the sub-assemblies that hold *all* of it (a whole crane that leaves takes its cylinders with
  it); only what the view does below that is taken away from the holders and given to the parts one by one.
* A piece of a **Realistic** view leaves along the way worked out in the CAD pose, turned as the piece itself stands: a
  rod leaves its tube along the tube also with the boom up. The other kinds spread in the CAD parent's frame.
* A screw that holds a holder does not turn out (it would turn the joint): it slides.

Everything is a sum of straight moves: ``Item.steps`` = [(vector added to the object's own location at 100 %, uid of the
piece whose move it is)] – each at that piece's own share of its way. The film writes them as keys, the window as a place.
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import build, logic

TINY = 1e-9                  # m: no move


class Item:
    """One object a view moves: ``steps`` = [(Vector, uid)], ``base`` = its matrix_basis at 0 %, ``spin`` = its turn
    (a fastener), ``uid`` = its key in the views' records, ``piece``: a piece of the plan (else a holder or a part that
    goes along with its sub-assembly)."""
    __slots__ = ("ob", "uid", "steps", "base", "spin", "piece", "holder")

    def __init__(self, ob, uid, steps, base, spin=None, piece=True, holder=False):
        self.ob, self.uid, self.steps, self.base = ob, uid, steps, base
        self.spin, self.piece, self.holder = spin, piece, holder

    def at(self, share) -> Matrix:
        """The object's matrix_basis with every piece at ``share(uid)`` (0 … 1) of its own way."""
        v = Vector((0.0, 0.0, 0.0))
        for d, uid in self.steps:
            v += d * share(uid)
        m = Matrix.Translation(v) @ self.base
        if self.spin is not None:
            from . import xviews
            m = m @ xviews.spun(self.spin, share(self.uid))
        return m


# ---------------------------------------------------------------------------
# the chains: what hangs on what
# ---------------------------------------------------------------------------

class Chain:
    """Carried parts and the holders they hang on. ``holders`` = [(empty, the model object it sits on or None)]."""
    __slots__ = ("carried", "holders")

    def __init__(self):
        self.carried, self.holders = [], []


def _is_model(ob) -> bool:
    return ob.get(build.PROP_KIND) in build.MODEL_KINDS


def _targets(ob):
    """The objects ``ob``'s constraints and drivers look at."""
    for c in ob.constraints:
        t = getattr(c, "target", None)
        if t is not None:
            yield t
    ad = ob.animation_data
    if ad is not None:
        for fc in ad.drivers:
            for v in fc.driver.variables:
                for t in v.targets:
                    if isinstance(t.id, bpy.types.Object) and t.id != ob:
                        yield t.id


def chains(carried) -> list:
    """The ``Chain`` of each group of ``carried`` parts that hang on the same empties."""
    of: dict = {}                         # empty's name -> its Chain
    out: list = []
    for part in carried:
        todo, seen, holders, met = [part.parent], set(), [], []
        while todo:
            e = todo.pop()
            if e is None or _is_model(e) or e.name in seen:
                continue
            seen.add(e.name)
            if e.name in of and of[e.name] not in met:
                met.append(of[e.name])
            up = e.parent
            if up is None or _is_model(up):
                holders.append((e, up))
            else:
                todo.append(up)
            todo.extend(t for t in _targets(e) if not _is_model(t))
        ch = met[0] if met else Chain()
        for other in met[1:]:
            ch.carried += other.carried
            ch.holders += other.holders
            out.remove(other)
            for k in [k for k, v in of.items() if v is other]:
                of[k] = ch
        if not met:
            out.append(ch)
        ch.carried.append(part)
        have = {h.name for h, _p in ch.holders}
        ch.holders += [(h, p) for h, p in holders if h.name not in have]
        for name in seen:
            of[name] = ch
    return out


# ---------------------------------------------------------------------------
# the places of one view
# ---------------------------------------------------------------------------

def _rot(ob) -> Matrix:
    return logic.world(ob).to_3x3()


def turn_of(kind: str, ob) -> Matrix:
    """The 3 x 3 matrix that turns an offset of ``ob`` (its CAD parent's frame in the CAD pose) into the world as it goes
    now: the CAD parent's turn; in a Realistic view a carried part's own (a rod leaves its tube along the tube)."""
    from . import xviews
    if kind == "REALISTIC" and isinstance(ob.get(build.PROP_CAD_PARENT), bpy.types.Object):
        return _rot(ob) @ xviews.cad_local(ob).to_3x3().inverted_safe()
    lp = build.logical_parent(ob)
    return _rot(lp) if lp is not None else Matrix.Identity(3)


def items(mdl, kind: str, plan: dict, spins: dict, natural=None, only: str | None = None, kinds=None) -> list:
    """The ``Item``s of a view's ``plan`` ({uid: (offset, why)}) and ``spins``: its pieces, the holders
    the view must not move and the carried parts that go along with a sub-assembly. ``natural(ob)`` = the matrix_basis
    a holder or such a part has without a view (default: what it has now). ``only`` = what piece ``only`` changes.
    ``kinds`` = {uid: kind} of the pieces an earlier view of another kind moved (``Left``)."""
    from . import xviews
    by = mdl.by_uid
    carried = mdl.carried()
    moving = {uid: Vector(o) for uid, (o, _w) in plan.items() if Vector(o).length > TINY}
    natural = natural or (lambda ob: ob.matrix_basis.copy())
    todo: dict = {}                        # what the chains change: object name -> Item
    turned = set()                         # uids of the parts a holder sits on (they do not turn out)
    if carried and moving:
        ways: dict = {}

        def way(uid):
            if uid not in ways:
                ways[uid] = turn_of((kinds or {}).get(uid, kind), by[uid]) @ moving[uid]
            return ways[uid]

        def over(ob) -> list:
            """The pieces of the plan ``ob`` goes along with (itself first)."""
            out = []
            while ob is not None:
                u = xviews.uid_of(ob)
                if u in moving and u in by:
                    out.append(u)
                ob = build.logical_parent(ob)
            return out

        for ch in chains(carried):
            groups = [over(p) for _h, p in ch.holders] + [over(build.logical_parent(c)) for c in ch.carried]
            common = set(groups[0]).intersection(*groups[1:]) if groups else set()
            for (h, p), g in zip(ch.holders, groups):
                mine = [u for u in g if u not in common]
                if p is None or not mine or (only is not None and only not in mine):
                    continue
                inv = (_rot(p) @ h.matrix_parent_inverse.to_3x3()).inverted_safe()
                steps = [(inv @ -way(u), u) for u in mine]
                turned.add(xviews.uid_of(p))
                todo[h.name] = Item(h, h.name, steps, natural(h), piece=False, holder=True)
            for c, g in zip(ch.carried, groups[len(ch.holders):]):
                cu = xviews.uid_of(c)
                own = [cu] if cu in moving else []
                mine = own + [u for u in g if u not in common]
                if not mine or (only is not None and only not in mine):
                    continue
                inv = (_rot(c.parent) @ c.matrix_parent_inverse.to_3x3()).inverted_safe()
                steps = [(inv @ way(u), u) for u in mine]
                todo[c.name] = Item(c, cu, steps, xviews._rest_basis(c) if cu in plan else natural(c),
                                    spins.get(cu) if own else None, piece=cu in plan)
    out = []
    for uid, (off, _why) in plan.items():
        if only is not None and uid != only:
            continue
        ob = by.get(uid)
        if ob is None:
            continue
        it = todo.pop(ob.name, None)
        if it is None:
            inv = ob.matrix_parent_inverse.to_3x3().inverted_safe()
            it = Item(ob, uid, [(inv @ Vector(off), uid)], xviews._rest_basis(ob), spins.get(uid))
        if uid in turned:
            it.spin = None
        out.append(it)
    out += todo.values()
    return out


class Left:
    """What the views played so far in a film leave behind: each piece's way, at the share it stands at. The next view, or
    a Back to CAD of one sub-assembly, starts from it: a joint's holder goes back only by the ways of the pieces that go
    back (task 1000a: a sub-assembly put back left its cylinder's rod where the view had put it)."""

    def __init__(self, mdl):
        self.mdl = mdl
        self.at: dict = {}                 # piece -> (offset, why, spin, kind, share)
        self.stand: dict = {}              # object name -> the delta a view gave it
        self.ways: dict = {}               # (object name, piece) -> the way as it was played

    def drop_moved(self, now, differs) -> None:
        """Pieces another step has moved since (Go to pose, a sequence) are no view's any more. ``now(ob)`` = the delta."""
        for uid in list(self.at):
            ob = self.mdl.by_uid.get(uid)
            if ob is None or (ob.name in self.stand and differs(now(ob), self.stand[ob.name], 1e-7)):
                del self.at[uid]

    def keep(self, its: list) -> list:
        """The ``Item``s with the ways of the pieces that stand away already as they were played: worked out again with a
        joint moved since, a piece would jump."""
        for it in its:
            it.steps = [(self.ways.get((it.ob.name, u), d) if u in self.at and self.at[u][4] > 0.0 else d, u)
                        for d, u in it.steps]
        return its

    def played(self, its: list) -> None:
        self.ways.update({(it.ob.name, u): d.copy() for it in its for d, u in it.steps})

    def plan(self, without=()) -> dict:
        return {u: e[:2] for u, e in self.at.items() if u not in without}

    def spins(self) -> dict:
        return {u: e[2] for u, e in self.at.items() if e[2] is not None}

    def kinds(self) -> dict:
        return {u: e[3] for u, e in self.at.items()}

    def share(self, uid) -> float:
        return self.at[uid][4] if uid in self.at else 0.0


def moves(it: Item) -> bool:
    return any(d.length > TINY for d, _u in it.steps)


SAME = 1e-5                  # m: two moves are one (Blender's places are 32-bit numbers)


def world_ways(steps: dict):
    """object -> ((uid, world vector at 100 %), …): how the view moves it, its own steps and those of all it hangs on.
    ``steps`` = {object name: ``Item.steps``}. For the check along the way: what is tested is what is played."""
    got: dict = {}
    one: dict = {}                         # uid -> the vectors met (parts that go as one get the very same)

    def same(uid, v):
        for w in one.setdefault(uid, []):
            if np.abs(w - v).max() <= SAME:
                return w
        one[uid].append(v)
        return v

    def ways(ob) -> tuple:
        if ob is None:
            return ()
        if ob.name in got:
            return got[ob.name]
        out = ways(ob.parent)
        if ob.name in steps:
            m = ob.matrix_parent_inverse.to_3x3()
            if ob.parent is not None:
                m = _rot(ob.parent) @ m
            add = {u: v.copy() for u, v in out}
            for d, u in steps[ob.name]:
                add[u] = add.get(u, 0.0) + np.array(m @ d)
            out = tuple(sorted(((u, same(u, v)) for u, v in add.items() if np.abs(v).max() > SAME), key=lambda x: x[0]))
        got[ob.name] = out
        return out
    return ways
