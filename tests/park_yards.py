"""Independent judge for ``core/park_plan`` (task 0895a, the independent tester): random yards and collision code of its own – nothing of
``core/park_ways`` is used. A yard is made from a number (``yard(seed)``); ``judge`` replays a ``Plan`` and lists every fault in words."""

from __future__ import annotations

import json
import math
import random
import re

import numpy as np

from fresing_render.core import park_plan as K, park_slots as P

FPS = 20.0
TOL = 0.01                         # m: what may go into something before it is a fault
TRIES = (0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3, 0.5, 0.8)
pi, rad = math.pi, math.radians


def wrap(a):
    return (a + pi) % (2 * pi) - pi


# =====================================================================================================================
# shapes
# =====================================================================================================================

def in_poly(poly, x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    a, b = np.asarray(poly, float), np.roll(np.asarray(poly, float), -1, axis=0)
    out = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            out ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return out


def rect_hits(poses, poly, x0, x1, y0, y1):
    """For every pose (x, y, heading …): does the rectangle x0 … x1, y0 … y1 of the body share ground with a polygon?"""
    q = np.asarray(poly, float)
    c, s = np.cos(poses[:, 3]), np.sin(poses[:, 3])
    dx, dy = q[None, :, 0] - poses[:, 0, None], q[None, :, 1] - poses[:, 1, None]
    u, w = c[:, None] * dx + s[:, None] * dy, c[:, None] * dy - s[:, None] * dx
    u1, w1 = np.roll(u, -1, 1), np.roll(w, -1, 1)
    t0, t1 = np.zeros_like(u), np.ones_like(u)
    for a, b, lo, hi in ((u, u1, x0, x1), (w, w1, y0, y1)):
        d = b - a
        flat = np.abs(d) < 1e-12
        dd = np.where(flat, 1.0, d)
        p, r = (lo - a) / dd, (hi - a) / dd
        p, r = np.minimum(p, r), np.maximum(p, r)
        off = flat & ((a <= lo) | (a >= hi))
        t0 = np.maximum(t0, np.where(flat, np.where(off, 2.0, 0.0), p))
        t1 = np.minimum(t1, np.where(flat, 1.0, r))
    hit = (t0 < t1 - 1e-12).any(1)
    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    return hit | in_poly(q, poses[:, 0] + c * mx - s * my, poses[:, 1] + s * mx + c * my)


class Thing:
    """An outline with a plane under and over it."""

    def __init__(self, who, lo, hi):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        self.who, self.poly, self.lo, self.hi = who, lo[:, :2], plane(lo), plane(hi)
        self.mid = self.poly.mean(0)
        self.reach = float(np.hypot(*(self.poly - self.mid).T).max())


def plane(p):
    if np.ptp(p[:, 2]) < 1e-9:
        return float(p[0, 2]), 0.0, 0.0
    m = p.mean(0)
    g = np.linalg.lstsq(p[:, :2] - m[:2], p[:, 2] - m[2], rcond=None)[0]
    return float(m[2] - g @ m[:2]), float(g[0]), float(g[1])


_PARTS = {}


def parts(v):
    """(x0, x1, y0, y1, underside, roof) of slices of its body – never more than is there – and its two mirrors."""
    k = (v.model.name, tuple(v.model.ends), v.model.width, v.height, v.clear, v.nose, v.tail, v.mirrors, tuple(v.roof))
    if k not in _PARTS:
        a, b = v.model.ends
        n = max(4, int(round((a + b) / 0.4)))
        x, w, ln = np.linspace(-b, a, n + 1), v.model.width / 2, a + b
        ch = getattr(v.model, "chassis", None)
        ax = [q.x - ch.line for q in ch.axles] if ch else [-0.3 * ln, 0.3 * ln]
        lo = np.interp(x, [-b, min(ax), max(ax), a], [v.tail, v.clear, v.clear, v.nose])
        r = sorted((a - q[0] * ln, q[1] * v.height) for q in v.roof)
        hi = np.interp(x, [q[0] for q in r], [q[1] for q in r])
        out = [(x[i], x[i + 1], -w, w, max(lo[i], lo[i + 1]), min(hi[i], hi[i + 1])) for i in range(n)]
        if v.mirrors:
            mx, far, z0, z1 = v.mirrors
            mx -= ch.line if ch else 0.0
            out += [(mx - 0.1, mx + 0.1, w, w + far, z0, z1), (mx - 0.1, mx + 0.1, -w - far, -w, z0, z1)]
        _PARTS[k] = out
    return _PARTS[k]


def tyres(v):
    ch = getattr(v.model, "chassis", None)
    if ch is None:
        a, b = v.model.ends
        w = v.model.width / 2 - 0.05
        return [(x, y) for x in (-0.8 * b, 0.0, 0.8 * a) for y in (-w, w)]
    out = []
    for q in ch.axles:
        for y in ((q.y,) if q.only else (-q.track / 2, q.track / 2)):
            out += [(q.x - ch.line, y - 0.08), (q.x - ch.line, y + 0.08)]
    return out


def solid(v, pose):
    """A standing vehicle as things."""
    x, y, z, h, p = pose
    c, s, t = math.cos(h), math.sin(h), math.tan(p)
    out = []
    for x0, x1, y0, y1, lo, hi in parts(v):
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        pts = np.array([(x + c * a * math.cos(p) - s * b, y + s * a * math.cos(p) + c * b, z + t * a) for a, b in q])
        out.append(Thing(v.name, pts + (0, 0, lo), pts + (0, 0, hi)))
    return out


def touches(v, poses, things, tol=TOL):
    """[(who, frame, m into it)] – the worst of each thing."""
    out = {}
    far = v.length + 1.0
    ps = parts(v)
    for t in things:
        near = np.hypot(poses[:, 0] - t.mid[0], poses[:, 1] - t.mid[1]) < far + t.reach
        if not near.any():
            continue
        q = np.flatnonzero(near)
        w = max(p[3] for p in ps)
        q = q[rect_hits(poses[q], t.poly, ps[0][0], max(p[1] for p in ps), -w, w)]
        if not len(q):
            continue
        for g in TRIES:
            if g < tol:
                continue
            bad = np.zeros(len(q), bool)
            for p in ps:
                bad |= part_hits(p, poses[q], t, g)
            if not bad.any():
                break
            q = q[bad]
            if out.get(t.who, (0, 0))[1] < g:
                out[t.who] = (int(q[0]), g)
    return [(k, f, g) for k, (f, g) in out.items()]


def part_hits(p, poses, t, g):
    x0, x1, y0, y1, lo, hi = p
    if x1 - x0 <= 2 * g or y1 - y0 <= 2 * g:
        gx, gy = min(g, 0.49 * (x1 - x0)), min(g, 0.49 * (y1 - y0))
    else:
        gx = gy = g
    # only the body's outside is pushed in: slices touch each other
    c = np.cos(poses[:, 4])
    k = float(c.min())
    hit = rect_hits(poses, t.poly, x0 * k + gx, x1 * k - gx, y0 + gy, y1 - gy)
    if not hit.any():
        return hit
    xc = 0.5 * (x0 + x1)
    ch, sh, tp = np.cos(poses[:, 3]), np.sin(poses[:, 3]), np.tan(poses[:, 4])
    wx, wy, z = poses[:, 0] + ch * xc, poses[:, 1] + sh * xc, poses[:, 2] + tp * xc
    r = 0.5 * (x1 - x0)
    for (z0, gx_, gy_), low in ((t.hi, True), (t.lo, False)):
        at = z0 + gx_ * wx + gy_ * wy
        e = min(g, 0.05) + r * np.abs(tp - gx_ * ch - gy_ * sh)
        hit &= (z + lo < at - e) if low else (z + hi > at + e)
    return hit


# =====================================================================================================================
# the site as it stands
# =====================================================================================================================

def carried(site, on, at, pts):
    """Points as written down -> with the decks standing ``at`` {deck: At}."""
    p = np.array(pts, float).reshape(-1, 3)
    decks = {d.id: d for d in site.decks}
    while on:
        d, a = decks[on], at[on]
        c, s = math.cos(d.heading), math.sin(d.heading)
        q = p - np.array(d.hinge)
        f, w, u = c * q[:, 0] + s * q[:, 1], -s * q[:, 0] + c * q[:, 1], q[:, 2]
        f, u = f * math.cos(a.tilt) - u * math.sin(a.tilt) + a.ahead, f * math.sin(a.tilt) + u * math.cos(a.tilt) + a.lift
        p = np.column_stack([c * f - s * w, s * f + c * w, u]) + np.array(d.hinge)
        on = d.on
    return p


def ats(site, states):
    return {d.id: d.states[states.get(d.id, d.road)] for d in site.decks}


def blocks(site, at):
    return [Thing(b.id, carried(site, b.on, at, [(*p, b.z0) for p in b.outline]), carried(site, b.on, at, [(*p, b.z1) for p in b.outline]))
            for b in site.blocks]


def place(site, slot, at, v, backwards):
    """Where the reference point of a vehicle in a place is: (x, y, z, heading, pitch)."""
    d = 0.5 * slot.length * math.cos(slot.slope)
    c, s, t = math.cos(slot.heading), math.sin(slot.heading), math.tan(slot.slope)
    a, b = carried(site, slot.on, at, [(slot.at[0] + k * d * c, slot.at[1] + k * d * s, slot.at[2] + k * d * t) for k in (-1, 1)])
    m, e = 0.5 * (a + b), (b - a) / np.linalg.norm(b - a)
    room = max(0.0, slot.length - v.length) / 2 * {"middle": 0, "front": 1, "rear": -1}[slot.stand]
    half = 0.5 * (v.model.ends[0] - v.model.ends[1])
    q = m + e * (room + (half if backwards else -half))
    h, p = math.atan2(e[1], e[0]), math.asin(e[2])
    return np.array((*q, wrap(h + pi), -p) if backwards else (*q, h, p))


def ground(v, z=0.0):
    x, y, h = v.at
    half = 0.5 * (v.model.ends[0] - v.model.ends[1])
    return np.array((x - half * math.cos(h), y - half * math.sin(h), z, h, 0.0))


class Ground:
    """What wheels may stand on, with the decks standing so."""

    def __init__(self, site, at, states):
        self.floors = [(np.array(f.outline), f.z) for f in site.floors]
        self.open = not site.floors
        self.lanes = [(carried(site, q.on, at, q.points), q.width) for q in site.lanes
                      if not q.open and all(states.get(d) == s for d, s in q.needs.items())]

    def heights(self, x, y, tol=TOL, gap=TOL):
        """A list of (is there, height) for points."""
        out = []
        if self.open:
            out.append((np.ones(len(x), bool), np.zeros(len(x))))
        for o, z in self.floors:
            there = in_poly(o, x, y)
            for a, b in zip(o, np.roll(o, -1, 0)):                # the edge itself counts
                there |= _off(x, y, a, b)[0] < tol
            out.append((there, np.full(len(x), z)))
        for p, w in self.lanes:
            best, zz = np.full(len(x), np.inf), np.zeros(len(x))
            for i, (a, b) in enumerate(zip(p[:-1], p[1:])):
                d, f = _off(x, y, a[:2], b[:2])
                e = (b - a)[:2] / math.hypot(*(b - a)[:2])        # its ends are square, not round
                u = (x - a[0]) * e[0] + (y - a[1]) * e[1]
                d = np.where(((u < -gap) & (i == 0)) | ((u > math.hypot(*(b - a)[:2]) + gap) & (i == len(p) - 2)), np.inf, d)
                zz = np.where(d < best, a[2] + f * (b[2] - a[2]), zz)
                best = np.minimum(best, d)
            out.append((best < w / 2 + tol, zz))
        return out


def _off(x, y, a, b):
    d = b - a
    f = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - a[0] - f * d[0], y - a[1] - f * d[1]), f


