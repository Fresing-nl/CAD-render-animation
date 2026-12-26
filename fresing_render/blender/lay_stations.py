"""The stations along one cable, read from what its solve already worked out (task 0532d; study 0532 picks 3 and 4,
notes n1, n4; 0550 row 18). The rules are in ``core/lay_line.py`` (no Blender); this module reads a cable's solve.

Nothing is solved again: the wheels' wrap per moment (``res["wrap"]``, ``res["lifted"]``, ``res["released"]``), the
drawn cable's points (``res["points"]``, ``res["s"]``), the grips' kinks (``res["grip_kink"]``, task 0532c), the sea's
arrays (``res["sea"]``: ``a``, ``top``, ``bottom``, ``T_part``, ``tdp_part``, ``steep``, ``kink``, ``hang``) and the
spool's wound path (``spool.tightest_wound``). ``res["rel"]`` (the slots' places the solve was given, set by
``paths._solve_item``) gives the seabed's place per moment, so heights follow a vessel that heaves and pitches.

Who calls what:
* ``paths._note`` (Build: every moment; live: the pose shown) – :func:`table`, then :func:`notes` for the warning and
  :func:`remember` so the panel and the labels read it at the frame shown; :func:`write_info` keeps the tightest and
  the stations under the MBR on the cable (``FRCable.along_info``, derived – the per-moment table is never saved).
* ``paths_sea._moment`` (a reopened project, the frame shown of a built animation) – :func:`remember_moment`.
* the panel (``ui_paths``), the red mark (``cable_mark``), the labels (``paths_sea.numbers``) – :func:`now`,
  :func:`values`, :func:`along_info`.

**A cable whose second end comes off its spool** (task 0532g, ``blender/second_end.py``): ``res["tail"]`` says how far the
end has run. A station it has passed – the carousel first – is ``past`` at that moment: "–" for its bend and its pull, and
``row["past"]`` (the row itself stays: the panel stays still). :func:`now`'s ``"start"`` = the pull at the start of the
cable: 0 at a free end, what the quadrant holds at a held one.

Units: m, kN. Heights: the seabed's coordinates (z 0 = the waterline, up = up) for a cable into the sea, else the
cable part's CAD place in the world.
"""

from __future__ import annotations

import json
import math

import numpy as np

from ..core import lay_line as L

ONE_DEG = math.radians(1.0)
MOST_GRIPS = 4                          # label fields {grip1} … {grip4}, {held1} … {held4}
_STATE = {"now": {}, "moment": {}}      # runtime: per cable the last table (Build or pose), per (cable, frame) a row


def forget() -> None:
    """Dropped at load / undo with the cables' other runtime caches."""
    _STATE["now"].clear()
    _STATE["moment"].clear()
    from . import cable_mark                    # (the ring's places go with the tables)
    cable_mark.forget()


def _paths():
    from . import paths
    return paths


def _sea():
    from . import paths_sea
    return paths_sea


# ---------------------------------------------------------------------------------------------------------------------
# reading the stations
# ---------------------------------------------------------------------------------------------------------------------

def _heights(scene, item, res: dict):
    """A function (F, 3) cable-part points (part units) -> (F,) heights, m (see the module's docstring)."""
    paths = _paths()
    rel = res.get("rel")
    if item.b_kind == "SEA" and rel is not None:
        slots = paths._inputs_of(item)[1]
        roles = {sl.role: k for k, sl in enumerate(slots) if sl.role}
        if "sea_bed" in roles:
            inv = np.linalg.inv(np.asarray(rel[:, roles["sea_bed"]], dtype=float))     # part -> seabed (m)

            def z_bed(p):
                p = np.asarray(p, dtype=float)
                return np.einsum("fj,fj->f", inv[:, 2, :3], p) + inv[:, 2, 3]
            return z_bed
    part = np.array(paths._cad(item.part, {}), dtype=float)

    def z_world(p):                                     # (the CAD place's matrix holds the part's units)
        return np.asarray(p, dtype=float) @ part[2, :3] + part[2, 3]
    return z_world


