"""Which old part is which new one when its assembly moved, or has a new name (task 1000g; review 0996i).

``reimport.match`` pairs by names, and what has a new name by "the same shape in the same place" of the world. A row of
blocks that moved 250 mm and whose blocks got new names fitted neither: its joint, its hidden blocks and its steps were
gone. Here the parts are compared **inside their own assembly**:

* ``assemblies`` – an assembly with a new name is found by what it holds: the same shapes in the same places inside it.
* ``same_names`` – the parts of a paired assembly by their names; several of one name by their place inside it.
* ``new_names`` – the parts of a paired assembly that have new names: the same shape at the same place inside it. What
  moved with what is tried as a **motion** of the whole assembly (its own place, the place in the model, the way its
  parts with known names went, a shift most shapes share); the motion that explains most parts wins.

**Never a guess:** where two new parts fit an old one equally well nothing is paired; the choice goes on the ``ask`` list
(``{"old": record, "new": [records]}``) and the window before the update asks the user (``update_ask.py``).

Records are ``reimport.records``'; a record's ``mat`` is its place in the model. Parts whose names the mesh reader made
have rules of their own in ``reimport`` and are left alone here.
"""

from __future__ import annotations

import numpy as np
from mathutils import Vector

from . import build

TOL = 0.005                      # m: "the same place" (as reimport.match)
DENSE = 2_000_000                # up to so many pairs of one shape at once with numpy, above it a k-d tree
KNOWN = 3                        # parts that are one of a kind, at their old places: that says which assembly it is
TRIES = 64                       # shifts tried at most
SAMPLE = 200                     # parts a shift is judged by first
COMMON = 60                      # a shape in more assemblies than this says little about which one it is
ROOT = 0                         # the parent of what stands right under the model


class Family:
    """One side's records with their parents and children (the made names left out)."""

    def __init__(self, recs):
        by_name = {r["ob"].name: r for r in recs}
        self.recs = recs
        self.up: dict = {}
        self.kids: dict = {}
        for r in recs:
            p = build.logical_parent(r["ob"])
            q = by_name.get(p.name) if p is not None else None
            self.up[id(r)] = q
            self.kids.setdefault(id(q) if q is not None else ROOT, []).append(r)
        self._parts: dict = {}
        self._single: dict = {}
        self._often = None
        for r in recs:                             # where an assembly is, its parts say: the three links of a rotor drawn
            if r["kind"] == "assembly" and self.parts(r)[0]:       # in the machine's own coordinates share one origin
                r["centre"] = Vector(_middle(self.parts(r)[0]))

    def of(self, asm) -> list:
        return self.kids.get(id(asm) if asm is not None else ROOT, [])

    def parts(self, asm) -> list:
        """Every part with a shape below ``asm``, and how many assemblies: ([records], n)."""
        key = id(asm)
        if key not in self._parts:
            out, n, stack = [], 0, list(self.of(asm))
            while stack:
                r = stack.pop()
                if r["kind"] == "assembly":
                    n += 1
                    stack.extend(self.of(r))
                elif r.get("shape"):
                    out.append(r)
            self._parts[key] = (out, n)
        return self._parts[key]

    def often(self) -> tuple:
        """({shape: how many parts of the whole model have it}, {name: the same})."""
        if self._often is None:
            every = [r for r in self.recs if r["kind"] == "part" and r.get("shape")]
            self._often = _count(r["shape"] for r in every), _count(r["leaf"] for r in every)
        return self._often

    def single(self, asm) -> list:
        """The parts below ``asm`` that are the only ones of their shape and of their name in the whole model."""
        shapes, names = self.often()
        key = id(asm)
        if key not in self._single:
            self._single[key] = [r for r in self.parts(asm)[0] if shapes[r["shape"]] == 1 and names[r["leaf"]] == 1]
        return self._single[key]


def mat(r) -> np.ndarray:
    return np.eye(4) if r is None else np.array(r["mat"], dtype=np.float64)


def _points(recs, at: str = "centre") -> np.ndarray:
    return np.array([tuple(r[at]) for r in recs], dtype=np.float64).reshape(-1, 3)


def _turns(recs) -> np.ndarray:
    return np.array([[v for row in r["turn"] for v in row] for r in recs], dtype=np.float64).reshape(-1, 3, 3)


def _go(m: np.ndarray, p: np.ndarray) -> np.ndarray:
    return p @ m[:3, :3].T + m[:3, 3]


def _near(a: np.ndarray, b: np.ndarray, tol: float):
    """[(i, j)] of the points of ``a`` and ``b`` no further apart than ``tol``."""
    if len(a) * len(b) <= DENSE:
        d = a[:, None, :] - b[None, :, :]
        return np.argwhere((d * d).sum(axis=2) <= tol * tol)
    from mathutils.kdtree import KDTree
    tree = KDTree(len(b))
    for j, q in enumerate(b):
        tree.insert(q, j)
    tree.balance()
    return np.array([(i, j) for i, p in enumerate(a) for _co, j, _d in tree.find_range(p, tol)],
                    dtype=np.int64).reshape(-1, 2)