def footing(v, poses, g: Ground, kerbs):
    """Faults of the wheels and the underside."""
    out = []
    ch, sh, tp, cp = np.cos(poses[:, 3]), np.sin(poses[:, 3]), np.tan(poses[:, 4]), np.cos(poses[:, 4])
    worst = {}
    for a, b in tyres(v):
        x, y, z = poses[:, 0] + ch * a * cp - sh * b, poses[:, 1] + sh * a * cp + ch * b, poses[:, 2] + tp * a
        near = np.full(len(x), np.inf)
        flat = np.zeros(len(x), bool)
        for there, h in g.heights(x, y, 0.03, 0.3):               # 0.3: lanes hang together over a gap of that much
            flat |= there
            near = np.where(there, np.minimum(near, np.abs(h - z)), near)
        for bad, word in ((~flat, "a wheel stands on nothing"), (flat & (near > 0.10), "a wheel is not on its floor by m")):
            if bad.any():
                i = int(np.flatnonzero(bad)[0])
                worst.setdefault(word, (i, round(float(np.min(near[bad])), 2) if word.endswith("m") else int(bad.sum())))
        for k in kerbs:
            q = in_poly(k.poly, x, y)
            if q.any():
                lo, hi = (p[0] + p[1] * x + p[2] * y for p in (k.lo, k.hi))
                q &= (hi > z + 0.04) & (lo < z + 0.3)
                if q.any():
                    worst.setdefault(f"a wheel is in {k.who}", (int(np.flatnonzero(q)[0]), int(q.sum())))
    for x0, x1, _y0, _y1, lo, _hi in parts(v)[:-2 if v.mirrors else None]:
        a = 0.5 * (x0 + x1)
        x, y, z = poses[:, 0] + ch * a * cp, poses[:, 1] + sh * a * cp, poses[:, 2] + tp * a
        for there, h in g.heights(x, y, 0.0):
            into = np.where(there & (h < z + 0.7), h - (z + lo), -9.0)
            if into.max() > TOL:
                i = int(into.argmax())
                if worst.get("its underside is in the ground by m", (0, 0))[1] < into[i]:
                    worst["its underside is in the ground by m"] = (i, round(float(into[i]), 3))
    return [f"{k}: {n} (frame {i})" for k, (i, n) in worst.items()] + out


