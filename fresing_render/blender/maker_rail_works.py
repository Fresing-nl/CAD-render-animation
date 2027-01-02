"""Bridges, tunnels, walls, drains and stairs, pits, wheelset stands and crane rails on the scene's railway tracks (task 0904g; note
``tasks/0904/WORKS-API.md``): put there with one click, changed on the page and in the view. One plain function per change, as in ``maker_rails.py``: the
click tool, the page, the view, the tour, tests and the PC check run the same code; none pushes an undo step; a refusal is a ``RailError`` with a plain
sentence and leaves everything as it was. What they look like: ``rail_works.py``; what is saved: the works in the net's text (``rail_net.Work``)."""

from __future__ import annotations

import numpy as np

from ..core import rail_draw as D
from ..core import rail_net as N
from ..core import rail_work_fits as FT
from ..core import rail_work_kinds as WK
from ..core import rail_works as RW
from ..core.rail_line import RailError
from . import maker_rails as M
from . import maker_terrain as MT
from . import rail_works as RWB
from . import rails

LIFT_MOST = 25.0                 # m a track is raised by itself for a bridge


def get(scene, wid: str):
    net = rails.net(scene)
    return next((k for k in net.works if k.id == wid), None) if net is not None else None


def _site(scene, w: N.Worked, work: N.Work) -> RW.Site:
    return RW.Site(w, work, RWB.step(scene))


def _need_ground(scene, kind: str) -> None:
    if kind in WK.NEED_GROUND and MT.current(scene) is None:
        raise RailError(f"{WK.KINDS[kind].name}: there is no ground yet to go into. Make a terrain first (step 1 Ground area)")


def _between(w: N.Worked, work: N.Work, m: float) -> N.Work:
    """The new stretch cut short where another bridge or tunnel stands already."""
    if work.kind not in WK.OPEN:
        return work
    a, b = work.a, work.b
    for k, c, d in RW.standing(w, work.on):
        if c - 0.05 <= m <= d + 0.05:
            raise RailError(f"{k.name or 'Another one'} stands there already: pick it to change it, or click beside it")
        if d < m:
            a = max(a, d)
        elif c > m:
            b = min(b, c)
    if b - a < WK.KINDS[work.kind].least:
        raise RailError("There is no room beside the bridge or tunnel that stands there")
    return N.replace(work, a=a, b=b)


def add(scene, kind: str, tid: str, m: float, stretch=None, lift: bool = True, **choices) -> tuple:
    """A new ``kind`` on the track ``tid`` round metre ``m``: as long as the ground there asks for, or ``stretch`` (from, to). A bridge too low over a road, a
    track or water raises the track (``lift``). It looks like the last one of its kind. -> (its id, what else was done, in words)."""
    why = ""
    if kind == FT.FITS:
        kind, stretch, more, why = fits(scene, tid, m, stretch)
        choices = {**more, **choices}
    if kind not in WK.KINDS:
        raise RailError(f"'{kind}' is not something to put on a track")
    _need_ground(scene, kind)
    w = M.worked(scene)
    net = w.net
    if tid not in w.tracks:
        raise RailError("Click on a track: it goes there")
    like = next((k for k in reversed(net.works) if k.kind == kind), None)
    seen = {f: getattr(like, f) for f in ("side", "look", "deck", "span", "mouth", "mouth2", "stuff", "care", "clean")} if like is not None else {}
    wid = net.free_id("w")

    def make(w):
        a, b = stretch if stretch is not None else RW.extent(w, kind, tid, m, M.ground(scene), RWB.busy(scene, tid, w))
        return _between(w, N.Work(wid, kind, tid, a, b, **{**seen, **choices}), m)
    work = make(w)
    refuse(scene, w, work)
    said = f"it fits {why}" if why else ""
    if WK.KINDS[kind].group == "bridge" and lift:
        up, what = 0.0, ""
        for _k in range(3):
            s = _site(scene, w, work)
            need, over, u = RW.headroom(s, RWB.things(scene, s, w))
            if need <= 0.02 or up + need > LIFT_MOST:
                break
            new = _raised(w, tid, s.a + u, need)
            if new is None:
                break
            w, what, up = N.work(new), what or over, up + need
            work = make(w)
        if up > 0.0:
            said = (said + ", " if said else "") + f"the track was lifted {up:.1f} m to pass over the {what}"
    if WK.KINDS[kind].group == "bridge" and "span" not in choices and not work.span and hasattr(WK.BRIDGE[kind], "soffit"):
        work = _wider(scene, w, work)
    RW.clear(w, work)
    M.apply(scene, w.net.put(work), _moved(net, w.net), old=w)
    return wid, said