def _groups(recs, key) -> dict:
    out: dict = {}
    for i, r in enumerate(recs):
        out.setdefault(key(r), []).append(i)
    return out


def _shape(r):
    return r["shape"]


def assign(olds, news, m: np.ndarray, key=_shape, at: str = "centre", tol: float = TOL) -> dict:
    """{index in ``olds``: index in ``news``}: each old one with the new one of the same ``key`` that stands where the
    motion ``m`` puts it, nearest first (then the one turned the same way, the one with its middle there), each once."""
    gn = _groups(news, key)
    out: dict = {}
    for k, io in _groups(olds, key).items():
        jn = gn.get(k)
        if not jn:
            continue
        a, b = [olds[i] for i in io], [news[j] for j in jn]
        pa, pb = _go(m, _points(a, at)), _points(b, at)
        hits = _near(pa, pb, tol)
        if not len(hits):
            continue
        i, j = hits[:, 0], hits[:, 1]
        dist = np.linalg.norm(pa[i] - pb[j], axis=1)
        turned = np.linalg.norm((m[:3, :3] @ _turns(a))[i] - _turns(b)[j], axis=(1, 2))
        beside = dist if at == "centre" else np.linalg.norm(_go(m, _points(a))[i] - _points(b)[j], axis=1)
        used: set = set()
        for n in np.lexsort((j, i, dist, np.round(beside, 4), np.round(turned, 3), np.round(dist, 5))):
            if io[i[n]] not in out and int(j[n]) not in used:
                used.add(int(j[n]))
                out[io[i[n]]] = jn[j[n]]
    return out


def _shift(d) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = d
    return m


def shifts(olds, news, base: np.ndarray, most: int = 3) -> list:
    """The shifts (after the motion ``base``) that most same-shaped parts share: at most ``most`` motions. A shift counts
    only when at least three parts or two different shapes share it – one block that is somewhere else says nothing."""
    go, gn = _groups(olds, _shape), _groups(news, _shape)
    both = sorted((k for k in go if k in gn), key=lambda k: (len(go[k]) * len(gn[k]), str(k)))
    if not both:
        return []
    po, pn = _go(base, _points(olds)), _points(news)
    tried: list = []
    for k in both:
        for i in go[k]:
            for j in gn[k]:
                d = pn[j] - po[i]
                if not any(np.linalg.norm(d - e) <= TOL for e in tried):
                    tried.append(d)
                if len(tried) >= TRIES:
                    break
            if len(tried) >= TRIES:
                break
        if len(tried) >= TRIES:
            break
    some: list = []                                # the rarest shapes speak first
    for k in both:
        some += [olds[i] for i in go[k]]
        if len(some) >= SAMPLE:
            break
    out = []
    for d in tried:
        m = _shift(d) @ base
        hit = assign(some, news, m)
        if len(hit) >= 3 or len({some[i]["shape"] for i in hit}) >= 2:
            out.append((-len(hit), float(np.linalg.norm(d)), m))
    out.sort(key=lambda t: t[:2])
    return [m for _n, _d, m in out[:most]]


# ---------------------------------------------------------------------------------------------------------------------
# the assemblies
# ---------------------------------------------------------------------------------------------------------------------

def _leaf(r):
    return r["leaf"]


def _shared(ca: dict, cb: dict) -> int:
    return sum(min(len(v), len(cb[k])) for k, v in ca.items() if k in cb)


def _in_place(pa, pb, m) -> int:
    """How many parts stand where ``m`` puts them: of the same shape, then – a changed shape – of the same name."""
    hit = assign(pa, pb, m)
    if len(hit) == min(len(pa), len(pb)):
        return len(hit)
    got = set(hit.values())
    ra, rb = [o for i, o in enumerate(pa) if i not in hit], [n for j, n in enumerate(pb) if j not in got]
    return len(hit) + len(assign(ra, rb, m, key=_leaf, at="pos"))


def _known(a, b, fo: Family, fn: Family) -> bool:
    """Three parts or more that are the only ones of their shape or name in both models, at their old places inside it:
    enough, however much else in the assembly changed."""
    pa, pb = fo.single(a), fn.single(b)
    return min(len(pa), len(pb)) >= KNOWN and max(
        _in_place(pa, pb, mat(b) @ np.linalg.inv(mat(a))), _in_place(pa, pb, np.eye(4))) >= KNOWN


def _spoken_for(pa, pb, paired: dict, fo: Family, fn: Family) -> tuple:
    """``pa`` and ``pb`` without the parts in an assembly that is paired already with one outside the other side: a new
    assembly around MOD A alone is not the MOD B that was deleted beside it."""
    if not paired:
        return pa, pb
    back = {n: o for o, n in paired.items()}

    def inner(parts, fam, pairs, other_side) -> list:
        there = other_side
        out = []
        for r in parts:
            up = fam.up[id(r)]
            while up is not None and id(up) not in pairs:
                up = fam.up[id(up)]
            if up is None or pairs[id(up)] in there or not there:
                out.append(r)
        return out

    def around(parts, fam) -> set:
        """Every assembly the parts stand in, up to the model."""
        out: set = set()
        for r in parts:
            up = fam.up[id(r)]
            while up is not None and id(up) not in out:
                out.add(id(up))
                up = fam.up[id(up)]
        return out
    return inner(pa, fo, paired, around(pb, fn)), inner(pb, fn, back, around(pa, fo))