def _end_of(scene, item, res: dict, first):
    """None for a cable without a second end (nothing below changes for it), else {"tail": (F,) m its end has run from
    the spool, "held": (F,) bool a wheel holds the end, "gone": (F,) bool it was let go from that wheel, "holder": that
    wheel's number among the wheels, "hang": (F,) the wheel the cable hangs from, "along": (F, n) m}."""
    from . import second_end
    if res.get("tail") is None or math.isinf(second_end.off_at(item)):
        return None
    F = len(res["ok"])
    held, q = np.zeros(F, dtype=bool), second_end.holder(item)[0]
    if res.get("held_end") is not None:
        held = np.asarray(res["held_end"], dtype=bool)
    elif q >= 0 and res.get("rel") is not None:
        slots = _paths()._inputs_of(item)[1]
        held = second_end.held_mask(scene, item, _sea()._pay_of(scene, item, res["rel"], _sea()._roles(slots)), first)
    f0 = second_end.let_go_frame(item)
    frames = np.full(F, int(scene.frame_current)) if first is None else int(first) + np.arange(F)
    gone = held & (f0 >= 0) & (frames >= f0)
    scale = float(res["scale"])
    hang = (res.get("sea") or {}).get("hang")
    return {"tail": np.asarray(res["tail"], float) * scale, "held": held & ~gone, "gone": gone, "holder": q,
            "hang": np.full(F, len(res["first"])) if hang is None else np.asarray(hang, int),
            "along": np.asarray(res["s"], float) * scale}


def _pass(out: list, item, end: dict) -> None:
    """The stations the second end has gone past at each moment (all those before the wheel that holds it)."""
    tail, held = end["tail"], end["held"] | end["gone"]
    off = held | (tail > 0.0)
    spans = {id(x): x.extra.get("wheel", -1) for x in out}
    at = next((k for k, x in enumerate(out) if spans[id(x)] == end["holder"] >= 0), -1)
    for k, x in enumerate(out):
        if x.kind in (L.SPOOL, L.START):
            past = off
        elif spans[id(x)] >= 0:                         # (one after the hang-off wheel is not reached yet, not past)
            past = off & x.extra["released"] & (spans[id(x)] < end["hang"])
        else:
            past = off & (tail >= np.asarray(x.s, float) + float(x.extra.get("half", 0.0)))
        if at >= 0:
            past = np.where(held, (k < at) | ((k == at) & end["gone"]), past)
        L.set_past(x, past)