def refuse(scene, w: N.Worked, work: N.Work) -> None:
    """What no bridge of this kind can carry is refused in words (task 0904i)."""
    s = _site(scene, w, work)
    if s.kind.group == "bridge":
        why = RW.cannot(s, RW.crossed(s, RWB.things(scene, s, w)), hard=True)
        if why:
            raise RailError(why)


def _wider(scene, w: N.Worked, work: N.Work) -> N.Work:
    """Arches wide enough that what passes below runs between their feet, where the usual ones are not."""
    k = WK.KINDS[work.kind]
    for span in (0.0, k.span + 2.0, k.span + 5.0, k.span_range[1]):
        new = N.replace(work, span=min(span, k.span_range[1]) if k.span_range[1] else 0.0)
        s = _site(scene, w, new)
        if not RW.cannot(s, RW.crossed(s, RWB.things(scene, s, w))):
            return new
    return work


def fits(scene, tid: str, m: float, stretch=None) -> tuple:
    """What fits at a click: (kind, stretch or None, settings, why in words) – a tunnel where the hill stands over the track, else a bridge for what lies below."""
    w = M.worked(scene)
    if tid not in w.tracks:
        raise RailError("Click on a track: it goes there")
    t = w.tracks[tid]
    ground = M.ground(scene) if MT.current(scene) is not None else None
    if ground is not None:
        p = t.line.at(np.array([np.mod(m, t.length) if t.closed else m]))[0]
        over = float(np.asarray(ground(p[:, 0], p[:, 1]), float)[0]) - float(t.height(float(m))[0])
        if over > 7.0:
            mouth, look = FT.mouth(w, tid, m)
            return "tunnel", stretch, {"mouth": mouth, "look": look}, f"the hill, {over:.0f} m over the rails"
    a, b = stretch if stretch is not None else RW.extent(w, "concrete", tid, m, M.ground(scene), RWB.busy(scene, tid, w))
    got = FT.bridge(w, tid, a, b, lambda s: RWB.things(scene, s, w), ground, RWB.step(scene))
    more = dict(got.settings)
    if stretch is None and RW.upright(got.kind) and hasattr(WK.BRIDGE[got.kind], "UPRIGHT"):
        a, b = RW.extent(w, got.kind, tid, m, M.ground(scene), RWB.busy(scene, tid, w))
    return got.kind, (more.pop("a", a), more.pop("b", b)), more, got.why


def _moved(was: N.Net, now: N.Net) -> tuple:
    old = {t.id: t for t in was.tracks}
    return tuple(t.id for t in now.tracks if old.get(t.id) != t)


def _raised(w: N.Worked, tid: str, m: float, by: float):
    """The net with the track (the one it lies beside, where it lies beside one) ``by`` metres higher at metre ``m``; None when it cannot be."""
    p = w.tracks[tid].line.at(np.array([np.mod(m, w.tracks[tid].length) if w.tracks[tid].closed else m]))[0]
    for _k in range(len(w.net.tracks)):
        t = w.net.track(tid)
        if not t.beside:
            break
        tid = t.beside[0]
    q = float(w.tracks[tid].line.locate(p[:, 0], p[:, 1])[0][0])
    try:
        return D.set_height(w, tid, q, float(w.tracks[tid].height(q)[0]) + by + 0.03)
    except RailError:
        return None


def change(scene, wid: str, **settings) -> None:
    """Another place, side, look, deck, span or kind (one of the same group) of a work."""
    k = get(scene, wid)
    if k is None:
        raise RailError("It is not there any more")
    w = M.worked(scene)
    t = w.tracks[k.on]
    new = N.replace(k, **settings)
    row = WK.KINDS[new.kind]
    if row.group != WK.KINDS[k.kind].group:
        raise RailError(f"{WK.KINDS[k.kind].name} cannot become '{row.name}'")
    if not t.closed:
        new = N.replace(new, a=max(0.0, new.a), b=min(t.length, new.b))
    elif new.b - new.a > t.length:
        raise RailError(f"The track is {t.length:.0f} m round")
    if new.b - new.a < row.least - 0.005 and ("a" in settings or "b" in settings):
        raise RailError(f"{row.name}: {row.least:.0f} m is the least that looks right")
    if WK.KINDS[new.kind].group == "bridge" and any(f in settings for f in ("a", "b", "span", "kind")):
        refuse(scene, w, new)
    RW.clear(w, new)
    M.apply(scene, w.net.put(N.replace(new, a=round(new.a, 3), b=round(new.b, 3))))