def _fit(a, b, fo: Family, fn: Family, paired: dict, way=None) -> tuple | None:
    """How well the new assembly ``b`` stands for the old one ``a``: (a tuple to compare, sure?), None = not at all. First
    the parts of the same shape at the same place inside it (or in the model), then the same shapes anywhere, the same
    number of assemblies inside, its own name, its parent, its parts' names. ``way``: how the assembly around it moved.

    Two assemblies that hold the same screws are not the same one: most of the parts AND most of the different shapes
    must agree. **Sure** needs proof: its name, its place (where ``way`` puts it), or shapes that are its own – nowhere
    else in the model. A deleted module and an equal new one across the hall have none of these."""
    pa, na = fo.parts(a)
    pb, nb = fn.parts(b)
    pa, pb = _spoken_for(pa, pb, paired, fo, fn)
    if not pa or not pb:
        return None
    ca, cb = _groups(pa, _shape), _groups(pb, _shape)
    la, lb = _groups(pa, _leaf), _groups(pb, _leaf)
    same = _shared(ca, cb)
    most = max(len(pa), len(pb))
    way = np.eye(4) if way is None else way
    there = _in_place(pa, pb, way)
    near = 2 * there >= most and there >= 2 or there == most
    known = _known(a, b, fo, fn)
    half = same == min(len(pa), len(pb)) and _rest_of(ca, cb, la, lb, fo, fn)

    def agree(x: dict, y: dict) -> bool:
        n, kinds = _shared(x, y), len(x.keys() & y.keys())
        if 2 * n > most and 2 * kinds > max(len(x), len(y)):
            return True
        return (near or half) and 2 * n >= most and n >= 2   # half of a few, at the place where it has to be, or its own
    if not agree(ca, cb) and not agree(la, lb) and not known:     # (many changed shapes: the names say as much)
        return None
    inside = max(_in_place(pa, pb, mat(b) @ np.linalg.inv(mat(a))), _in_place(pa, pb, np.eye(4)))
    if 2 * inside <= same:                         # neither: did they all go the same way inside it?
        base = mat(b) @ np.linalg.inv(mat(a))
        inside = max([inside] + [_in_place(pa, pb, m) for m in shifts(pa, pb, base, 1)])
    if 2 * inside <= most and not near and not known and not (half and 2 * inside >= most):
        return None
    names = len(la.keys() & lb.keys())
    ua, ub = fo.up[id(a)], fn.up[id(b)]
    kin = (ua is None and ub is None) or (ua is not None and ub is not None and paired.get(id(ua)) == id(ub))
    sure = known or near or half or a["leaf"] == b["leaf"] or _its_own(ca, cb, la, lb, fo, fn)
    return (inside, same, -abs(na - nb), int(a["leaf"] == b["leaf"]), int(kin), names), sure


def _own_keys(x: dict, often: dict) -> set:
    return {k for k, v in x.items() if often.get(k, 0) == len(v)}


def _rest_of(ca: dict, cb: dict, la: dict, lb: dict, fo: Family, fn: Family) -> bool:
    """One of the two is what is left of the other (half its modules were deleted): most of what both have is nowhere else
    in the model, and it is of two kinds or more – not just the same screws."""
    for x, y, what in ((ca, cb, 0), (la, lb, 1)):
        both = x.keys() & y.keys()
        own = both & _own_keys(x, fo.often()[what]) & _own_keys(y, fn.often()[what])
        if len(own) >= 2 and 2 * len(own) >= len(both):              # (one kind alone may be the only screws there are)
            return True
    return False


def _its_own(ca: dict, cb: dict, la: dict, lb: dict, fo: Family, fn: Family) -> bool:
    """Do most of the shapes – or of the part names – that are nowhere else in the model agree? Screws and the parts of
    equal modules are everywhere: they say what kind of assembly it is, not which one."""
    for (x, y), what in (((ca, cb), 0), ((la, lb), 1)):
        mine, its = _own_keys(x, fo.often()[what]), _own_keys(y, fn.often()[what])
        both = mine & its
        if both and 2 * len(both) > max(len(mine), len(its)):
            return True
    return False


def _middle(parts) -> tuple:
    return tuple(_points(parts).mean(axis=0)) if parts else (0.0, 0.0, 0.0)


def _apart(p: np.ndarray) -> bool:
    """Does each of these points stand by itself?"""
    return len(np.unique(np.round(p / TOL), axis=0)) == len(p)