# =====================================================================================================================
# the judge
# =====================================================================================================================

UGLY = re.compile(r"\bNone\b|\bnan\b|\binf\b|Traceback|Error\b|object at|[{}<>\[\]]|dtype|np\.|float64|\\\\|  |''|\"\"|0x")


def sentence(t) -> str:
    """"" = a sentence for the user; else what is wrong with it."""
    if not isinstance(t, str) or len(t.split()) < 3:
        return f"not a sentence: {t!r}"
    m = UGLY.search(t)
    return f"{m.group(0)!r} in {t!r}" if m else ""


def judge(plan, start: dict, names=None, unloading=False, wishes=None, gap=2.0, goals=None, only=None, stood=None) -> list:
    """Every fault of a plan, as (kind, text). ``start`` = {name: (slot, enter) or None = on the ground}."""
    site, cars, out = plan.site, plan.vehicles, []
    wishes = wishes or {}

    wide = set()                                                  # steps whose track ran off its line: what follows from that is marked

    def no(kind, text):
        if any(text.startswith(q + ":") for q in wide) and kind in ("place", "steering", "goes through", "footing", "meets"):
            kind += " (ran wide)"
        out.append((kind, text))
    level = min((f.z for f in site.floors), key=abs, default=0.0)
    slots = {s.id: s for s in site.slots}
    decks = {d.id: d for d in site.decks}
    where = dict(start)
    states = dict(stood) if stood else {d.id: (d.road if unloading or not d.now else d.now) for d in site.decks}
    tracks, first = {}, {}
    for s in plan.steps:                                          # the drives as they really are
        if s.kind != "drive":
            continue
        t = s.track(FPS)
        z, p = s.lie(t)
        poses = np.column_stack([t.x, t.y, z, t.heading, p])
        tracks[id(s)] = (s.start + np.arange(len(t)) / FPS, poses, t)
        first.setdefault(s.who, []).append(s)
        if np.abs(t.off).max() > 0.01:
            wide.add(s.text)
        if not np.isfinite(poses).all():
            no("nan", f"{s.text}: the track holds numbers that are none")
            return out
        if abs(t.seconds - s.seconds) > 0.15:
            no("time", f"{s.text}: lasts {t.seconds:.2f} s, the step says {s.seconds:.2f}")
    dr = [s for s in plan.steps if s.kind == "drive"]
    for d in plan.steps:
        if d.kind == "deck":
            for s in plan.steps:
                if s is not d and s.start < d.end - 0.01 and s.end > d.start + 0.01:
                    no("deck while driving", f"{d.text} {d.start:.1f}–{d.end:.1f} while {s.text} {s.start:.1f}–{s.end:.1f}")
    for a, b in zip(dr, dr[1:]):
        w = wishes.get(b.who)
        g = gap if w is None or w.gap is None else w.gap
        if g >= 0 and b.start < a.end + g - 0.02 and not any(q.kind == "deck" and a.end <= q.start + 0.01 and q.end <= b.start + 0.01 for q in plan.steps):
            no("gap", f"{b.who} sets off {b.start - a.end:.2f} s after {a.who} stands, asked {g}")

    def stands(n, at):
        q = where[n]
        return ground(cars[n], level) if q is None else place(site, slots[q[0]], at, cars[n], q[1] == "backwards")

    at = ats(site, states)
    clash0 = set()                                                # who stood in something from the start: not the planner's
    n_ = [n for n in cars if where.get(n, 0) != 0 and (where[n] is not None or cars[n].at is not None)]
    for i, n in enumerate(n_):
        p = stands(n, at)[None]
        clash0 |= {(n, w) for w, *_ in touches(cars[n], p, blocks(site, at))}
        for m in n_[:i]:
            if touches(cars[n], p, solid(cars[m], stands(m, at))):
                clash0 |= {(n, m), (m, n)}
    for s in plan.steps:
        if s.kind == "deck":
            if s.who not in decks or states.get(s.who) != s.was or s.to not in decks[s.who].states:
                no("deck order", f"{s.text}: it stood {states.get(s.who)}, the step says {s.was} -> {s.to}")
                return out
            a, b = decks[s.who].states[s.was], decks[s.who].states[s.to]
            for f in np.linspace(0, 1, 9):
                mid = {**ats(site, states), s.who: P.At(*(q + (r - q) * f for q, r in ((a.lift, b.lift), (a.tilt, b.tilt), (a.ahead, b.ahead))))}
                bl = blocks(site, mid)
                pos = {n: stands(n, mid) for n in n_ if n in where}
                for i, n in enumerate(pos):
                    for w, _f, g in touches(cars[n], pos[n][None], [*bl, *(t for m in list(pos)[:i] for t in solid(cars[m], pos[m]))]):
                        if (n, w) not in clash0:
                            clash0.add((n, w))
                            no("deck touches", f"{s.text}: {n} ({where[n]}) and {w} by {g} m")
            states[s.who] = s.to
            continue
        n, v = s.who, cars[s.who]
        at = ats(site, states)
        T, poses, tr = tracks[id(s)]
        sl = slots[s.slot]
        # ---- where it begins and ends
        inside = place(site, sl, at, v, s.enter == "backwards")
        g = (goals or {}).get(n, v.at)
        wait = None if g is None else ground(P.Vehicle(n, v.model, g), level)
        for q, want, word in ((poses[0], inside if s.out else wait, "starts"), (poses[-1], wait if s.out else inside, "ends")):
            if want is None:
                continue
            off, turn = float(np.linalg.norm(q[:3] - want[:3])), abs(math.degrees(wrap(q[3] - want[3])))
            if off > 0.02 or turn > 0.5 or abs(math.degrees(q[4] - want[4])) > 0.7:
                no("place", f"{s.text}: {word} {off:.3f} m and {turn:.2f}° off (pitch {math.degrees(q[4] - want[4]):.2f}°)")
        if (where.get(n) is not None) != s.out:
            no("order", f"{s.text}: it stood {where.get(n)}")
        if not s.out and any(q and q[0] == s.slot for m, q in where.items() if m != n):
            no("order", f"{s.text}: somebody stands there")
        need = {**({q: r for q, r in next(ln for ln in site.lanes if ln.id == sl.lane).needs.items()} if sl.lane else {}), **sl.needs}
        if any(states.get(d) != r for d, r in need.items()):
            no("deck order", f"{s.text}: needs {need}, decks stand {states}")
        why = P.fits(sl, v)
        if why:
            no("fits", f"{s.text}: {why}")
        if s.enter not in sl.enter:
            no("enter", f"{s.text}: {s.enter} is not allowed")
        for q in sl.free:
            if any(r and r[0] == q for r in where.values()):
                no("free", f"{s.text}: {q} should be empty")
        if not s.out:
            for q in sl.after:
                if any(e and e[0] == q for m, e in plan.standing.items() if m != n) and not any(r and r[0] == q for r in where.values()):
                    no("after", f"{s.text}: {q} should be filled before")
        # ---- the way itself
        dx, dy = np.diff(poses[:, 0]), np.diff(poses[:, 1])
        ds, dh = np.hypot(dx, dy), np.abs(wrap(np.diff(poses[:, 3])))
        if ds.max(initial=0) > 6.0 / FPS + 0.05:
            no("jump", f"{s.text}: jumps {ds.max():.2f} m in a frame")
        r = v.model.limits(0.0).r_min
        if r > 0:
            k = ds > 0.03
            if k.any() and (dh[k] / ds[k]).max() * r > 1.03:
                no("steering", f"{s.text}: bends at {1 / (dh[k] / ds[k]).max():.2f} m, its smallest circle is {r:.2f} m")
        run = np.abs(wrap(np.arctan2(dy, dx) - poses[:-1, 3]))
        k = ds > 0.02
        if (np.minimum(run, pi - run)[k] > rad(6)).any():
            no("sideways", f"{s.text}: moves sideways")
        for q in tr.notes:
            if "wide" in q or "tight" in q and "slow" not in q:
                no("drive note", f"{s.text}: {q}")
        if np.abs(tr.off).max() > 0.01:
            no("off the path", f"{s.text}: {np.abs(tr.off).max():.3f} m")
        w = wishes.get(n)
        if w is not None:
            fast = float(np.abs(tr.u).max())
            if w.speed and fast > w.speed * 1.01 + 0.005:
                no("speed", f"{s.text}: {fast:.2f} m/s, asked {w.speed}")
            if (not s.out or not unloading) and w.enter and s.enter != w.enter and not s.out:
                no("wish enter", f"{s.text}: {s.enter}, asked {w.enter}")
            if w.slot and not unloading and s.slot != w.slot:
                no("wish slot", f"{s.text}: asked {w.slot}")
            if s.out == unloading:
                half = 0.5 * (v.model.ends[0] - v.model.ends[1])
                for vx, vy in w.via:
                    d = min(np.hypot(poses[:, 0] + e * np.cos(poses[:, 3]) - vx, poses[:, 1] + e * np.sin(poses[:, 3]) - vy).min() for e in (0, half))
                    if d > 0.3:
                        no("wish via", f"{s.text}: {d:.2f} m from the point {vx:.1f}, {vy:.1f}")
        mv = np.flatnonzero(ds > 0.005)
        beside = sl.lane and next(ln for ln in site.lanes if ln.id == sl.lane).open and "K" in sl.id
        if len(mv) and not beside:
            i = mv[0] if s.out else mv[-1]
            ahead = run[i] < pi / 2
            if ahead != ((s.enter == "forwards") != s.out):
                no("really " + s.enter, f"{s.text}: the last bit is driven {'forwards' if ahead else 'backwards'}")
        # ---- what is in the way
        bl = blocks(site, at)
        for w_, f, g in touches(v, poses, bl):
            if (n, w_) not in clash0:
                no("goes through", f"{s.text}: {w_} by {g} m at {T[f]:.1f} s, {poses[f].round(2).tolist()}")
        if (n, "ground") not in clash0:
            for q in footing(v, poses, Ground(site, at, states), bl):
                if not any((n, b.who) in clash0 and b.who in q for b in bl):
                    no("footing", f"{s.text}: {q}")
        for m in n_:
            if m == n or (n, m) in clash0:
                continue
            o = cars[m]
            mine = [q for q in first.get(m, ()) if q.end > s.start + 1e-6 and q.start < s.end - 1e-6]
            if not mine:                                          # where it stands now
                past = [q for q in first.get(m, ()) if q.end <= s.start + 1e-6]
                pose = _after(site, slots, at, o, past[-1], goals, level) if past else stands(m, at) if m in where else None
                if pose is not None:
                    for _w, f, g in touches(v, poses, solid(o, pose)):
                        no("goes through", f"{s.text}: {m}, which stands, by {g} m at {T[f]:.1f} s, {poses[f].round(2).tolist()}")
                continue
            q = mine[-1]
            To, Po, _ = tracks[id(q)]
            i = np.clip(np.round((T - To[0]) * FPS).astype(int), 0, len(To) - 1)
            other = Po[i]
            close = np.flatnonzero(np.hypot(*(poses[:, :2] - other[:, :2]).T) < v.length + o.length)
            least = 9.0
            for f in close[::2]:
                both = q.start <= T[f] <= q.end
                a, b = o.model.ends
                c, e = math.cos(other[f, 3]), math.sin(other[f, 3])
                po = np.array([(other[f, 0] + c * x - e * y, other[f, 1] + e * x + c * y) for x, y in
                               ((-b, -o.width / 2), (a, -o.width / 2), (a, o.width / 2), (-b, o.width / 2))])
                for room in (-0.02, 0.27) if both else (-0.02,):
                    if room < least and rect_hits(poses[f:f + 1], po, -v.model.ends[1] - room, v.model.ends[0] + room,
                                                      -v.width / 2 - room, v.width / 2 + room)[0]:
                        least = room
                        no("meets" if room > 0 else "goes through", f"{s.text}: {m}, {'driving too' if both else 'just parked'}, "
                           f"{'nearer than 0.27 m' if room > 0 else 'touched'} at {T[f]:.1f} s")
        where[n] = None if s.out else (s.slot, s.enter)
        clash0 = {q for q in clash0 if n not in q}
    # ---- the end
    now = {n: q for n, q in where.items() if q is not None}
    if now != plan.standing:
        no("standing", f"{plan.standing}, driven: {now}")
    if site.decks and {**states} != {**states, **plan.states}:
        no("states", f"{plan.states}, moved: {states}")
    if site.decks and any(states[d.id] != d.road for d in site.decks) and plan.steps and plan.standing and not plan.notes:
        no("road", f"decks left standing {states} and nothing is said")
    for n in names or ():
        if n not in plan.refused and (n in now) == unloading and n not in (only or ()):
            no("forgotten", f"{n} is neither in its place nor refused")
        if n in plan.refused and not unloading and n in now:
            no("forgotten", f"{n} is refused and stands in {now[n]}")
    for q in (*plan.refused.values(), *plan.notes):
        why = sentence(q)
        if why:
            no("words", why)
    order = [s.who for s in dr]
    for n, w in wishes.items():
        if w.turn is not None and n in order and order.index(n) != w.turn - 1 and not any(n in q for q in plan.notes):
            no("wish turn", f"{n} drives as number {order.index(n) + 1}, asked {w.turn}, nothing said (notes {plan.notes})")
    return out