def stations(scene, item, res: dict, end: dict | None = None) -> list:
    """The stations of ``item`` in order along it, from one solve's result ``res`` (F moments; ``end``: :func:`_end_of`)."""
    from . import grips as _grips
    from . import kinds, spool
    paths = _paths()
    F = len(res["ok"])
    scale = float(res["scale"])
    z_of = _heights(scene, item, res)
    pts = np.asarray(res["points"], dtype=float)
    out = []
    wheels = paths._wheels(item)
    checked = kinds.mbr_checked(item, wheels)
    rule = kinds.mbr_by_rule(item)              # (a CAD rope on its kind's rule: the drum is the model's own design)
    # the start: a spool's inner turns (the tightest wound piece still on it), or the cable's first point
    z0 = z_of(pts[:, 0])
    sp = spool.of_cable(scene, item) if item.a_kind == "SPOOL" else None
    if sp is not None:
        try:
            r = spool.tightest_wound(scene, sp, spool.wound_at(scene, item, res))
        except Exception as exc:                        # noqa: BLE001 - the stations never stop a draw
            print("Fresing Render: the spool's inner turns not read:", exc)
            r = np.full(F, math.inf)
        drum = _sea().min_bend(item, drum=True)      # (task 0768: a wire rope's drum by its own D/d, 18)
        out.append(L.Station(spool.label(sp), L.SPOOL, s=0.0, radius=np.asarray(r, float), z=z0, checked=not rule,
                             limit=drum if abs(drum - _sea().min_bend(item)) > 1e-12 else 0.0))
    else:
        out.append(L.Station("Start", L.START, s=0.0, z=z0))
    lifted = np.asarray(res.get("lifted", np.zeros((F, len(wheels)), dtype=bool)), dtype=bool)
    released = np.asarray(res.get("released", np.zeros((F, len(wheels)), dtype=bool)), dtype=bool)
    kink = np.asarray(res.get("grip_kink", np.zeros((F, 0, 2))), dtype=float)
    if kink.ndim == 2:
        kink = kink[None]
    gripping = [c for c in _grips.grips_of_item(item) if c.grips]
    k_w = 0
    for c in item.contacts:
        if c.kind in paths.SHAPING:
            i = k_w
            k_w += 1
            lo, n = int(res["first"][i]), int(res["counts"][i])
            wrap = np.asarray(res["wrap"][:, i], float)
            on = (wrap >= ONE_DEG) & ~lifted[:, i] & ~released[:, i]
            r = np.where(on, paths.radius_of(item, c), math.inf)
            arc = z_of(pts[:, lo + n // 2])
            if c.kind == "CHUTE" and n > 1:             # a chute: where the cable is highest on it
                arc = np.max(np.stack([z_of(pts[:, j]) for j in range(lo, lo + n)]), axis=0)
            s = float(c.s) if end is None else end["along"][:, lo + n // 2]     # (c.s: the moment it was first drawn)
            out.append(L.Station(c.name, c.kind, s=s, radius=r, z=arc, checked=bool(checked[i]),
                                 extra={"wheel": i, "released": released[:, i]}))
        elif c.kind == "GRIP" and c.grips:
            g = next((j for j, x in enumerate(gripping) if x == c), -1)
            half = 0.5 * float(getattr(c, "length", 0.0) or 0.0)
            for side in (0, 1):
                if side == 1:
                    out.append(L.Station(c.name, L.GRIP, s=float(c.s), z=np.full(F, math.nan),
                                         extra={"half": half}))       # (it grips until the end is out of its tracks)
                if 0 <= g < kink.shape[1]:
                    a = kink[:, g, side]
                    if (a > _grips.KINK_NOTE).any():
                        out.append(L.Station(c.name, L.KINK, s=float(c.s) + (half if side else -half),
                                             radius=np.where(a > _grips.KINK_NOTE, 0.0, math.inf),
                                             z=np.full(F, math.nan), extra={"side": side}))
        else:                                   # a roller, or a tensioner that does not grip: the cable runs
            out.append(L.Station(c.name, L.ROLLER, s=float(c.s), z=np.full(F, math.nan)))     # straight, holds nothing
    _fill_heights(out, res, scale, z_of)
    if end is not None:
        _pass(out, item, end)
    sea = res.get("sea")
    if sea is not None:
        out += _sea_stations(scene, item, res, sea, z_of, wheels)
    return out


def _sea_stations(scene, item, res, sea, z_of, wheels) -> list:
    """Where the cable leaves its hang-off wheel (the wheel it hangs from at each moment: ``extra["names"]``), the end of
    a chute it bends over (a kink), and the touch-down. ``s``: (F,) metres along the cable from its start – the drawn
    cable's point nearest the hang-off point, and the hanging length past it for the touch-down."""
    ps = _sea()
    F = len(res["ok"])
    hang = np.asarray(sea.get("hang", np.full(F, len(wheels) - 1)), dtype=int)
    names = [wheels[int(h)].name if 0 <= int(h) < len(wheels) else "" for h in hang]
    name = names[0] if names else ""
    T = np.asarray(sea["T_part"], float)
    pts = np.asarray(res["points"], float)
    along = np.asarray(res["s"], float) * float(res["scale"])
    j = np.argmin(np.linalg.norm(pts - T[:, None, :], axis=2), axis=1)
    s_hang = np.take_along_axis(along, j[:, None], axis=1)[:, 0]
    s_tdp = s_hang + np.nan_to_num(np.asarray(sea["suspended"], float))
    per = {"names": names}
    out = []
    steep = np.asarray(sea["steep"], dtype=bool) & (np.asarray(sea["kink"], float) > ps.STEEP_NOTE)
    if steep.any():
        r_h = np.array([_paths().radius_of(item, wheels[int(h)]) if 0 <= int(h) < len(wheels) else math.inf
                        for h in hang])
        out.append(L.Station(name, L.CHUTE_END, s=s_hang, radius=np.where(steep, r_h, math.inf), z=z_of(T),
                             extra=dict(per)))
    out.append(L.Station(name, L.HANG, s=s_hang, z=z_of(T), extra=dict(per)))
    hangs = ps.hangs(item, sea["h"], sea["suspended"])
    kind = np.asarray(sea["kind"])
    from ..core import catenary as C
    touches = hangs & ((kind == C.NORMAL) | (kind == C.PILED))
    a = np.where(touches, np.asarray(sea["a"], float), math.inf)
    bottom = np.where(hangs, np.asarray(sea["bottom"], float), math.nan)
    out.append(L.Station("Touch-down", L.TDP, s=s_tdp, radius=a,
                         z=z_of(np.asarray(sea["tdp_part"], float)), under=True, extra={"pull": bottom}))
    return out


def _fill_heights(out, res, scale, z_of) -> None:
    """A roller's, grip's or kink's height: the drawn cable's point nearest its place along the cable."""
    s = np.asarray(res["s"], float) * scale
    pts = np.asarray(res["points"], float)
    for st in out:
        z = np.asarray(st.z, float)
        if z.ndim and np.isnan(z).all():
            j = np.argmin(np.abs(s - float(st.s)), axis=1)
            st.z = z_of(np.take_along_axis(pts, j[:, None, None], axis=1)[:, 0])


# ---------------------------------------------------------------------------------------------------------------------
# the table: bends and pulls
# ---------------------------------------------------------------------------------------------------------------------

def table(scene, item, res: dict, first=None, shown=None) -> dict:
    """{"stations": [Station], "mbr": m, "default": the MBR is 10 x Ø, "ok": (F,) the moments counted (drawn and
    shown), "first": the frame of moment 0 (None: the pose shown), "tightest": Bend, "low": [Bend] in order along the
    cable, "pulls": [(F,) kN] per station or None (a cable not into the sea, or one lying on the seabed)}."""
    ps = _sea()
    end = _end_of(scene, item, res, first)
    st = stations(scene, item, res, end)
    mbr = ps.min_bend(item)
    ok = np.asarray(res["ok"], dtype=bool)
    if shown is not None:
        ok = ok & np.asarray(shown, dtype=bool)
    out = {"stations": st, "mbr": mbr, "default": ps.mbr_default(item), "ok": ok, "first": first,
           "tightest": L.tightest(st, mbr, ok=ok), "low": L.too_tight(st, mbr, ok=ok), "pulls": None}
    sea = res.get("sea")
    if sea is not None:
        out["sea"] = sea
        if end is not None:
            off = (end["tail"] > 0.0) & ~end["held"]
            z_end = _heights(scene, item, res)(np.asarray(res["points"], float)[:, 0])
            out["end"] = {"free": off, "held": end["held"], "z": z_end}
        _pull(out, item)
    return out


def _pull(out: dict, item) -> None:
    """The table's pulls from its sea numbers and the cable's Back tension (again when that was changed since)."""
    ps, st, sea = _sea(), out["stations"], out["sea"]
    hang = next(x for x in st if x.kind == L.HANG)
    wet = ps.weight(item)
    top = np.asarray(sea["top"], float)
    hangs = ps.hangs(item, sea["h"], sea["suspended"])
    grips = any(x.kind == L.GRIP for x in st)
    kw = dict(top=top, z_top=np.asarray(hang.z, float), w_air=ps.dry_weight(item), w_water=wet, waterline=0.0,
              back=float(item.back_tension) if grips else None)
    end = out.get("end")
    pulls = L.pulls(st, **kw) if end is None else L.pulls_of_end(st, end["free"], end["z"], **kw)
    for i, x in enumerate(st):              # a wheel the cable was let go from carries nothing of it
        rel = x.extra.get("released")
        if rel is not None:
            pulls[i] = np.where(np.asarray(rel, bool), math.nan, pulls[i])
    out["pulls"] = [np.where(hangs, p, math.nan) for p in pulls]
    for x in st:
        if x.held is not None:
            x.held = np.where(hangs, x.held, math.nan)
        if x.extra.get("pull_in") is not None and end is not None:
            x.extra.update(pull_in=np.where(hangs, x.extra["pull_in"], math.nan))
    out["back"] = float(item.back_tension)
    if end is not None:                     # the pull at the cable's own start: the carousel, its free end, the quadrant
        at = np.where(end["free"], 0.0, out["pulls"][0])           # (an end let go is a free end too)
        for i, x in enumerate(st):
            if x.past is not None and end["held"].any():
                at = np.where(end["held"] & x.past, out["pulls"][min(i + 1, len(st) - 1)], at)
        out.update(start=np.where(hangs, at, math.nan))


def _show(r: float) -> str:
    from ..core import offshore_units as U
    return U.show("bend", r)


def _force(kn: float) -> str:
    from ..core import offshore_units as U
    return U.show("tension", kn)


def notes(item, tab: dict, when) -> dict:
    """The words of the bend along the whole cable for ``paths._note`` (``when(moment)`` -> ' at frame 12' or ''):
    {"main": (text, moment) or None – the tightest station under the MBR that has no sentence of its own elsewhere
    (the touch-down and a chute's end keep the sea's words), "also": (text, moment) or None – owner's answer 7: the
    other stations under the MBR in one line, in order along the cable}."""
    from . import kinds
    st, low = tab["stations"], tab["low"]
    own = (L.TDP, L.CHUTE_END)
    mine = [b for b in low if st[b.station].kind not in own]
    main = None
    first = None
    if mine:
        first = min(mine, key=lambda b: (b.radius, b.station))
        x = st[first.station]
        name = L.label(x)[1:-1] if L.label(x).startswith("'") else L.label(x)
        text = kinds.mbr_words(item, name, first.radius, _paths()._mmu, limit=L.limit_of(x, tab["mbr"]),
                               drum=x.kind == L.SPOOL)
        if x.kind == L.SPOOL or x.kind == L.KINK:      # (kinds.mbr_words quotes the name it is given)
            text = text.replace(f"'{name}'", name, 1)
        main = (text, first.moment)
    others = [b for b in low if st[b.station].kind not in own]
    show = _paths()._mmu if float(item.mbr) > 0.0 else _show   # (the unit of the warning's first line)
    also = L.also_words(st, others, first, show=show, when=lambda k: "")
    if also and tab.get("default"):
        also += f" {_sea().mbr_source(item)}"
    return {"main": main, "also": (also, others[0].moment) if also else None}


def _num(v, k: int):
    """Moment ``k`` of an (F,) array as a number, None where there is none (NaN, or no array)."""
    if v is None:
        return None
    a = np.asarray(v, dtype=float).reshape(-1)
    x = float(a[min(k, len(a) - 1)]) if len(a) else math.nan
    return x if math.isfinite(x) else None


def _at_name(x, name: str):
    """A copy of station ``x`` named ``name`` (for its words at one moment)."""
    import dataclasses
    return dataclasses.replace(x, name=name)


def _row(tab: dict, k: int) -> dict:
    """Moment ``k`` of a table as plain data (the panel, the labels, the mark)."""
    st = tab["stations"]
    F = len(tab["ok"])
    k = min(max(int(k), 0), max(F - 1, 0))
    rows = []
    for i, x in enumerate(st):
        r = float(x.arr("radius", F)[k])
        pull = None
        if tab["pulls"] is not None:
            p = float(np.asarray(tab["pulls"][i])[k])
            pull = p if math.isfinite(p) else None
        held = None
        if x.held is not None:
            h = float(np.asarray(x.held)[k])
            held = h if math.isfinite(h) else None
        if "names" in x.extra:                  # (the wheel it hangs from at this moment)
            x = _at_name(x, x.extra["names"][k] if k < len(x.extra["names"]) else x.name)
        rows.append({"name": x.name, "label": L.label(x), "kind": x.kind, "r": r if math.isfinite(r) else None,
                     "pull": pull, "held": held, "checked": bool(x.checked),
                     "low": bool(x.checked and x.kind not in L.NOT_BENT and L.under(r, L.limit_of(x, tab["mbr"]))),
                     "z": float(x.arr("z", F)[k]), "s": float(x.arr("s", F)[k]),
                     "pull_in": _num(x.extra.get("pull_in"), k),
                     "past": bool(x.past is not None and x.past[k])})
    now = L.tightest(st, tab["mbr"], ok=np.arange(F) == k) if F else L.Bend(-1, math.inf, 0, False)
    start = _num(tab["start"], k) if tab.get("start") is not None else (rows[0]["pull"] if rows else None)
    return {"stations": rows, "mbr": tab["mbr"], "default": tab.get("default", False), "start": start,
            "now": {"station": now.station, "r": now.radius if math.isfinite(now.radius) else None,
                    "low": now.low}}


def remember(scene, item, tab: dict) -> None:
    """Keep the table for the panel, the labels and the mark (runtime only)."""
    _STATE["now"][_paths()._k(scene, item)] = tab
    _STATE["moment"].clear()


def remember_moment(scene, item, res: dict, frame: int) -> None:
    """A reopened project's frame shown (``paths_sea._moment``): its one-moment table."""
    try:
        tab = table(scene, item, res, first=frame)
    except Exception as exc:                            # noqa: BLE001 - the panel never stops over this
        print("Fresing Render: the stations of the frame shown not read:", exc)
        return
    if len(_STATE["moment"]) > 64:
        _STATE["moment"].clear()
    _STATE["moment"][(_paths()._k(scene, item), int(frame))] = tab


def _fresh(tab, item) -> None:
    """A Back tension typed since the table was made: its pulls again (the bends stand)."""
    if tab is None or tab.get("sea") is None or tab.get("back") == float(item.back_tension):
        return
    try:
        _pull(tab, item)
    except Exception as exc:                            # noqa: BLE001 - the panel never stops over this
        print("Fresing Render: the pulls not worked out again:", exc)


def now(scene, item) -> dict | None:
    """The stations at the frame shown as plain data (``_row``), or None before the cable was solved."""
    if item.a_kind == "GROUND":                 # (its tightest bend is on ``along_info``: blender/paths_ground.py)
        return None
    paths = _paths()
    key = paths._k(scene, item)
    tab = _STATE["now"].get(key)
    _fresh(tab, item)
    if tab is not None and tab["first"] is not None and len(tab["ok"]) > 1:
        return _row(tab, paths._moment_now(scene, item))
    hit = _STATE["moment"].get((key, int(scene.frame_current)))
    if hit is not None:
        _fresh(hit, item)
        return _row(hit, 0)
    if (tab is None or len(tab["ok"]) == 1) and paths._baked(scene) and item.b_kind == "SEA":
        try:
            _sea()._moment(scene, item)                 # (solves the frame shown and remembers its table)
        except Exception:                               # noqa: BLE001
            pass
        hit = _STATE["moment"].get((key, int(scene.frame_current)))
        if hit is not None:
            return _row(hit, 0)
    return _row(tab, 0) if tab is not None else None


# ---------------------------------------------------------------------------------------------------------------------
# kept on the cable, and the label fields
# ---------------------------------------------------------------------------------------------------------------------

def info_of(tab: dict) -> dict:
    """What ``FRCable.along_info`` keeps (JSON): {"mbr", "tightest": {"label", "kind", "r", "frame"} or None,
    "low": [{"label", "kind", "r", "frame"}] in order along the cable}."""
    st, first = tab["stations"], tab["first"]

    def frame(k):
        return None if first is None else int(first) + int(k)

    def one(b):
        x = st[b.station]
        if "names" in x.extra and b.moment < len(x.extra["names"]):
            x = _at_name(x, x.extra["names"][b.moment])
        out = {"label": L.label(x), "name": x.name, "kind": x.kind,
               "r": round(float(b.radius), 5) if math.isfinite(b.radius) else None, "frame": frame(b.moment)}
        if float(x.limit or 0.0) > 0.0:         # (task 0768: a wire rope's drum by its own D/d)
            out["limit"] = round(float(x.limit), 5)
        return out
    t = tab["tightest"]
    return {"mbr": round(float(tab["mbr"]), 5), "default": bool(tab.get("default")),
            "tightest": one(t) if t.station >= 0 and math.isfinite(t.radius) else None,
            "low": [one(b) for b in tab["low"]]}


def write_info(item, tab: dict) -> None:
    """Keep :func:`info_of` on the cable (written without the update callbacks; never while drawing)."""
    text = json.dumps(info_of(tab), sort_keys=True)
    if item.along_info == text:
        return
    try:
        with _paths()._quiet(item):
            item.along_info = text
    except AttributeError:                              # (asked while drawing: not written then)
        pass


def along_info(item) -> dict:
    """``FRCable.along_info`` read back ({} when none)."""
    try:
        return json.loads(item.along_info) if item.along_info else {}
    except ValueError:
        return {}


def values(scene, item) -> dict:
    """The label fields of the stations at the frame shown (task 0532d, owner's answer 5), kN and m:
    "start" (the pull at the start of the line; once the second end is off its carousel: at that end), "grip1" …
    "grip4" (the pull on each tensioner's sea side), "held1" … "held4" (what each holds), "chute" (at the hang-off
    wheel's top), "bend" (the tightest bend now, m), "bendat" (where: a word). A field with no number is None (the label
    shows "–")."""
    out = {"start": None, "chute": None, "bend": None, "bendat": ""}
    for n in range(1, MOST_GRIPS + 1):
        out[f"grip{n}"] = out[f"held{n}"] = None
    row = now(scene, item)
    if row is None:
        return out
    rows = row["stations"]
    out["start"] = row["start"]
    grips = [r for r in rows if r["kind"] == L.GRIP]
    for n, r in enumerate(grips[:MOST_GRIPS], start=1):
        out[f"grip{n}"], out[f"held{n}"] = r["pull"], r["held"]
    hang = next((i for i, r in enumerate(rows) if r["kind"] == L.HANG), -1)
    if hang > 0:
        wheel = next((r for r in reversed(rows[:hang]) if r["name"] == rows[hang]["name"]
                      and r["kind"] in ("SHEAVE", "CHUTE", "BEND")), None)
        out["chute"] = wheel["pull"] if wheel is not None else rows[hang]["pull"]
    t = row["now"]
    if t["station"] >= 0 and t["r"] is not None:
        out["bend"] = t["r"]
        x = rows[t["station"]]
        out["bendat"] = x["label"].strip("'")
    return out