def which(olds, news, way: np.ndarray, middle_old=None, middle_new=None) -> tuple:
    """Several equal ones (index lists fit each other): which is which, by where they stand. ({i: j}, still open?).

    ``way``: where the assembly around them went. What stands where that puts it is it, when no other motion explains more
    of them; another motion that explains three or more is taken only when nothing else explains half as many. When two
    explain a fair number – five posts moved one pitch: four of five stand where another one stood – nobody can say."""
    po = [_points(olds, "pos"), _points(olds) if middle_old is None else np.array(middle_old, dtype=np.float64)]
    pn = [_points(news, "pos"), _points(news) if middle_new is None else np.array(middle_new, dtype=np.float64)]
    out: dict = {}
    io, jn = list(range(len(olds))), list(range(len(news)))
    tell = (0, 1) if _apart(po[0]) and _apart(pn[0]) else (1,)       # one origin for several says nothing

    def hits(m, k) -> dict:
        got, used = {}, set()
        a, b = _go(m, po[k][io]), pn[k][jn]
        near = _near(a, b, TOL)
        if len(near):
            d = np.linalg.norm(a[near[:, 0]] - b[near[:, 1]], axis=1)
            for n in np.argsort(d, kind="stable"):
                i, j = io[near[n, 0]], jn[near[n, 1]]
                if i not in got and j not in used:
                    got[i] = j
                    used.add(j)
        return got
    while io and jn:
        main = max((hits(way, k) for k in tell), key=len)
        tried: list = []
        best: list = []
        second = 0                                  # what the best motion that says something else explains
        for k in tell:
            a, b = _go(way, po[k][io]), pn[k][jn]
            for x in range(min(len(a), TRIES)):
                for y in range(min(len(b), TRIES)):
                    d = b[y] - a[x]
                    if len(tried) >= 2 * TRIES or any(np.linalg.norm(d - e) <= TOL for e in tried):
                        continue
                    tried.append(d)
                    got = hits(_shift(d) @ way, k)
                    if not best or len(got) > len(best[0]):
                        second = max(second, len(best[0]) if best else 0)
                        best = [got]
                    elif got not in best:
                        second = max(second, len(got))
                        if len(got) == len(best[0]):
                            best.append(got)
        n = len(best[0]) if best else 0
        if main and len(main) >= n:
            take = main
        elif n >= 3 and 2 * max(len(main), second) < n and len(best) == 1:
            take = best[0]
        else:
            return out, True
        out.update(take)
        did = set(take.values())
        io, jn = [i for i in io if i not in take], [j for j in jn if j not in did]
    return out, False


def best_first(score: dict) -> tuple:
    """``score``: {(i, j): comparable}. Pairs the best ones first, each i and j once: (pairs, open) – ``open``: the
    (i, j) that have an equal beside them, so nobody can say which it is. An equal that is decided by the others (its
    only other choice went elsewhere) is no equal any more."""
    left = dict(score)
    pairs: list = []
    stuck: list = []
    while left:
        top = max(left.values())
        level = [k for k, v in left.items() if v == top]
        ni = _count(i for i, _j in level)
        nj = _count(j for _i, j in level)
        one = [(i, j) for i, j in level if ni[i] == 1 and nj[j] == 1]
        if one:
            pairs += one
            gi, gj = {i for i, _j in one}, {j for _i, j in one}
        else:
            stuck += level
            gi, gj = set(ni), set(nj)
        left = {(i, j): v for (i, j), v in left.items() if i not in gi and j not in gj}
    return pairs, stuck


def _count(items) -> dict:
    out: dict = {}
    for k in items:
        out[k] = out.get(k, 0) + 1
    return out


def by_content(olds, news, fo, fn, paired, way_of, partner=None) -> tuple:
    """([(old, new)], [(old, new)] that fit equally well or too weakly to say) for assemblies, by what they hold.
    ``way_of(old)``: how the assembly around it moved; ``partner``: the pairs so far, {id(old): new}."""
    hold: dict = {}
    for j, b in enumerate(news):
        for s in _marks(fn.parts(b)[0]):
            hold.setdefault(s, set()).add(j)
    whole: dict = {}
    for j, b in enumerate(news):
        whole.setdefault(_signature(fn.parts(b)[0]), set()).add(j)
    score: dict = {}
    weak: set = set()
    many: dict = {}                                # more equal ones than are looked at one by one: by their places alone
    for i, a in enumerate(olds):
        mine = _marks(fo.parts(a)[0])
        sign = _signature(fo.parts(a)[0])
        there = set(whole.get(sign, ()))
        if len(there) > COMMON:
            many.setdefault(sign, []).append(i)
            there = set()
        for s in mine:
            js = hold.get(s)
            if js and len(js) <= COMMON:
                there |= js
        for j in there:
            f = _fit(a, news[j], fo, fn, paired, way_of(a))
            if f is None:
                continue
            score[(i, j)] = f[0]
            if not f[1]:
                weak.add((i, j))
    pairs, stuck = best_first(score)
    stuck += [ij for ij in pairs if ij in weak]    # alike, but nothing says it is this one: its place has to
    pairs = [ij for ij in pairs if ij not in weak]
    partner = partner or {}
    more, stuck = _by_place(stuck, olds, news, fo, fn, way_of, partner)
    last, stuck = _last_of_its_kind(stuck, olds, news, fo, fn, way_of, partner)
    pairs = sorted(pairs + more + last, key=lambda ij: score[ij], reverse=True)       # the best first: they say most
    for sign, io in many.items():
        got, still = _lot(io, sorted(whole[sign]), olds, news, fo, fn, way_of, partner)
        pairs += got
        stuck += still
    return [(olds[i], news[j]) for i, j in pairs], [(olds[i], news[j]) for i, j in stuck]