def problems(scene, wid: str = "") -> list:
    """What is odd about the works, as ``rail_net.Problem``s: said, never blocked."""
    w = rails.worked(scene)
    if w is None or not w.net.works:
        return []
    out = []
    ground = M.ground(scene) if MT.current(scene) is not None else None
    for s in RWB.sites(scene):
        if wid and s.id != wid:
            continue
        for words in RW.problems(w, s, ground, RWB.things(scene, s) if s.kind.group == "bridge" else ()):
            p = s.at(np.array([0.5 * s.length]))[0][0]
            out.append(N.Problem("work", s.track.id, s.a + 0.5 * s.length, float(p[0]), float(p[1]), 0.0, 0.0, f"{s.work.name or s.kind.name}: {words}"))
    return out


def middle(scene, wid: str) -> tuple | None:
    """Where a work is taken hold of in the view: over the rails in its middle."""
    s = RWB.site(scene, wid)
    return tuple(float(v) for v in s.at(np.array([0.5 * s.length]))[0][0]) if s is not None else None


def ends(scene, wid: str) -> list:
    s = RWB.site(scene, wid)
    return [tuple(float(v) for v in p) for p in s.at(np.array([0.0, s.length]))[0]] if s is not None else []


def to_mouse(scene, base: N.Worked, work: N.Work, end: int, x: float, y: float) -> N.Work:
    """The work with one end (0 = its beginning) dragged to the place of its track nearest (x, y), no nearer to the other than it may be."""
    t, least = base.tracks[work.on], WK.KINDS[work.kind].least
    m = float(t.line.locate(np.array([float(x)]), np.array([float(y)]))[0][0])
    if t.closed:
        m += t.length * round(((work.b if end else work.a) - m) / t.length)
        a, b = (work.a, min(max(m, work.a + least), work.a + t.length)) if end else (max(min(m, work.b - least), work.b - t.length), work.b)
        if a < 0.0:
            a, b = a + t.length, b + t.length
    else:
        m = min(max(m, 0.0), t.length)
        a, b = (work.a, max(m, work.a + least)) if end else (min(m, work.b - least), work.b)
    return N.replace(work, a=round(a, 2), b=round(b, 2))


# --------------------------------------------------------------------------------------------------------------------
# the test tour's, the PC check's and the guide's example

def example(scene) -> dict:
    """Beside the test crane on its terrain: a line that comes out of a hill's tunnel, goes over a street on a bridge and over a hollow on a steel one."""
    from . import ops_maker_roads as RO
    MT.set_up_test(scene)
    cx, cy = MT._middle(MT.current(scene))
    MT.make_room(scene, (cx - 250.0, cy - 60.0, cx + 250.0, cy + 130.0))
    t = MT.current(scene)
    X, Y = t.grid(t.whole())
    x, y = X - cx, Y - (cy + 70.0)
    t.base += 28.0 * np.exp(-((x + 165.0) / 42.0) ** 4 - (y / 48.0) ** 4) - 7.0 * np.exp(-((x - 120.0) / 32.0) ** 4 - (y / 60.0) ** 4)
    t.refresh_all()
    MT.update(scene)
    street = RO.draw(scene, "street", [(cx + 8.0, cy + 18.0), (cx + 12.0, cy + 70.0), (cx + 22.0, cy + 122.0)])
    ids = M.draw(scene, [(cx - 245.0, cy + 70.0), (cx + 245.0, cy + 70.0)], D.Want("main"))
    t = rails.worked(scene).tracks[ids[0]]
    low = float(MT.current(scene).height(np.array([cx + 10.0]), np.array([cy + 70.0]))[0])
    net = M.kept(scene)
    up = ((0.0, low + 7.4), (t.length, low + 7.4))
    M.apply(scene, net.put(D.replace(net.track(ids[0]), heights=up, follow=False)), ids)
    works = [add(scene, kind, ids[0], m)[0] for kind, m in (("tunnel", 80.0), ("concrete", 255.0), ("girder", 365.0))]
    return {"street": (street,), "line": ids, "works": works}