def _after(site, slots, at, o, s, goals, level):
    if s.out:
        g = (goals or {}).get(o.name, o.at)
        return ground(P.Vehicle(o.name, o.model, g), level)
    return place(site, slots[s.slot], at, o, s.enter == "backwards")


def digest(plan, fine=6):
    return json.dumps([[s.kind, s.who, round(s.start, fine), round(s.seconds, fine), s.slot, s.enter, s.was, s.to,
                        None if s.way is None else [round(s.way.length, fine), s.way.changes]] for s in plan.steps] +
                      [sorted(plan.refused.items()), plan.notes, sorted(plan.standing.items())])


# =====================================================================================================================
# random yards
# =====================================================================================================================

LIGHT = (("car", "Small car"), ("car", "Small car"), ("car", "Car"), ("car", "Car"), ("car", "Van"))
HEAVY = (("truck", "Truck, two axles"), ("truck", "Tractor unit"), ("forklift", "Forklift"), ("tracked", "Excavator"), ("truck", "Truck, three axles"))


def _free(site, cars, v) -> bool:
    p = ground(v)
    at = ats(site, site.states())
    if touches(v, p[None], blocks(site, at), 0.01) or footing(v, p[None], Ground(site, at, site.states()), blocks(site, at)):
        return False
    big = P.Vehicle(v.name, v.model, v.at, height=9.0, roof=((0, 1), (1, 1)))
    return not any(touches(big, p[None], solid(o, ground(o))) or math.dist(o.at[:2], v.at[:2]) < 0.5 * (o.width + v.width) + 0.6 for o in cars)