def _last_of_its_kind(stuck, olds, news, fo, fn, way_of, partner: dict) -> tuple:
    """One old and one new assembly of the same content are left, and every other of their kind has its partner (the user
    said which): they are each other's – when the others went somewhere else too. Where the others stand still, one was
    deleted and one added just as likely: asked."""
    ni, nj = _count(i for i, _j in stuck), _count(j for _i, j in stuck)
    pairs = []
    for i, j in stuck:
        sign = _signature(fo.parts(olds[i])[0])
        if ni[i] != 1 or nj[j] != 1 or sign != _signature(fn.parts(news[j])[0]):
            continue
        others = [o for o in fo.recs if id(o) in partner and _signature(fo.parts(o)[0]) == sign]
        if others and not any(_at(o, partner[id(o)], way_of(o)) for o in others):
            pairs.append((i, j))
    return pairs, [ij for ij in stuck if ij not in pairs]


ASKED = 8                        # new ones named for one old one at most


def _lot(io, jn, olds, news, fo, fn, way_of, partner) -> tuple:
    """Many equal assemblies (index lists ``io``, ``jn``), told apart by where they stand: ([(i, j)], [(i, j)] open – for
    each old one the few new ones nearest to it)."""
    pairs: list = []
    lots: list = []
    for i in io:                                   # those whose surroundings went the same way belong together
        w = way_of(olds[i])
        for t in lots:
            if np.allclose(t[0], w, atol=1e-6):
                t[1].append(i)
                break
        else:
            lots.append((w, [i]))
    used: set = set()
    left: list = []
    for w, some in lots:
        free = [j for j in jn if j not in used]
        got, still = _told_apart([olds[i] for i in some], [news[j] for j in free], w, fo, fn, partner)
        if len(lots) > 1:                          # several rows: only what stands where its own row went
            got = {a: b for a, b in got.items() if _at(olds[some[a]], news[free[b]], w)}
            still = len(got) < len(some)
        pairs += [(some[a], free[b]) for a, b in got.items()]
        used |= {free[b] for b in got.values()}
        if still:
            left += [i for a, i in enumerate(some) if a not in got]
    free = [j for j in jn if j not in used]
    if not left or not free:
        return pairs, []
    at = _points([news[j] for j in free])
    stuck = []
    for i in left:
        d = np.linalg.norm(at - _go(way_of(olds[i]), _points([olds[i]])), axis=1)
        stuck += [(i, free[k]) for k in np.argsort(d, kind="stable")[:ASKED]]
    return pairs, stuck


def _at(o, n, way) -> bool:
    return float(np.linalg.norm(_go(way, _points([o])) - _points([n]))) <= TOL


def _kin_ways(sign, fo: Family, partner: dict, most: int = 3) -> list:
    """The ways the equals of these went that are paired already (by name, or the user said which), most shared first."""
    out: list = []
    for o in fo.recs:
        n = partner.get(id(o))
        if n is None or o["kind"] != "assembly" or _signature(fo.parts(o)[0]) != sign:
            continue
        m = mat(n) @ np.linalg.inv(mat(o))
        for t in out:
            if np.allclose(t[1], m, atol=1e-3):
                t[0] += 1
                break
        else:
            out.append([1, m])
    out.sort(key=lambda t: -t[0])
    return [m for _n, m in out[:most]]


def _told_apart(olds, news, way, fo, fn, partner: dict) -> tuple:
    """``which`` for assemblies; what that leaves open goes the way their equals went: one answer decides a whole row."""
    mo, mn = [_middle(fo.parts(o)[0]) for o in olds], [_middle(fn.parts(n)[0]) for n in news]
    got, still = which(olds, news, way, mo, mn)
    if not still or not partner:
        return got, still
    for m in _kin_ways(_signature(fo.parts(olds[0])[0]), fo, partner):
        io = [i for i in range(len(olds)) if i not in got]
        jn = [j for j in range(len(news)) if j not in set(got.values())]
        if not io or not jn:
            break
        more, still = which([olds[i] for i in io], [news[j] for j in jn], m, [mo[i] for i in io], [mn[j] for j in jn])
        got.update({io[a]: jn[b] for a, b in more.items()})
        if not still:
            break
    return got, still


def _by_place(stuck, olds, news, fo, fn, way_of, partner) -> tuple:
    """The equals of ``best_first`` told apart by where they stand, each lot that belongs together by itself."""
    pairs: list = []
    left: list = []
    todo = list(stuck)
    while todo:
        gi, gj = {todo[0][0]}, {todo[0][1]}
        while True:
            grow = [(i, j) for i, j in todo if (i in gi) != (j in gj)]
            if not grow:
                break
            gi |= {i for i, _j in grow}
            gj |= {j for _i, j in grow}
        lot = {(i, j) for i, j in todo if i in gi}
        todo = [ij for ij in todo if ij not in lot]
        io, jn = sorted(gi), sorted(gj)
        ways = [way_of(olds[i]) for i in io]
        got, still = {}, True
        if all(np.allclose(w, ways[0], atol=1e-6) for w in ways):
            got, still = _told_apart([olds[i] for i in io], [news[j] for j in jn], ways[0], fo, fn, partner)
        got = {(io[a], jn[b]) for a, b in got.items() if (io[a], jn[b]) in lot}
        pairs += sorted(got)
        if still:
            di, dj = {i for i, _j in got}, {j for _i, j in got}
            left += [(i, j) for i, j in stuck if (i, j) in lot and i not in di and j not in dj]
    return pairs, left


