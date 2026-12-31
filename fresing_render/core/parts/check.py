"""What is wrong with a kind (task 0859a). ``problems(kind)`` = a list of plain sentences, empty when it is right:
its settings, texts, arrows, joints and shapes, with everyday sizes and with nonsense. ``tests/test_parts_kinds.py`` runs it
over every kind there is; ``step_problems(kind)`` compares the STEP solid with the mesh (needs OCP).

    python -m fresing_render.core.parts.check beam          (no id: every kind; --step: the solids too)
"""
from __future__ import annotations

import json
import math
import random

import numpy as np

from . import LOOKS, Kind, get, kinds
from .shapes import Plate, Turn, crossed, flat, mesh_of, open_edges, outline_points, volume

NONSENSE = ("", "   ", "abc", "0", "-5", "0 x 0", "-1 x -1 x -1", "1e30", "9" * 60, "0,0001", "x x x", "½", "٣", "1/0\"", "nan", "inf",
            "400 x", "x 400", "1:0", "12,5 x 7,25", "3 in", "2' 6\"", "1 1/2\" x 4\"", "DN", "M", "🙂 200", "200" * 80, "1;2;3")
BAD = (None, {}, [], {"nothing": 1}, math.nan, math.inf, -math.inf, "text", None)
MOST = 150_000                                                           # triangles in one part, whatever its size


def _outlines(p) -> list:
    """The outlines of a piece."""
    if isinstance(p, Turn):
        return [p.segs]
    return [*(c for c in p.cuts()), *([p.segs] if p.turns == 1 else [])] if isinstance(p, Plate) else []


def shape_problems(kind: Kind, s, at="") -> list:
    """Of one set of settings: every piece closed, not inside out, not too heavy, names and looks right."""
    out, total = [], 0
    at = at or f"{s}"
    try:
        made = kind.parts(s)
    except Exception as e:
        return [f"{at}: parts() stopped with {type(e).__name__}: {e}"]
    if not made or not all(made.values()):
        return [f"{at}: no parts"]
    for asm, ps in made.items():
        for name, (look, pieces) in ps.items():
            who = f"{at}: {asm + ' / ' if asm else ''}{name}"
            if look not in kind.looks and look not in LOOKS:
                out.append(f"{who}: there is no look {look!r}")
            try:
                for p in {id(q.segs) if hasattr(q, "segs") else id(q): q for q in flat(pieces)}.values():      # (a copy once)
                    m = mesh_of(p)
                    if open_edges(m):
                        out.append(f"{who}: a {type(p).__name__} is not closed")
                    elif volume(m) <= 0:
                        out.append(f"{who}: a {type(p).__name__} is inside out")
                    if any(crossed(outline_points(o, p.sides)) for o in _outlines(p)):
                        out.append(f"{who}: the outline of a {type(p).__name__} runs through itself")
                m = mesh_of(pieces)
            except Exception as e:
                out.append(f"{who}: its shape stopped with {type(e).__name__}: {e}")
                continue
            total += len(m.t)
            if not np.isfinite(m.v).all():
                out.append(f"{who}: a point that is no number")
    if total > MOST:
        out.append(f"{at}: {total:,} triangles, more than {MOST:,}")
    return out


def _names(kind, s):
    return {(a, n) for a, ps in kind.parts(s).items() for n in ps}


