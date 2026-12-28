"""The plan sheets of a multi-crane lift in the project (task 0612, Lifting lane M4): 8 Lifting plan > Plan and
drawings' **Plan sheet (PDF)…** and **Drawings (DXF)…** on a load that is in a multi-crane lift (0610's item) write
this lift's set instead of the single-crane plan (``lifting_plan.write_pdf`` / ``write_dxf`` hand over here).

* **The set** (one file per sheet, so each crane's crew gets its own and the person who directs the lift the
  combined one): "<project> – multi-lift <lift> – <crane>.pdf" for every crane and "<project> – multi-lift <lift> –
  combined.pdf" (the combined sheet, then the drawings per event), next to the project's outputs; the DXF files go
  into the lift drawings folder (``lifting_plan.dxf_dir``): "multi-lift <lift> – NN <event> – plan view.dxf" and
  "… – side view.dxf" (mm, R12; one per view, as the single sheet's).
* **What it reads:** the core lift from the project (``lifting_multi.core_lift``: the cranes, the load, the holds,
  the lead motions and the saved plan, the user's event names) and the cranes' parts at each event (the single
  sheet's ``Parts``, moved by each crane's own kinematics). Nothing is saved or changed in the project: the events
  are found again from the played slider (as Check does) without writing them back.
* **Refused in one sentence** when the lift cannot be played: not proposed, a crane or the load gone, its slider or a
  crane's lead motion deleted (``lifting_multi.problems``).
"""

from __future__ import annotations

import datetime
import os
import re
import time

import numpy as np

from ..core import lifting as core
from ..core import lifting_drawing as LD
from ..core import lifting_multi_sheet as S
from ..core import lifting_sheet as LS
from . import lifting

STOPS = ("no longer", "deleted", "gone", "Not proposed")          # problems that keep the sheets from being made
TIMING: dict = {}                                                  # the last set's times (tests, the PC check)


def lift_of(scene, load=None):
    """The multi-crane lift of ``load`` (default: the active load), or None."""
    from . import lifting_multi as ML
    load = load if load is not None else lifting.active_load(scene)
    return ML.of_load(scene, load) if load is not None else None


def refusal(scene, it) -> str:
    """Why the lift's sheets cannot be made, in one sentence, or ''."""
    from . import lifting_multi as ML
    for p in ML.problems(scene, it):
        if any(w in p for w in STOPS):
            return p
    return ""


def _base(scene) -> str:
    from . import lifting_plan
    return lifting_plan._base(scene)


def _safe(s: str) -> str:
    from . import lifting_plan
    return lifting_plan._safe(s)


def pdf_paths(scene, it) -> dict:
    """{crane name | "combined": path} of the set's PDF files."""
    from . import render
    d = render.default_output_dir(scene)
    head = f"{_base(scene)} – multi-lift {_safe(it.name)} – "
    out = {r.crane: os.path.join(d, head + _safe(r.crane) + ".pdf") for r in it.cranes}
    out["combined"] = os.path.join(d, head + "combined.pdf")
    return out


def _crane_words(scene, name: str) -> tuple:
    """(what the crane is, its chart line) in plain words."""
    c = next((x for x in lifting.plan(scene).cranes if x.name == name), None)
    if c is None:
        return name, "–"
    item = os.path.basename(str(lifting.path_of(c) or "").rstrip("/\\")) or "crane"
    charts = lifting.charts_of(c)
    chart = charts[0].name if charts else "none"
    if len(charts) > 1:
        chart += f" (+ {len(charts) - 1} more, by boom and set-up)"
    return f"{item} – {lifting.boom_words(c)}", chart


def _info(scene, it, lift) -> LS.Info:
    from .. import __version__ as version
    from . import lifting_plan
    load = lifting.plan(scene).loads.get(it.load)
    import bpy
    m, _how = lifting.load_mass(scene, load) if load is not None else (0.0, "")
    sample = any(getattr(ch, "sample", False) for c in lifting.plan(scene).cranes
                 if any(r.crane == c.name for r in it.cranes) for ch in lifting.charts_of(c))
    return LS.Info(title=f"Lift plan – {it.name}", project=_base(scene) if bpy.data.filepath else "not saved yet",
                   lift=it.name, crane=", ".join(r.crane for r in it.cranes),
                   load=f"{it.load}, " + LD.mass_text(core.tonnes(m * (float(load.contingency) if load is not None
                                                                          else 1.0)), lifting_plan.units(scene)),
                   rigging=lifting_plan.rigging_words(load) if load is not None else "none",
                   date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), version=version, sample=sample,
                   units=lifting_plan.units(scene), signoff=lifting_plan.signoff(scene))