def scatter(rng, site, n, box, kinds, heading=None, tries=60):
    """n vehicles that stand free of everything."""
    cars = []
    for i in range(n):
        kind, preset = rng.choice(kinds)
        for _ in range(tries):
            h = rng.uniform(-pi, pi) if heading is None else heading + rng.uniform(-0.15, 0.15)
            v = P.vehicle(f"V{i + 1}", kind, preset, at=(rng.uniform(*box[0]), rng.uniform(*box[1]), h))
            if _free(site, cars, v):
                cars.append(v)
                break
    return cars


def _bays(rng):
    """A yard with rows of bays, things in the way, sometimes a painted lane."""
    n, a = rng.randint(2, 7), rng.choice([rad(90), rad(90), rad(60), rad(45), rng.uniform(rad(30), rad(90)), 0.0])
    big = rng.random() < 0.15
    kinds = HEAVY if big else LIGHT
    ln, w = (12.0, 3.6) if big else (rng.uniform(5.0, 6.2), rng.uniform(2.3, 3.0))
    if a == 0.0:
        ln, w = (14.0, 3.2) if big else (rng.uniform(6.2, 7.5), rng.uniform(2.1, 2.5))
    aisle = rng.uniform(12, 20) if big else rng.uniform(4.0, 10.0)
    lane = rng.random() < 0.5
    pre = "K" if a == 0 else "A"
    words = {"lane": "lane"} if lane else {}
    if rng.random() < 0.15:
        words["enter"] = rng.choice(["forwards", "backwards"])
    if rng.random() < 0.15:
        words["stand"] = rng.choice(["front", "rear"])
    slots = [*P.bays(pre, (0, aisle / 2), 0, n, a, ln, w, side="left", **words)]
    if rng.random() < 0.5:
        slots += P.bays(pre + "R", (0, -aisle / 2), 0, n, a, ln, w, side="right", **words)
    far = max(max(s.at[0] for s in slots) + ln, 14.0)
    deep = aisle / 2 + 0.5 * (ln * math.sin(a) + w) + ln
    lanes = [P.Lane("lane", [(-34, 0, 0), (far + 6, 0, 0)], min(aisle, 6.0), open=True, one_way=rng.random() < 0.6)] if lane else []
    fl = [P.Floor("yard", ((-42, -deep - 2), (far + 9, -deep - 2), (far + 9, deep + 2), (-42, deep + 2)))] if rng.random() < 0.8 else []
    bl = []
    if rng.random() < 0.5:
        y = max(s.at[1] for s in slots) + 0.5 * (ln * math.sin(a) + w * abs(math.cos(a))) + 0.3
        bl += rng.choice([P.kerb, P.wall])("back", [(-2, y), (far, y)])
    for i in range(rng.randint(0, 6)):
        x, y = rng.uniform(-24, far + 4), rng.uniform(-deep, deep)
        b = P.post(f"post {i + 1}", x, y, rng.uniform(0.15, 0.5), 5.0)
        if rng.random() < 0.25:
            t = rng.uniform(0, pi)
            b = P.wall(f"low wall {i + 1}", [(x, y), (x + 3 * math.cos(t), y + 3 * math.sin(t))], 0.2, rng.choice([0.12, 1.0, 2.5]))[0]
        q = Thing("", [(*p, 0) for p in b.outline], [(*p, 1) for p in b.outline])
        ok = all(not rect_hits(np.array([[*s.at[:2], 0, s.heading, 0]]), q.poly, -s.length / 2 - .1, s.length / 2 + .1, -s.width / 2 - .1, s.width / 2 + .1)[0]
                 for s in slots)
        if ok and (abs(y) > 3.5 or not lane or rng.random() < 0.1):
            bl.append(b)
    site = P.Site("bays", slots, lanes, (), bl, fl)
    return site, scatter(rng, site, rng.randint(1, 8), ((-36, -6), (-min(deep, 9), min(deep, 9))), kinds, None if rng.random() < 0.5 else 0.0)


