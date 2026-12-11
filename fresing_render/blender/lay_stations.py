"""The stations along one cable, read from what its solve already worked out (prep 0532d – PROTOTYPE on
``prep/0532d-stations``, never merged). See core/lay_line.py.

Nothing is solved again: the wheels' wrap per moment (``res["wrap"]``, ``res["lifted"]``), the points of the drawn
cable (``res["points"]``), the sea's arrays (``paths_sea._STATE["sea"]``: ``a``, ``top``, ``bottom``, ``T_part``,
``tdp_part``, ``pay``) and the spool's wound path (``spool.path_of``). The real task reads them in ``paths._note``
(Build: every moment) and keeps the result as one derived JSON field on the cable.

Prototype simplifications (the real task: see tasks/0532d_prep/DESIGN.md):
* heights are the cable part's z in its CAD place (the vessel still); the task takes the seabed's up per moment
  (``_Arrive.bed``), so vessel motion counts;
* no grips (0532c is not merged) – a GRIP station is taken from 0532c's GRIP rows and its ``grip_kink``;
* the chute's end bend (the cable leaving a chute beyond its end, ``sea["steep"]``) is not a station yet.
"""

from __future__ import annotations

import math

import numpy as np

from ..core import lay_line as L
from ..core import spool as S

ONE_DEG = math.radians(1.0)


def _paths():
    from . import paths
    return paths


def stations(scene, item, res: dict, sea: dict | None = None, pay=None) -> list:
    """The stations of ``item`` in order along it, from one solve's result ``res`` (F moments)."""
    from . import kinds, spool
    paths = _paths()
    F = len(res["ok"])
    scale = float(res["scale"])
    part = np.array(paths._cad(item.part, {}), dtype=float)

    def z_of(p):                                 # (F, 3) cable-part coordinates -> (F,) height
        return (p @ part[:3, :3].T + part[:3, 3])[:, 2]

    out = []
    # the start: a spool's inner turns (the tightest it is ever wound), or the cable's first point
    sp = spool.of_cable(scene, item)
    z0 = z_of(res["points"][:, 0] * scale)
    if sp is not None:
        path = spool.path_of(scene, sp)
        if path is not None:
            R = 1.0 / np.maximum(S._curvature(path, np.arange(len(path.L0))), 1e-12)
            on_now = float(sp.on_spool)
            p = np.zeros(F) if pay is None else np.asarray(pay, float) - float(np.asarray(pay, float)[0])
            on = on_now - p                       # what is still wound at each moment (a lay pays out)
            r = np.array([float(R[path.L0 < max(o, 0.0)].min()) if (path.L0 < o).any() else math.inf for o in on])
            out.append(L.Station(spool.label(sp), L.SPOOL, s=0.0, radius=r, z=z0))
    if not out:
        out.append(L.Station("Start", L.START, s=0.0, z=z0))
    # every contact in order (rollers too: the pull is shown there; their bend is the cable's straight)
    wheels = paths._wheels(item)
    checked = kinds.mbr_checked(item, wheels)
    lifted = np.asarray(res.get("lifted", np.zeros((F, len(wheels)), dtype=bool)), dtype=bool)
    k_w = 0
    for c in item.contacts:
        if c.kind in paths.SHAPING:
            i = k_w
            k_w += 1
            lo, n = int(res["first"][i]), int(res["counts"][i])
            wrap = np.asarray(res["wrap"][:, i], float)
            on = (wrap >= ONE_DEG) & ~lifted[:, i]
            r = np.where(on, paths.radius_of(item, c), math.inf)
            z = z_of(res["points"][:, lo + n // 2] * scale)
            out.append(L.Station(c.name, c.kind, s=float(c.s), radius=r, z=z, checked=bool(checked[i])))
        else:
            out.append(L.Station(c.name, c.kind, s=float(c.s), z=np.full(F, math.nan)))
    _fill_heights(out, res, scale, z_of)
    if sea is not None:
        from . import paths_sea
        Tz = z_of(np.asarray(sea["T_part"], float))
        tdz = z_of(np.asarray(sea["tdp_part"], float))
        hang_name = paths_sea.numbers(scene, item).get("hang_off", "") if F == 1 else wheels[-1].name
        out.append(L.Station(hang_name, L.HANG, s=float(item.length), z=Tz))
        hangs = (np.asarray(sea["suspended"]) >= paths_sea.NO_HANG) & (np.asarray(sea["h"]) >= paths_sea.NO_HANG)
        a = np.where(hangs, np.asarray(sea["a"], float), math.inf)
        out.append(L.Station("Touch-down", L.TDP, s=float(item.length), radius=a, z=tdz, under=True,
                             extra={"pull": np.asarray(sea["bottom"], float)}))
    return out


def _fill_heights(out, res, scale, z_of) -> None:
    """A roller's height: the drawn cable's point nearest its place along the cable (the s of its middle)."""
    s = np.asarray(res["s"], float) * scale
    for st in out:
        z = np.asarray(st.z, float)
        if z.ndim and np.isnan(z).all():
            j = np.argmin(np.abs(s - float(st.s)), axis=1)
            st.z = z_of(np.take_along_axis(np.asarray(res["points"], float) * scale, j[:, None, None], axis=1)[:, 0])


def table(scene, item, res: dict, sea: dict | None = None, pay=None, back: float | None = None) -> dict:
    """{"stations": [...], "pulls": [(F,) kN], "tightest": Bend, "low": [Bend]} for the panel / the notes."""
    from . import paths_sea
    st = stations(scene, item, res, sea, pay)
    mbr = paths_sea.min_bend(item)
    out = {"stations": st, "mbr": mbr, "tightest": L.tightest(st, mbr, ok=res["ok"]),
           "low": L.too_tight(st, mbr, ok=res["ok"])}
    if sea is not None:
        hang = next(x for x in st if x.kind == L.HANG)
        wet = paths_sea.weight(item)
        out["pulls"] = L.pulls(st, top=np.asarray(sea["top"], float), z_top=np.asarray(hang.z, float),
                               w_air=L.dry_weight(wet, float(item.diameter)), w_water=wet,
                               waterline=paths_sea.waterline(scene) or 0.0, back=back)
    return out