def example_view(scene) -> np.ndarray:
    """The points a camera frames to show the example's bridge and the tunnel's mouth."""
    first = sorted(M.kept(scene).works, key=lambda k: k.a)[:2]
    ps = [middle(scene, k.id) for k in first]
    a = np.array(ps[1]) + (30.0, 0.0, 0.0)
    b = ends(scene, first[0].id)[1]
    return np.array([(p[0], p[1] + v, p[2] + h) for p in (a, b) for v in (-12.0, 12.0) for h in (-6.0, 6.0)])


def check_example(scene) -> str:
    """What the example must be, in words; raises in words when something is wrong."""
    from ..core.words import plural

    net = M.kept(scene)
    if [k.kind for k in net.works] != ["tunnel", "concrete", "girder"]:
        raise RuntimeError(f"{plural(len(net.works), 'bridge or tunnel')} instead of a tunnel, a concrete and a steel bridge")
    said = problems(scene)
    if said:
        raise RuntimeError(said[0].words)
    shown = RWB.objects(rails.collection(scene))
    faces = {k.id: len(shown[k.id].data.polygons) for k in net.works if k.id in shown}
    if len(faces) != 3 or min(faces.values()) < 300:
        raise RuntimeError("one of the bridges or the tunnel is not drawn")
    return ", ".join(f"{WK.KINDS[k.kind].name.lower()} {k.b - k.a:.0f} m" for k in net.works)


# --------------------------------------------------------------------------------------------------------------------
# a hall's doors

DOOR_WIDE, DOOR_HIGH, DOOR_LEAST = 4.4, 5.4, 4.2     # m: a train passes with room to spare (its wires stay outside)


def through(scene, tid: str) -> list:
    """[(wall's id, metres from its corner a, the height that fits)] where a track runs through a straight wall of the workshop with no opening yet."""
    from . import maker_workshop as MW
    ws = MW.get(scene) if MW.has_workshop(scene) else None
    w = rails.worked(scene)
    if ws is None or w is None or tid not in w.tracks:
        return []
    t = w.tracks[tid]
    m = np.linspace(0.0, t.length, max(2, int(t.length) + 1))
    P = t.line.at(m)[0]
    out = []
    for k in ws.walls:
        if k.bulge or k.a not in ws.nodes or k.b not in ws.nodes:
            continue
        a, b = np.array(ws.nodes[k.a][:2], float), np.array(ws.nodes[k.b][:2], float)
        long = float(np.hypot(*(b - a)))
        if long < 1.0:
            continue
        d = (b - a) / long
        off = (P[:, 0] - a[0]) * -d[1] + (P[:, 1] - a[1]) * d[0]
        for i in np.nonzero((off[:-1] < 0.0) != (off[1:] < 0.0))[0]:
            f = off[i] / (off[i] - off[i + 1])
            at = float((P[i] + f * (P[i + 1] - P[i]) - a) @ d)
            if not 0.5 * DOOR_WIDE < at < long - 0.5 * DOOR_WIDE:
                continue
            if any(o.wall == k.id and abs(o.at - at) < 0.5 * (o.width + DOOR_WIDE) for o in ws.openings):
                continue
            eaves = [r.eaves for r in ws.rooms if k.a in r.nodes and k.b in r.nodes]
            out.append((k.id, at, min([DOOR_HIGH, *(e - 0.6 for e in eaves)])))
    return out


def doors(scene, tid: str) -> int:
    """A roller door, open, where the track runs through a wall of the workshop; how many were put in."""
    from ..core.workshop import WorkshopError
    from . import maker_workshop as MW
    rows = through(scene, tid)
    if not rows:
        raise RailError(f"{D._name(rails.net(scene), tid)} runs through no straight wall of a workshop that has no door there")
    low = [h for _w, _a, h in rows if h < DOOR_LEAST]
    if low:
        raise RailError(f"The hall is too low for a train: a door of {low[0]:.1f} m fits, {DOOR_LEAST:.1f} m is the least")
    try:
        for wall, at, high in rows:
            MW.add_opening(scene, wall, at, "roller", width=DOOR_WIDE, height=high, open=1.0)
    except WorkshopError as exc:
        raise RailError(str(exc)) from None
    return len(rows)