def problems(kind: Kind) -> list:
    out, sound = [], set()          # ``sound``: settings whose shapes were right – 6 in 10 come back (task 0803c)

    def tried(what, fn):
        try:
            return fn()
        except Exception as e:
            out.append(f"{what} stopped with {type(e).__name__}: {e}")
            return None

    def settings(what, s, shape=True):
        """Possible settings: whole, plain, the same when settled again."""
        if not isinstance(s, dict) or set(s) != set(kind.start):
            out.append(f"{what}: gave {s!r}, not a value for every setting")
            return
        try:
            if json.loads(json.dumps(s, allow_nan=False)) != s:
                raise ValueError
        except (TypeError, ValueError):
            out.append(f"{what}: {s!r} cannot be stored as it is (plain numbers, texts, lists)")
            return
        for f in kind.fields:
            if f.lo is not None and not f.lo <= s[f.key] <= f.hi:
                out.append(f"{what}: {f.label} {s[f.key]} is outside {f.lo} … {f.hi}")
        again = tried(f"{what}: settle", lambda: kind.settle(s))
        if again and (again.s != s or again.note):
            out.append(f"{what}: settling twice changes it: {s} -> {again.s} {again.note!r}")
        key = json.dumps(s, sort_keys=True)
        if shape and key not in sound:
            wrong = shape_problems(kind, s, what)
            out.extend(wrong)
            if not wrong:
                sound.add(key)

    # -- what it says about itself
    for k in ("id", "label", "set"):
        if not getattr(kind, k):
            out.append(f"no {k}")
    keys = [f.key for f in kind.fields]
    if sorted([*keys, *getattr(kind, "kept", ())]) != sorted(kind.start):    # ``kept``: saved, but nothing anyone types (task 0859c)
        out.append(f"start has {sorted(kind.start)}, the fields are {sorted(keys)}")
        return out
    for f in kind.fields:
        if f.lo is not None and (f.hi is None or not f.lo < f.hi):
            out.append(f"{f.label}: lo … hi is {f.lo} … {f.hi}")
        if f.table and any(not f.lo <= v <= f.hi for v in f.table):
            out.append(f"{f.label}: sizes of its table lie outside {f.lo} … {f.hi}")
        if not f.label:
            out.append(f"the setting {f.key} has no label")
    if set(kind.places) - {"face", "round", "line"} or not kind.places:
        out.append(f"places is {kind.places}")
    if not kind.tries:
        out.append("no tries: what may someone type?")
    from .. import materials_lib, ral
    for name, look in {**LOOKS, **kind.looks}.items():
        if look.material not in materials_lib.MATERIALS:
            out.append(f"look {name}: the library has no material {look.material!r}")
        if look.colour and not ral.parse_colour(look.colour):
            out.append(f"look {name}: {look.colour!r} is no RAL colour")

    # -- a new one
    s0 = dict(kind.start)
    keep = json.dumps(s0)
    settings("start", s0)
    if any(p.startswith("start") for p in out):
        return out
    names = _names(kind, s0)

    # -- typed
    for text in kind.tries + NONSENSE:
        t = tried(f"read({text[:20]!r})", lambda: kind.read(text, s0))
        if t is None:
            continue
        settings(f"typed {text[:20]!r}", t.s)
        if t.anyway is not None:
            settings(f"typed {text[:20]!r}, made anyway", t.anyway)
            if not t.note:
                out.append(f"typed {text[:20]!r}: another size was taken and nothing said")
        if text in kind.tries and t.s == s0 and not t.note and kind.read(kind.tries[0], s0).s != s0:
            out.append(f"typed {text!r}: nothing happened and nothing was said")
        if not text.strip() and not t.note:
            out.append("typed nothing: say what to type")
        shown = tried("text", lambda: kind.text(t.s))
        back = tried(f"read({shown!r})", lambda: kind.read(shown, t.s)) if shown else None
        if back and (back.anyway or back.s) != t.s:
            out.append(f"the box shows {shown!r}; typed again it gives {back.s}, not {t.s}")
        tried("notes", lambda: kind.notes(t.s) + "")

    # -- every size there is
    for f in kind.fields:
        for c in [c[0] for c in f.choices] or [None]:
            s = kind.settle({**s0, f.key: c}).s if c is not None else s0
            if c is not None:
                settings(f"{f.label} {c}", s)
            for g in kind.fields if c is not None else [f]:
                for v in kind.table(g.key, s) if g.lo is not None else ():
                    settings(f"{f.label} {c}, {g.label} {v}" if c is not None else f"{g.label} {v}", kind.with_(s, **{g.key: v}).s)

    # -- nonsense in a stored part
    for v in BAD:
        t = tried(f"settle({v!r})", lambda: kind.settle(v))
        if t:
            settings(f"stored {v!r}", t.s, False)
        for f in kind.fields:
            t = tried(f"settle({f.key}={v!r})", lambda: kind.settle({**s0, f.key: v}))
            if t:
                settings(f"stored {f.key}={v!r}", t.s, v is not None)
    for f in kind.fields:
        for v in (f.lo, f.hi) if f.lo is not None else ():
            t = kind.settle({**s0, f.key: v})
            settings(f"{f.label} at {v:g}", t.s)

    # -- sizes nobody thought of, always the same ones
    rnd = random.Random(kind.id)
    for i in range(16):
        s = {f.key: rnd.choice(f.choices)[0] if f.choices else rnd.choice((rnd.uniform(f.lo, f.hi), f.lo * (f.hi / f.lo) ** rnd.random()
                                                                         if f.lo > 0 else f.lo)) if f.lo is not None
             else rnd.random() < 0.5 if isinstance(s0[f.key], bool) else s0[f.key] for f in kind.fields}
        t = tried(f"settle({s})", lambda: kind.settle(s))
        if t:
            settings(f"{t.s}", t.s)

    # -- arrows
    for a in tried("arrows", lambda: kind.arrows(s0)) or []:
        who = f"arrow {a.key}"
        if a.key not in keys:
            out.append(f"{who}: no such setting")
            continue
        if not np.isfinite([*a.at, *a.along, a.value, a.per]).all() or not 0.999 < math.hypot(*a.along) < 1.001 or a.per <= 0:
            out.append(f"{who}: at {a.at}, along {a.along} (length 1), value {a.value}, per {a.per}")
        t = tried(f"{who}: pull", lambda: kind.pull(s0, a.key, a.value))
        if t and abs(float(t.s[a.key]) - float(s0[a.key])) > 1e-6 + abs(kind.field(a.key).step):
            out.append(f"{who}: not pulled at all it changes {s0[a.key]} to {t.s[a.key]}")
        for v in (a.value * 2, a.value / 2, 0.0, -1e9, 1e9, math.inf, math.nan):
            t = tried(f"{who}: pull to {v:g}", lambda: kind.pull(s0, a.key, v))
            if t:
                settings(f"{who} at {v:g}", t.s)
                if v in (a.value * 2, a.value / 2) and t.s == s0:
                    out.append(f"{who}: pulling it does nothing")
                elif math.isfinite(v) and _names(kind, t.s) != names:
                    out.append(f"{who} at {v:g}: other part names than before: a part would lose its look and its joint")

    # -- put down
    if "round" in kind.places:
        for d in (0.0, 0.1, 9.0, 40.0, 219.1, 1e7, math.nan):
            t = tried(f"fit(Ø {d:g})", lambda: kind.fit(s0, d))
            if t:
                settings(f"on Ø {d:g}", t.s)
    if "line" in kind.places:
        for pts in (((0, 0, 0), (0, 0, 1000)), ((0, 0, 0), (0, 0, 0)), ((5, 5, 5), (905, 5, 5), (905, 805, 5)), ((0, 0, 0), (1e7, 0, 0))):
            r = tried(f"drawn{pts}", lambda: kind.drawn(s0, pts))
            if r:
                settings(f"drawn {pts}", r[0].s)
                m = np.asarray(r[1], float)
                if m.shape != (4, 4) or abs(np.linalg.det(m[:3, :3]) - 1) > 1e-6:
                    out.append(f"drawn {pts}: its frame is {m.tolist()}")

    # -- joints
    seen = set()
    for j in tried("joints", lambda: kind.joints(s0)) or []:
        if j.moves not in {a for a, _n in names} or not j.moves:
            out.append(f"joint {j.name}: moves {j.moves!r}, which is no sub-assembly of it")
        if j.follows and j.follows not in seen:
            out.append(f"joint {j.name}: follows {j.follows!r}, which does not stand before it")
        if j.on and j.on not in seen:
            out.append(f"joint {j.name}: rides on {j.on!r}, which does not stand before it")
        if j.type not in ("ROTATE", "SLIDE") or abs(math.hypot(*j.along) - 1) > 1e-3:
            out.append(f"joint {j.name}: {j.type}, along {j.along}")
        seen.add(j.name)
    if json.dumps(kind.start) != keep or json.dumps(s0) != keep:
        out.append("it changes the settings it is given (its start values)")
    return list(dict.fromkeys(out))