def _marks(parts) -> set:
    return {("shape", r["shape"]) for r in parts} | {("name", r["leaf"]) for r in parts}


def _signature(parts) -> tuple:
    return tuple(sorted(_count(r["shape"] for r in parts).items()))


def _by_name(olds, news, m, fo, fn, paired, take) -> None:
    """Assemblies of one name under the same parent: what stands where the parent's motion ``m`` puts it, then by what
    they hold, then the nearest (as every version before)."""
    if len(olds) == 1 and len(news) == 1:
        take(olds[0], news[0])
        return
    hit = assign(olds, news, m, key=lambda r: _signature(fo.parts(r)[0] if id(r) in fo.up else fn.parts(r)[0]), at="pos")
    for i, j in hit.items():
        take(olds[i], news[j])
    olds = [o for i, o in enumerate(olds) if i not in hit]
    gone = set(hit.values())
    news = [n for j, n in enumerate(news) if j not in gone]
    if olds and news and len(olds) * len(news) <= 2500:
        sure, _open = by_content(olds, news, fo, fn, paired, lambda _o: m)
        for o, n in sure:
            take(o, n)
        did = {id(o) for o, _n in sure} | {id(n) for _o, n in sure}
        olds, news = [o for o in olds if id(o) not in did], [n for n in news if id(n) not in did]
    nearest(olds, news, m, take)


def nearest(olds, news, m, take) -> None:
    """Every old one with the nearest new one to where ``m`` puts it, until one side is used up."""
    if not olds or not news:
        return
    from . import reimport
    if np.allclose(m, np.eye(4), atol=1e-9):
        moved = olds
    else:
        from mathutils import Matrix, Vector
        mm = Matrix(m.tolist())
        moved = [dict(o, pos=mm @ Vector(o["pos"]), centre=mm @ Vector(o["centre"]), turn=mm.to_3x3() @ o["turn"])
                 for o in olds]
    used_o: set = set()
    used_n: set = set()
    while len(used_o) < len(olds) and len(used_n) < len(news):
        io = [i for i in range(len(olds)) if i not in used_o]
        jn = [j for j in range(len(news)) if j not in used_n]
        for _d, a, b in reimport._candidates([moved[i] for i in io], [news[j] for j in jn]):
            i, j = io[a], jn[b]
            if i not in used_o and j not in used_n:
                used_o.add(i)
                used_n.add(j)
                take(olds[i], news[j])