def _groups(scene, it):
    """``groups(crane, values)`` for ``event_views``: each crane's parts read once (the single sheet's ``Parts``)."""
    from . import lifting_plan
    parts = {}
    for r in it.cranes:
        c = next((x for x in lifting.plan(scene).cranes if x.name == r.crane), None)
        if c is not None and c.root is not None:
            parts[r.crane] = lifting_plan.Parts(scene, c, None)

    def groups(key, values):
        p = parts.get(key)
        return p.groups(values) if p is not None else []
    return groups


def _load_points(scene, it, lift) -> list:
    """Per body [(name, kind, points at rest)]: the load's parts (as they stand at rest), body 0."""
    from . import lifting_multi as ML
    from . import lifting_plan
    load = lifting.plan(scene).loads.get(it.load)
    items = []
    for ob in lifting.load_parts(load) if load is not None else ():
        if ob.type != "MESH" or not len(ob.data.vertices):
            continue
        n = len(ob.data.vertices)
        v = np.empty(n * 3, np.float32)
        ob.data.vertices.foreach_get("co", v)
        M = np.array(ML._rest_world(ob))
        pw = v.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]
        items.append((load.name, "load", lifting_plan.support(pw)))
    bodies = [items or [(lift.load.name, "load", [s.point for s in lift.load.supports] or [lift.load.cog])]]
    for b in getattr(lift, "spreaders", None) or ():
        pts = getattr(b, "points", None)
        if pts is not None and len(pts):
            bodies.append([(getattr(b, "name", "spreader"), "rigging", pts)])
    return bodies


def data(scene, it, views: bool = True) -> S.Data:
    """The sheets' data of lift ``it`` (refused in words when it cannot be played), its words in the project's Units
    for outputs (task 0536k)."""
    from ..core import units as U
    from . import lifting_plan
    with U.using(lifting_plan.units(scene)):
        return _data(scene, it, views)


def _data(scene, it, views: bool) -> S.Data:
    from . import lifting_multi as ML
    why = refusal(scene, it)
    if why:
        raise ValueError(why)
    t0 = time.perf_counter()
    lift = ML.core_lift(scene, it)
    if lift.plan is None:
        raise ValueError("Propose the lift first: there is nothing to put on a sheet yet.")
    from . import lifting_multi_sea
    lift.sea = lifting_multi_sea.sea_of(scene, it)               # task 0858f
    cranes = []
    for r in it.cranes:
        w, ch = _crane_words(scene, r.crane)
        cranes.append(S.CraneSheet(r.crane, w, ch))
    d = S.gather(lift, _info(scene, it, lift), cranes)
    from . import gear_rating                       # task 0833a: never rated for several cranes – said on the sheet
    d.words.insert(1, gear_rating.SEVERAL_PLAN)
    from . import lifting_sea
    if lifting_sea.on(scene):                       # task 0833d
        d.words.insert(1, lifting_sea.said(scene))
        lifting_multi_sea.work_lines(scene)
        text = lifting_multi_sea.line(scene, it)[0]          # task 0858f: how the two sides move against each other
        if text:
            d.words.insert(1, text.rstrip(".") + ".")
    TIMING["gather_s"] = round(time.perf_counter() - t0, 3)
    if views:
        t1 = time.perf_counter()
        d.views = S.event_views(lift, d.events, groups=_groups(scene, it), load=_load_points(scene, it, lift))
        TIMING["views_s"] = round(time.perf_counter() - t1, 3)
    return d


def _write(path: str, data_: bytes) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    from ..core.picture_file import write_whole
    write_whole(path, data_)