def _garages(rng):
    n, w, door = rng.randint(1, 3), rng.uniform(2.8, 3.6), rng.uniform(2.35, 2.9)
    door = min(door, w - 0.1)
    deep, front = rng.uniform(5.6, 7.0), rng.uniform(6.0, 14.0)
    x0 = -0.5 * (w + 0.2) * n
    bl, slots, fl = [], [], [P.Floor("yard", ((-16, -front), (16, -front), (16, 0), (-16, 0)))]
    edge = -16.0
    for i in range(n):
        c = x0 + (i + 0.5) * (w + 0.2)
        bl += P.wall(f"front {i + 1}", [(edge, 0.1), (c - door / 2, 0.1)])
        edge = c + door / 2
        bl += P.wall(f"garage {i + 1}", [(c - w / 2 - 0.1, 0), (c - w / 2 - 0.1, deep + 0.1), (c + w / 2 + 0.1, deep + 0.1), (c + w / 2 + 0.1, 0)], 0.18)
        slots.append(P.Slot(f"garage {i + 1}", (c, 0.4 + (deep - 0.5) / 2, 0), pi / 2, deep - 0.5, min(door, 2.4), rng.choice([2.2, 2.7]),
                            enter=rng.choice([("forwards", "backwards"), ("backwards",), ("forwards",)])))
        fl.append(P.Floor(f"floor {i + 1}", ((c - w / 2, -0.2), (c + w / 2, -0.2), (c + w / 2, deep), (c - w / 2, deep))))
    bl += P.wall("front last", [(edge, 0.1), (16, 0.1)])
    if rng.random() < 0.6:
        bl += P.wall("fence", [(-16, -front - 0.15), (16, -front - 0.15)])
    if rng.random() < 0.4:
        bl.append(P.post("lamp", rng.uniform(-6, 6), rng.uniform(-front + 1, -4), 0.2, 5))
    site = P.Site("garages", slots, (), (), bl, fl)
    return site, scatter(rng, site, rng.randint(1, n + 1), ((-14, 14), (-front + 1.2, -1.5)), LIGHT, rng.choice([None, 0.0, pi]))