class Matcher:
    """The rules above for one ``reimport.match`` (which calls them between its own)."""

    def __init__(self, old, new, take, used_old, used_new, ask: list):
        self.fo, self.fn = Family(old), Family(new)
        self.old, self.new = old, new
        self.used_old, self.used_new = used_old, used_new
        self.ask = ask
        self.paired: dict = {}               # id(old) -> id(new), assemblies
        self.pair_of: dict = {}              # id(old) -> id(new), everything
        self.asms: list = [(None, None)]     # paired assemblies, the model itself first
        self._take = take
        self.partner: dict = {}              # id(old assembly) -> the new one's record
        self.motion: dict = {}               # id(old assembly) -> the way its parts went
        self.held: set = set()               # parts that must not be paired by a later rule: the user is asked

    def seed(self, pairs) -> None:
        """What earlier rules paired."""
        for o, n in pairs:
            self.pair_of[id(o)] = id(n)
            if o["kind"] == n["kind"] == "assembly" and id(o) not in self.paired:
                self.paired[id(o)] = id(n)
                self.partner[id(o)] = n
                self.asms.append((o, n))

    def take(self, o, n) -> None:
        self._take(o, n)
        self.pair_of[id(o)] = id(n)
        if o["kind"] == "assembly":
            self.paired[id(o)] = id(n)
            self.partner[id(o)] = n
            self.asms.append((o, n))

    def _free(self, recs, used, kind) -> list:
        return [r for r in recs if r["kind"] == kind and id(r) not in used and not r.get("made")
                and id(r) not in self.held]

    def _way(self, a, b) -> np.ndarray:
        """The way what is inside the assembly went: with it (its own place), or not at all (only its origin did)."""
        key = id(a) if a is not None else ROOT
        if key not in self.motion:
            own = mat(b) @ np.linalg.inv(mat(a))
            m = own
            if not np.allclose(own, np.eye(4), atol=1e-6):
                olds = [r for r in self.fo.of(a) if not r.get("made")]
                news = [r for r in self.fn.of(b) if not r.get("made")]

                def key_of(r):
                    return r["kind"], r["shape"]
                if len(assign(olds, news, np.eye(4), key=key_of, at="pos")) > len(
                        assign(olds, news, own, key=key_of, at="pos")):
                    m = np.eye(4)
            self.motion[key] = m
        return self.motion[key]

    def _way_around(self, r) -> np.ndarray:
        """How the assembly around ``r`` moved (not known yet: not at all)."""
        up = self.fo.up[id(r)]
        got = self.partner.get(id(up)) if up is not None else None
        return np.eye(4) if got is None else self._way(up, got)

    # ---- assemblies --------------------------------------------------------------------------------------------------

    def assemblies(self) -> None:
        """Top-down: the assemblies of one name under each pair, then the ones with a new name by what they hold."""
        done = 0
        while True:
            while done < len(self.asms):
                a, b = self.asms[done]
                done += 1
                olds = _groups(ko := self._free(self.fo.of(a), self.used_old, "assembly"), lambda r: r["leaf"])
                news = _groups(kn := self._free(self.fn.of(b), self.used_new, "assembly"), lambda r: r["leaf"])
                for leaf, io in olds.items():
                    if leaf in news:
                        _by_name([ko[i] for i in io], [kn[j] for j in news[leaf]], self._way(a, b), self.fo, self.fn,
                                 self.paired, self.take)
            olds = self._free(self.old, self.used_old, "assembly")
            news = self._free(self.new, self.used_new, "assembly")
            if not olds or not news:
                return
            sure, open_ = by_content(olds, news, self.fo, self.fn, self.paired, self._way_around, self.partner)
            asked = {id(o) for o, _n in open_}     # nobody can say which the assembly around it is: nor what is in it
            sure = [(o, n) for o, n in sure if not any(id(u) in asked for u in self._above(o))]
            if not sure:                           # the same name in the same place, under another assembly now. Not
                olds = [o for o in olds if not any(id(u) in asked for u in self._above(o))]
                hit = assign(olds, news, np.eye(4), key=_leaf, at="pos")   # before: the module next to it stands there
                if not hit:                                                # when a line of them moved by one pitch
                    self._hold(open_)
                    return
                for i, j in hit.items():
                    self.take(olds[i], news[j])
                continue
            top = min(self._depth(self.fo, o) for o, _n in sure)       # the outermost first: it says more of the inner
            for o, n in sure:
                if self._depth(self.fo, o) == top:
                    if self.paired and _fit(o, n, self.fo, self.fn, self.paired, self._way_around(o)) is None:
                        continue                                   # what it holds went to one paired a moment ago
                    self.take(o, n)
                    if o["leaf"] != n["leaf"]:
                        o["renamed"] = "asm"

    def _above(self, r):
        r = self.fo.up[id(r)]
        while r is not None:
            yield r
            r = self.fo.up[id(r)]

    @staticmethod
    def _depth(f: Family, r) -> int:
        n = 0
        while r is not None:
            n, r = n + 1, f.up[id(r)]
        return n

    def _hold(self, open_) -> None:
        """Assemblies nobody can tell apart: asked, and nothing inside them is paired by its place meanwhile."""
        by_old: dict = {}
        for o, n in open_:
            by_old.setdefault(id(o), (o, []))[1].append(n)
        inner: set = set()
        for o, news in by_old.values():
            self.held.update(id(r) for r in self.fo.parts(o)[0])
            up = self.fo.up[id(o)]
            while up is not None and id(up) not in by_old:
                up = self.fo.up[id(up)]
            if up is not None:                      # its parent is asked: the answer decides this one too
                inner.add(id(o))
        self.ask += [{"old": o, "new": news} for k, (o, news) in by_old.items() if k not in inner]
        self.held.update(by_old)

    # ---- parts -------------------------------------------------------------------------------------------------------

    def same_names(self) -> None:
        """The parts of every paired assembly by their names."""
        for a, b in list(self.asms):
            ko, kn = self._free(self.fo.of(a), self.used_old, "part"), self._free(self.fn.of(b), self.used_new, "part")
            if not ko or not kn:
                continue
            news = _groups(kn, lambda r: r["leaf"])
            many = []
            for leaf, io in _groups(ko, lambda r: r["leaf"]).items():
                jn = news.get(leaf)
                if not jn:
                    continue
                if len(io) == 1 and len(jn) == 1:
                    self.take(ko[io[0]], kn[jn[0]])
                else:
                    many.append(([ko[i] for i in io], [kn[j] for j in jn]))
            if many:
                m = self._best_way(a, b, many)
                for olds, new in many:
                    nearest(olds, new, m, self.take)

    def _best_way(self, a, b, many) -> np.ndarray:
        """The motion most parts of the names in ``many`` share."""
        olds, news = [o for os_, _n in many for o in os_], [n for _o, ns in many for n in ns]

        def key(r):
            return r["leaf"], r["shape"]
        m = self._way(a, b)
        if 2 * len(assign(olds, news, m, key=key, at="pos")) >= min(len(olds), len(news)):
            return m
        best = (len(assign(olds, news, m, key=key)), m)
        for k in self._ways_of_kids(a, b) + shifts(olds, news, m):
            n = len(assign(olds, news, k, key=key))
            if n > best[0]:
                best = (n, k)
        return best[1]

    def _ways_of_kids(self, a, b, most: int = 4) -> list:
        """The motions of the parts of the pair that are paired already and kept their shape, the most shared first."""
        out: list = []
        for o, n in self._kin(a, b)[:SAMPLE]:
            m = mat(n) @ np.linalg.inv(mat(o))
            for t in out:
                if np.linalg.norm(_go(m, _points([o])) - _go(t[1], _points([o]))) <= TOL \
                        and np.linalg.norm(m[:3, :3] - t[1][:3, :3]) < 1e-2:
                    t[0] += 1
                    break
            else:
                out.append([1, m])
        out.sort(key=lambda t: -t[0])
        return [m for _n, m in out[:most]]

    def _kin(self, a, b) -> list:
        ids = {id(n): n for n in self.fn.of(b)}
        return [(o, ids[self.pair_of[id(o)]]) for o in self.fo.of(a)
                if o.get("shape") and self.pair_of.get(id(o)) in ids and ids[self.pair_of[id(o)]].get("shape") == o["shape"]]

    def new_names(self) -> None:
        """The parts of every paired assembly that no name rule paired: by their shape and place inside it."""
        for a, b in list(self.asms):
            olds = [r for r in self._free(self.fo.of(a), self.used_old, "part") if r.get("shape")]
            news = [r for r in self._free(self.fn.of(b), self.used_new, "part") if r.get("shape")]
            there = {n["shape"] for n in news}
            olds = [o for o in olds if o["shape"] in there]
            if olds:
                self._new_names(a, b, olds, news)

    def _new_names(self, a, b, olds, news) -> None:
        own = mat(b) @ np.linalg.inv(mat(a))
        ways = [own]
        if not np.allclose(own, np.eye(4), atol=1e-6):
            ways.append(np.eye(4))
        ways += self._ways_of_kids(a, b)
        kin = self._kin(a, b)
        po, pn = _points([o for o, _n in kin]), _points([n for _o, n in kin])

        def with_it(m) -> int:                      # how many parts of known names went this way
            return int((np.linalg.norm(_go(m, po) - pn, axis=1) <= TOL).sum()) if kin else 0
        tried = [(m, assign(olds, news, m)) for m in ways]
        if 2 * max(len(hit) for _m, hit in tried) < min(len(olds), len(news)):
            tried += [(m, assign(olds, news, m)) for m in shifts(olds, news, own)]
        most = max(len(hit) + with_it(m) for m, hit in tried)
        if max(len(hit) for _m, hit in tried) < min(len(olds), len(news)):       # five posts one pitch on: four stand
            tried += [(m, hit) for m, hit in ((m, assign(olds, news, m)) for m in shifts(olds, news, own))
                      if len(hit) + with_it(m) > most]                           # where another stood, five went along
        score: dict = {}
        for m, hit in tried:
            worth = min(len(hit) + with_it(m), most)                             # no better than that: asked
            for i, j in hit.items():
                score[(i, j)] = max(score.get((i, j), 0), worth)
        # one choice only by an equally good one: the new part that stands where the old one stood is no better than the
        # one at the same place inside the assembly – nobody can say which it is
        sure, stuck = best_first(score)
        for i, j in sure:
            o, n = olds[i], news[j]
            self.take(o, n)
            if o["leaf"] != n["leaf"]:
                o["renamed"] = "own" if (o["pos"] - n["pos"]).length > TOL else True
        by_old: dict = {}
        for i, j in stuck:
            by_old.setdefault(i, []).append(news[j])
        for i, ns in by_old.items():
            self.held.add(id(olds[i]))
            self.ask.append({"old": olds[i], "new": ns})