def step_problems(kind: Kind, s=None) -> list:
    """The STEP solids against the mesh: the same outside sizes, the volume of the mesh's pieces melted together."""
    from . import step
    from ...demo_model import geom as G
    out = []
    s = s or kind.start
    for asm, ps in kind.parts(s).items():
        for name, (_look, pieces) in ps.items():
            m, sh = mesh_of(pieces), step.solid(pieces)
            lo, hi = _box(sh)
            size = float((m.v.max(0) - m.v.min(0)).max())
            off = max(np.abs(lo - m.v.min(0)).max(), np.abs(hi - m.v.max(0)).max())
            if off > 0.01 * size:
                out.append(f"{kind.id} {asm} {name}: the solid is {off:.2f} mm off the mesh")
            v, w = G.volume(sh), step.union_volume(pieces, volume(m)) or volume(m)
            if not 0.95 * w < v < 1.03 * w or not G.solids(sh):
                out.append(f"{kind.id} {asm} {name}: the solid has {v:.0f} mm3, the mesh {w:.0f}")
    return out


def _box(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    lo, hi = b.CornerMin(), b.CornerMax()
    return np.array((lo.X(), lo.Y(), lo.Z())), np.array((hi.X(), hi.Y(), hi.Z()))


if __name__ == "__main__":
    import sys
    import time
    bad = 0
    for k in [get(a) for a in sys.argv[1:] if not a.startswith("-")] or kinds().values():
        t0 = time.perf_counter()
        found = problems(k) + (step_problems(k) if "--step" in sys.argv else [])
        bad += len(found)
        print(f"{k.id}: {'right' if not found else f'{len(found)} problems'} ({time.perf_counter() - t0:.1f} s)", *found[:40], sep="\n  ")
    sys.exit(bool(bad))