def _truck(rng):
    """A truck with a lower deck, an upper one that tilts or lifts, and ramps."""
    low, up = rng.uniform(0.45, 0.9), rng.uniform(2.35, 2.75)
    n = rng.choice([1, 2, 2])
    one = rng.uniform(4.5, 5.2)
    back = -(n * (one + 0.3) + 0.4)
    ramp = low / math.sin(rad(rng.uniform(7, 15)))
    how = rng.choice(["tilt", "lift", "tilt"])
    down = P.At(tilt=math.asin(min((up - low - 0.05) / -back, 0.5))) if how == "tilt" else P.At(lift=low + 0.05 - up)
    heavy = rng.choice([None, 2000.0 * n, 2600.0])
    decks = [P.Deck("upper", {"road": P.At(), "down": down}, (0, 0, up), seconds=rng.uniform(5, 20), weight=heavy),
             P.Deck("ramps", {"road": P.At(ahead=ramp), "out": P.At()}, (back, 0, low), seconds=5)]
    w = rng.uniform(2.2, 2.5)
    out = {"ramps": "out"}
    lanes = [P.Lane("ramps", [(back - ramp * math.cos(math.asin(low / ramp)), 0, 0), (back, 0, low)], w, needs=out),
             P.Lane("below", [(back, 0, low), (0, 0, low)], w, needs={"upper": "road"}),
             P.Lane("above", [(back, 0, up), (0, 0, up)], w, on="upper", needs={"upper": "down"})]
    slots = []
    for lane, z, h, on in (("below", low, up - low - 0.12, ""), ("above", up, rng.choice([1.55, 1.7, 2.0]), "upper")):
        slots += [P.Slot(f"{lane} {i + 1}", (-0.2 - one / 2 - i * (one + 0.3), 0, z), 0.0, one, 2.05, h, rng.choice([1800, 2600]), lane=lane, on=on,
                         enter=rng.choice([("forwards", "backwards"), ("forwards", "backwards"), ("forwards",)])) for i in range(n)]
    s = w / 2 + 0.06
    bl = [P.Block("upper plate", ((back, -w / 2), (0, -w / 2), (0, w / 2), (back, w / 2)), up - 0.08, up, "upper"),
          P.Block("cab", ((0.1, -1.25), (2.4, -1.25), (2.4, 1.25), (0.1, 1.25)), 0.3, 2.3),
          *(P.post(f"post {x:.0f} {y:.0f}", x, y, 0.1, up) for x in (-0.3, back + 0.3) for y in (s, -s))]
    t = P.Site("truck", slots, lanes, decks, bl)
    k = rng.choice([0.0, 0.0, rng.uniform(-0.6, 0.6)])
    if rng.random() < 0.3:
        site = t.moved(8, 0, k)
    else:
        site = P.join(P.yard(rng.uniform(56, 80), rng.uniform(16, 34), -14, 0), t.moved(8, 0, k))
    return site, scatter(rng, site, rng.randint(1, 2 * n + 1), ((-34, back - ramp - 2), (-7, 7)), LIGHT, rng.choice([0.0, None]))


def _ship(rng):
    n, z = rng.randint(2, 4), rng.uniform(0.6, 1.8)
    long = z / math.sin(rad(rng.uniform(4, 8)))
    ys = [(k - (n - 1) / 2) * 2.7 for k in range(n)]
    ramp = P.Lane("stern ramp", [(-long, 0, 0), (0, 0, z)], 5.0)
    lanes = [P.Lane(f"lane {k + 1}", [(0, 0, z), (4, 0, z), (20, y, z), (40, y, z)], 2.4, 2.4) for k, y in enumerate(ys)]
    slots = [q for ln in lanes for q in P.in_lane(ln, [rng.uniform(4.6, 5.2)] * rng.randint(1, 3), 0.3, width=2.05)]
    s = 0.5 * n * 2.7 + 0.6
    side = [*P.wall("side left", [(0, s), (41, s)], 0.2, 4 + z), *P.wall("side right", [(0, -s), (41, -s)], 0.2, 4 + z),
            *P.wall("bow", [(40.8, -s), (40.8, s)], 0.2, 4 + z)]
    fl = [P.Floor("quay", ((-long - 45, -12), (-long + 0.5, -12), (-long + 0.5, 12), (-long - 45, 12)))]
    site = P.Site("ship", slots, (ramp, *lanes), (), side, fl).moved(0, 0, rng.uniform(-pi, pi) if rng.random() < 0.3 else 0.0)
    q = P.Site("ship", slots, (ramp, *lanes), (), side, fl)
    cars = scatter(rng, q, rng.randint(2, 8), ((-long - 42, -long - 4), (-10, 10)), LIGHT, rng.choice([0.0, None]))
    if site != q:
        h = site.slots[0].heading - q.slots[0].heading
        cars = [moved_car(v, 0, 0, h) for v in cars]
    return site, cars


def moved_car(v, x, y, h):
    c, s = math.cos(h), math.sin(h)
    from dataclasses import replace
    return replace(v, at=(x + c * v.at[0] - s * v.at[1], y + s * v.at[0] + c * v.at[1], v.at[2] + h))