def notes(pairs) -> list:
    """The report's lines for what kept its work under a new name (``o["renamed"]``). A whole row that moved gives one
    line, not one per part. Call it once the new records have their objects."""
    from ..core.words import plural
    from ..core import units_text as ut
    out: list = []
    moved: dict = {}
    for o, n in pairs:
        how = o.get("renamed")
        if not how:
            continue
        was = o.get("name") or o["ob"].get(build.PROP_NAME, "")
        now = n["ob"].get(build.PROP_NAME, "")
        if how == "own":
            p = build.logical_parent(n["ob"])
            moved.setdefault(p.name if p is not None else "", (p, []))[1].append((o, n, was, now))
        elif how == "asm":
            out.append(f"{was} is now called {now}: it holds the same parts, it kept its work")
        elif how == "said":
            out.append(f"{was} is now {now}, as you picked: it kept its work")
        else:                                            # task 0117
            out.append(f"{was} is now called {now}: same shape and place, it kept its work")
    for p, rows in moved.values():
        where = p.get(build.PROP_NAME, p.name) if p is not None else "the model"
        if len(rows) == 1:
            _o, _n, was, now = rows[0]
            out.append(f"{was} is now called {now}: same shape at the same place inside {where}, it kept its work")
            continue
        gone = sorted((n["pos"] - o["pos"]).length for o, n, _w, _c in rows)[len(rows) // 2]
        out.append(f"{where}: {plural(len(rows), 'part')} moved about {ut.mm(gone)} and have new names. Same shapes at the "
                   "same places inside it: they kept their work")
    return out