def write_pdf(scene, it, paper: str | None = None, folder: str | None = None) -> dict:
    """Write the set: one PDF per crane + the combined one (with the drawings per event). Returns {"path" (the
    combined), "paths", "pages" (all), "per_file", "events", "seconds"}."""
    t0 = time.perf_counter()
    d = data(scene, it)
    paper = paper or getattr(lifting.plan(scene), "sheet_paper", "A4") or "A4"
    paths = pdf_paths(scene, it)
    if folder:
        paths = {k: os.path.join(folder, os.path.basename(v)) for k, v in paths.items()}
    per = {}
    for c in d.cranes:
        b = S.crane_pdf(d, c.key, paper).to_bytes()
        _write(paths[c.key], b)
        per[c.key] = b.count(b"/Type /Page ")
    b = S.combined_pdf(d, paper).to_bytes()
    _write(paths["combined"], b)
    per["combined"] = b.count(b"/Type /Page ")
    TIMING["pdf_s"] = round(time.perf_counter() - t0, 3)
    return {"path": paths["combined"], "paths": paths, "pages": sum(per.values()), "per_file": per,
            "events": len(d.views), "steps": len(d.views), "n_steps": len(d.views), "picture": False,
            "seconds": TIMING["pdf_s"], "bytes": len(b), "multi": it.name}


def dxf_names(it) -> re.Pattern:
    return re.compile(r"^multi-lift " + re.escape(_safe(it.name)) + r" – \d\d .* – (plan|side) view\.dxf$")


def write_dxf(scene, it, folder: str | None = None, paper: str | None = None) -> dict:
    """One DXF per view per event into the lift drawings folder (this lift's old ones replaced, never another file).
    Returns {"folder", "files", "events", "seconds"}."""
    from . import lifting_plan
    t0 = time.perf_counter()
    d = data(scene, it)
    paper = paper or getattr(lifting.plan(scene), "sheet_paper", "A4") or "A4"
    W, H = LS.PAPERS.get(paper, LS.PAPERS["A4"])
    u = d.info.units
    folder = folder or lifting_plan.dxf_dir(scene)
    os.makedirs(folder, exist_ok=True)
    old = dxf_names(it)
    for f in os.listdir(folder):
        if old.match(f):
            try:
                os.remove(os.path.join(folder, f))
            except OSError:
                pass
    files = []
    plan_box = ((W - 20.0) * 0.58, H - 70.0)
    side_box = ((W - 20.0) * 0.42 - 4.0, H - 70.0)
    for i, ms in enumerate(d.views):
        for view, make, box in (("plan", LD.multi_plan_view, plan_box), ("side", LD.multi_side_view, side_box)):
            dr = make(ms, box, u)
            name = f"multi-lift {_safe(it.name)} – {i + 1:02d} {_safe(ms.title)} – {view} view.dxf"
            p = os.path.join(folder, name)
            tmp = p + ".part"
            with open(tmp, "w", encoding="ascii", newline="\r\n") as fh:
                fh.write(LD.to_dxf(dr, f"{it.name}: {ms.title} ({ms.at:.1f} % of the slider) – {view} view"))
            os.replace(tmp, p)
            files.append(p)
    return {"folder": folder, "files": files, "events": len(d.views), "steps": len(d.views),
            "n_steps": len(d.views), "seconds": round(time.perf_counter() - t0, 3), "multi": it.name}


def summary(scene, it) -> dict:
    """For tests and the PC check: the set's numbers (no files) – the events, each drawing's measures, the bands, the
    worst rows per crane."""
    d = data(scene, it)
    return {"multi": it.name, "events": [(e[0], e[1]) for e in d.events], "bands": list(d.bands),
            "views": [LD.multi_measures(ms) for ms in d.views],
            "worst": {k: [r.to_dict() for r in rows] for k, rows in d.worst.items()},
            "files": len(d.cranes) + 1, "dxf": 2 * len(d.views)}


def count_words(got: dict) -> str:
    """"2 crane sheets + the combined one, 3 events" for the messages."""
    n = len(got.get("paths", {})) - 1 if "paths" in got else None
    ev = got.get("events", 0)
    head = f"{n} crane sheet{'s' if n != 1 else ''} + the combined one, " if n is not None else ""
    return head + f"{ev} event{'s' if ev != 1 else ''}"