def _roomy(rng):
    """Wide open ground, places far apart, nothing in the way: everybody that fits gets in."""
    n = rng.randint(1, 6)
    slots = [P.Slot(f"S{i + 1}", (rng.uniform(-3, 3) + 12 * (i % 3), 14 * (i // 3) + rng.uniform(-2, 2), 0), rng.uniform(-pi, pi), 6.5, 2.8) for i in range(n)]
    site = P.join(P.yard(110, 90, -10, 5), P.Site("open", slots)) if rng.random() < 0.6 else P.Site("open", slots)
    return site, scatter(rng, site, rng.randint(1, n), ((-45, -14), (-20, 25)), LIGHT)


def _lift(rng):
    """A car lift: one place on a deck that goes up, one place under it."""
    w = 2.5
    decks = [P.Deck("lift", {"down": P.At(), "up": P.At(lift=2.0)}, (0, 0, 0.15), now="down", road=rng.choice(["down", "up"]), seconds=9)]
    lanes = [P.Lane("on", [(-3.4, 0, 0), (-2.6, 0, 0.15), (2.6, 0, 0.15)], w, on="lift", needs={"lift": "down"})]
    slots = [P.Slot("lift", (0, 0, 0.15), 0, 5.0, 2.1, 2.7, 3000, lane="on", on="lift"),
             P.Slot("under", (0, 0, 0), 0, 5.2, 2.3, 1.9, needs={"lift": "up"})]
    bl = [P.Block("plate", ((-2.6, -w / 2), (2.6, -w / 2), (2.6, w / 2), (-2.6, w / 2)), 0.05, 0.15, "lift"),
          *(P.post(f"column {y}", 0.0, y, 0.25, 4.0) for y in (1.55, -1.55))]
    site = P.Site("lift", slots, lanes, decks, bl)
    return site, scatter(rng, site, rng.randint(1, 3), ((-28, -8), (-8, 8)), LIGHT, rng.choice([0.0, None]))


FAMILIES = ((_bays, 40), (_garages, 14), (_truck, 18), (_ship, 10), (_roomy, 12), (_lift, 6))


def wishes(rng, site, cars) -> dict:
    out = {}
    for v in cars:
        if rng.random() > 0.35:
            continue
        w = {}
        if rng.random() < 0.4:
            w["slot"] = rng.choice(site.slots).id
        if rng.random() < 0.3:
            w["turn"] = rng.randint(1, len(cars) + (rng.random() < 0.1))
        if rng.random() < 0.3:
            w["enter"] = rng.choice(["forwards", "backwards"])
        if rng.random() < 0.25:
            x, y, h = v.at
            d, t = rng.uniform(5, 12), h + rng.uniform(-0.6, 0.6)
            w["via"] = [(x + d * math.cos(t), y + d * math.sin(t))]
        if rng.random() < 0.3:
            w["speed"] = round(rng.uniform(0.4, 4.0), 2)
        if rng.random() < 0.3:
            w["gap"] = rng.choice([0, 1.5, 6, -4, -15, K.SOON])
        out[v.name] = K.Wish(**w)
    return out


def yard(seed, most=99):
    """(site, vehicles, wishes, gap, family) – always the same for a number; ``most`` = only the first so many vehicles."""
    rng = random.Random(f"yard {seed}")
    make = rng.choices([f for f, _ in FAMILIES], [w for _, w in FAMILIES])[0]
    site, cars = make(rng)
    cars = cars[:most]
    if rng.random() < 0.05 and len(cars) > 1:                     # two at one spot
        from dataclasses import replace
        cars[1] = replace(cars[1], at=cars[0].at)
    if rng.random() < 0.03 and cars:                              # it stands in its place already
        from dataclasses import replace
        q = site.slots[0]
        if not q.lane or site.lane(q.lane).open:
            cars[0] = replace(cars[0], at=(*q.at[:2], q.heading))
    w = wishes(rng, site, cars) if rng.random() < 0.6 else {}
    return site, cars, w, rng.choice([2.0, 2.0, 2.0, 0.0, 5.0, -5.0, K.SOON]), make.__name__[1:]


def look(seed, extra=None, most=99, out_too=True):
    """Works a yard out, in and out again: (faults, numbers)."""
    import time
    site, cars, w, gap, family = yard(seed, most)
    rng = random.Random(f"look {seed}")
    out = [("site", q) for q in site.check()]
    t = time.process_time()
    names = [v.name for v in cars]
    try:
        plan = K.load(site, cars, w, gap)
    except ValueError as e:
        why = sentence(str(e))
        return [*out, ("ValueError" if not why else "bad ValueError", str(e))], {
            "family": family, "s": time.process_time() - t, "cars": len(cars), "in": 0, "refused": []}
    s = time.process_time() - t
    out += [("load: " + k, q) for k, q in judge(plan, {n: None for n in names}, names, wishes=w, gap=gap)]
    if family == "roomy":
        out += [("refused in the open", f"{n}: {q}") for n, q in plan.refused.items() if not w.get(n) and "it stands against" not in q]
    t = time.process_time()
    start = {**dict(plan.standing), **{n: None for n in names if n not in plan.standing}}
    if plan.standing and out_too:
        only = None if rng.random() < 0.6 else rng.sample(sorted(plan.standing), rng.randint(1, len(plan.standing)))
        back = K.unload(plan, only, gap=gap)
        s2 = time.process_time() - t
        here = {n: q for n, q in start.items() if q is not None}
        # those refused before are not among what drives out: they are left out of the picture as the note says nothing of them
        out += [("unload: " + k, q) for k, q in judge(back, here, only or list(plan.standing), True, gap=gap, stood=plan.states)]
        if only:
            for n in here:
                if n not in only and back.standing.get(n) != here[n] and n not in back.refused:
                    out.append(("unload: not back", f"{n} stood {here[n]}, now {back.standing.get(n)}"))
        # one that goes to where another stood has taken the place of whoever drove aside: that cannot be, and is said
        out += [("unload: refused", f"{n}: {q}") for n, q in back.refused.items() if not q.startswith("cannot drive back in: in its place it touches")]
    else:
        s2 = 0.0
    if extra or (extra is None and seed % 16 == 0):
        out += same(site, cars, w, gap, plan, rng)
    return out, {"family": family, "s": s, "s2": s2, "cars": len(cars), "in": len(plan.standing), "refused": list(plan.refused.values()),
                 "notes": plan.notes, "digest": digest(plan)}


def same(site, cars, w, gap, plan, rng):
    """The same again, through data, and somewhere else."""
    from dataclasses import replace
    out = []
    if digest(K.load(site, cars, w, gap)) != digest(plan):
        out.append(("same: twice", "a second time gives another plan"))
    again = P.site_from(json.loads(json.dumps(site.to_data())))
    if digest(K.load(again, cars, w, gap)) != digest(plan):
        out.append(("same: data", "to_data / site_from gives another plan"))
    if digest(K.load(site, cars, w, gap, before=plan)) != digest(plan):
        out.append(("same: before", "before= with nothing changed gives another plan"))
    x, y, h = rng.uniform(-300, 300), rng.uniform(-300, 300), rng.uniform(-pi, pi)
    c, s = math.cos(h), math.sin(h)
    w2 = {n: replace(q, via=tuple((x + c * a - s * b, y + s * a + c * b) for a, b in q.via)) for n, q in w.items()}
    far = K.load(site.moved(x, y, h), [moved_car(v, x, y, h) for v in cars], w2, gap)
    if [(q.kind, q.who, q.slot, q.enter) for q in far.steps] != [(q.kind, q.who, q.slot, q.enter) for q in plan.steps]:
        out.append(("same: moved", f"moved by ({x:.0f}, {y:.0f}, {math.degrees(h):.0f}°): {[(q.who, q.slot, q.enter) for q in plan.steps]} -> "
                    f"{[(q.who, q.slot, q.enter) for q in far.steps]}, refused {plan.refused} -> {far.refused}"))
    else:
        d = max((abs(a.way.length - b.way.length) for a, b in zip(far.steps, plan.steps) if a.way), default=0.0)
        if d > 0.005:
            out.append(("same: moved length", f"a way is {d:.3f} m longer or shorter"))
    return out
