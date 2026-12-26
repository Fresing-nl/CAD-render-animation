"""Study 0635 prototype: a workshop's settings -> its shapes, at two levels. No Blender.

``parts(d, detail)`` -> {name: Part} (0571's ``Part``: points, faces, a surface key per face).

* ``detail="simple"`` – the shell: walls with their holes, roofs, floors, a flat leaf in every door hole and a pane in
  every window hole (a bare hole shows an empty inside from the yard – found while rendering).
* ``detail="full"`` – everything the settings stand for: plinth, door frames / hoods / curtains / leaves, roof steel,
  columns, lamps, cranes on their runways, mezzanines with stairs, the things placed inside, floor markings, and the
  **fittings** worked out from the building itself (gutters, downpipes, ridge, coping, roof vents, cable trays, the
  sign, lamps over the doors, bollards at the big doors).

The SAME settings give both: the level is how a workshop is drawn, never what is stored.

The shell is 0571's prototype (``tasks/0571/proto/workshop.py``); its fixed surface keys are renamed here to
"<kind of surface>:<the material picked in the settings>" – what 0618's "surface kind per face + a material choice per
wall and roof" will give directly.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "0571", "proto"))

import workshop as W  # noqa: E402
import workshop_crane as WC  # noqa: E402

import checks as C  # noqa: E402
import workshop_gen as G  # noqa: E402

Part, box, beam, cylinder, prism = W.Part, W.box, W.beam, W.cylinder, W.prism


def _rename(part: Part, table: dict) -> Part:
    part.M = [table.get(m, m) for m in part.M]
    return part


def _wall_of(d, a, b):
    return next(w for w in d["walls"] if {w["a"], w["b"]} == {a, b})


def _inside_dir(d, dv, o):
    """Opening -> (centre, along, the unit normal that points INTO a room, wall thickness, True when both sides are
    rooms)."""
    (ax, ay), (bx, by) = d["nodes"][o["wall"][0]], d["nodes"][o["wall"][1]]
    ln = math.hypot(bx - ax, by - ay)
    u = np.array([(bx - ax) / ln, (by - ay) / ln])
    n = np.array([-u[1], u[0]])
    c = np.array([ax, ay]) + u * o["at"]
    t = _wall_of(d, *o["wall"])["t"]

    def inside(p):
        return any(r[0] < p[0] < r[1] and r[2] < p[1] < r[3] for r in dv["rects"].values())
    a, b = inside(c + n * (t / 2 + 0.3)), inside(c - n * (t / 2 + 0.3))
    return c, u, (n if a else -n), t, (a and b)


def parts(d: dict, detail: str = "full") -> dict:
    full = detail == "full"
    dv = G.derive(d)
    plan = C.to_plan(d)
    fit = d.get("fittings", {})
    accent = fit.get("accent", "door_grey")
    W.DADO = fit.get("plinth", 1.2) if full else 0.0
    out: dict[str, Part] = {}
    wall_mat = {}
    for w in d["walls"]:
        key = (w["a"], w["b"], w["t"])
        mat = w.get("material") or "metal_grey"
        wall_mat[(w["a"], w["b"])] = mat
        out[f"wall {w['a']}{w['b']}"] = _rename(W.wall_part(plan, key), {
            "wall_panel_out": "wall:" + mat, "wall_panel": "wall_in", "wall_dado": "plinth", "concrete": "plinth"})
    first_mat = {}
    for r in d["rooms"]:
        for w in d["walls"]:
            if w["a"] in r["nodes"] and w["b"] in r["nodes"]:
                first_mat.setdefault(r["name"], w.get("material") or "metal_grey")
    for v in plan.nodes:
        p = W.node_part(plan, v)
        if p is not None:
            out[f"node {v}"] = _rename(p, {"wall_panel_out": "wall:" + d["walls"][0]["material"],
                                           "wall_panel": "wall_in"})
    for r in d["rooms"]:
        room = plan.rooms[r["name"]]
        fl = W.floor_part(plan, room)
        out[f"floor {r['name']}"] = _rename(fl, {"floor_epoxy": "floor:epoxy", "floor_concrete": "floor:concrete",
                                                  "concrete": "plinth"})
        frames = dv["frames"].get(r["name"]) if full else None
        roof, steel = W.roof_part(plan, room, frames if r["roof"] == "pitched" else None)
        rm = "roof:" + (r.get("roof_material") or "roof_sheet_grey")
        out[f"roof {r['name']}"] = _rename(roof, {"roof": rm, "roof_saw": rm, "wall_panel": "roof_in",
                                                  "wall_panel_out": "wall:" + first_mat[r["name"]]})
        if full and steel.F:
            out[f"roofsteel {r['name']}"] = _rename(steel, {"steel_column": "steel", "galvanized": "galv"})
    # openings ---------------------------------------------------------------------------------------------------------
    op = Part("openings")
    for i, o in enumerate(d["openings"]):
        c, u, n, t, shared = _inside_dir(d, dv, o)
        hw, z0, z1 = o["width"] / 2, o["sill"], o["sill"] + o["height"]

        def quad(off, mat, s0=-hw, s1=hw, a=z0, b=z1):
            p0, p1 = c + u * s0 + n * off, c + u * s1 + n * off
            op.face([(p0[0], p0[1], a), (p1[0], p1[1], a), (p1[0], p1[1], b), (p0[0], p0[1], b)], mat)
        if not full:
            quad(0.0, "glass" if o["kind"] == "window" else "leaf:" + accent)
            continue
        specs = W.opening_parts(plan, plan.openings[i])
        for k, v in specs.items():
            if isinstance(v, Part):
                op.add(_rename(v, {"door": "glassframe" if o["kind"] == "window" else "leaf:" + accent,
                                   "door_frame": "frame", "window": "glass", "galvanized": "galv",
                                   "rubber": "rubber"}))
        if o["kind"] in ("roller", "gate"):                   # the curtain, closed (a joint in 0622)
            quad(t / 2 + 0.06, "slats:" + accent)
    out["openings"] = op
    if not full:
        return out

    # structure ----------------------------------------------------------------------------------------------------
    if dv["columns"]:
        out["columns"] = _rename(W.columns_part([c[:4] for c in dv["columns"]]),
                                 {"steel_column": "steel", "galvanized": "galv"})
    lamps = Part("lamps")
    rooms = {r["name"]: r for r in d["rooms"]}
    for x, y, z, kind, room in dv["lamps"]:
        top = rooms[room]["eaves"]
        if kind == "highbay":
            cylinder(lamps, (x, y, z), (x, y, z + 0.18), 0.24, "lamp_body", n=14, caps=False)
            lamps.face([(x + 0.24 * math.cos(a), y + 0.24 * math.sin(a), z + 0.18)
                        for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], "lamp_body")
            lamps.face([(x + 0.22 * math.cos(a), y + 0.22 * math.sin(a), z + 0.01)
                        for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)][::-1], "lamp_glow")
            cylinder(lamps, (x, y, z + 0.18), (x, y, top), 0.012, "galv", n=5, caps=False)
        elif kind == "linear":
            box(lamps, (x, y, z + 0.04), (1.5, 0.12, 0.06), "lamp_body")
            lamps.face([(x - 0.72, y + 0.05, z), (x + 0.72, y + 0.05, z), (x + 0.72, y - 0.05, z),
                        (x - 0.72, y - 0.05, z)], "lamp_glow")
            for xx in (x - 0.6, x + 0.6):
                cylinder(lamps, (xx, y, z + 0.07), (xx, y, top), 0.006, "galv", n=4, caps=False)
        else:
            box(lamps, (x, y, z), (0.3, 0.14, 0.1), "lamp_glow")
    if lamps.F:
        out["lamps"] = lamps
    for k, m in enumerate(dv["mezzanines"]):
        out[f"mezzanine {k}"] = _rename(W.mezzanine_part(m), {
            "steel_column": "steel", "galvanized": "galv", "rail_yellow": "yellow", "floor_epoxy": "floor:epoxy",
            "window": "glass"})
    for k, c in enumerate(dv["cranes"]):
        out[f"crane {k}"] = crane_part(c, dv)
    if d.get("walkways"):
        out["walkways"] = W.walkway_part([[tuple(p) for p in line] for line in d["walkways"]])
    th = Part("things")
    for t_ in d.get("things", []):
        thing(th, t_)
    if th.F:
        out["things"] = th
    out["fittings"] = fittings(d, dv, plan)
    return out


# ----------------------------------------------------------------------------------------------------------------------

def crane_part(c: dict, dv: dict) -> Part:
    """0571's crane on its runway, bridge at its parking place, hook a little down."""
    cr = WC.from_runway((c["y0"], c["y1"]), c["x0"], c["x1"], c["rail_z"], capacity_t=c["capacity_t"],
                        girders=c["girders"], name=c["name"])
    groups, info = WC.parts(cr)
    lim = cr.limits()
    bx = lim["bridge"][0] + (lim["bridge"][1] - lim["bridge"][0]) * c.get("park", 0.3)
    ty = (lim["trolley"][1]) * 0.35
    drop = min(1.5, lim["hoist"][1] * 0.4)
    origin = np.array([c["x0"], (c["y0"] + c["y1"]) / 2, 0.0])
    part = Part("crane")
    for name, p in groups.items():
        if not p.V:
            continue
        V = np.asarray(p.V, float)
        if name == "rope":
            V[:, 2] *= (info["rope_top"] - info["block_top"]) + drop
            V += (bx, ty, info["rope_top"])
        elif name == "bridge" or name == "pendant":
            V += (bx, 0, 0)
        elif name == "trolley":
            V += (bx, ty, 0)
        elif name == "hook":
            V += (bx, ty, -drop)
        q = Part("crane", [tuple(v) for v in V + origin], p.F, p.M)
        part.add(q)
    # the runway's brackets on the columns (the hall's, not the crane's)
    for x, y, s, h, room in dv["columns"]:
        if room == c["room"] and c["x0"] - 0.5 <= x <= c["x1"] + 0.5 and (abs(y - c["y0"]) < 1.0
                                                                          or abs(y - c["y1"]) < 1.0):
            sgn = 1 if y < (c["y0"] + c["y1"]) / 2 else -1
            box(part, (x, y + sgn * (s / 2 + 0.1), c["rail_z"] - 0.95), (0.3, 0.3 + s, 0.2), "steel")
    return _rename(part, {"steel_column": "steel", "rail_steel": "steel_dark", "rail_yellow": "yellow",
                          "galvanized": "galv", "machine_dark": "steel_dark", "machine_body": "galv",
                          "plate": "sign", "hook_stripes": "yellow"})


def thing(p: Part, t: dict) -> None:
    k, x, y, L, D, H = t["kind"], t["x"], t["y"], t["length"], t["depth"], t["height"]
    if k == "racking":
        n = max(1, int(round(L / 2.8)))
        lv = t.get("levels", 3)
        for row in (-1, 1):
            yc = y + row * (D / 4 + 0.025)
            for i in range(n + 1):
                xx = x - L / 2 + i * L / n
                for yy in (yc - 0.5, yc + 0.5):
                    box(p, (xx, yy, H / 2), (0.1, 0.08, H), "rack_blue")
                box(p, (xx, yc, H - 0.1), (0.05, 1.0, 0.05), "rack_blue")
            for j in range(lv):
                z = 0.3 + j * 1.9
                if j > 0:
                    for yy in (yc - 0.5, yc + 0.5):
                        box(p, (x, yy, z - 0.07), (L, 0.05, 0.12), "rack_orange")
                for i in range(n):
                    for s in range(3):                         # three pallets a bay; which are filled comes from the
                        u = ((i * 7 + j * 13 + s * 5 + int(x * 3) + (row + 1)) % 17) / 17.0     # place, not a seed
                        if u < t.get("load", 0.7):
                            px = x - L / 2 + (i + (s + 0.5) / 3) * L / n
                            h = 0.6 + 0.9 * (((i + j * 3 + s) % 5) / 4.0)
                            box(p, (px, yc, z + 0.07), (0.8, 1.0, 0.14), "wood")
                            box(p, (px, yc, z + 0.14 + h / 2), (0.76, 0.95, h), ("load_a", "load_b", "load_c")[(i + j + s) % 3])
    elif k == "workbench":
        box(p, (x, y, H - 0.02), (L, D, 0.04), "wood")
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(p, (x + sx * (L / 2 - 0.05), y + sy * (D / 2 - 0.05), (H - 0.04) / 2), (0.05, 0.05, H - 0.04), "steel")
        box(p, (x, y, 0.2), (L - 0.12, D - 0.12, 0.03), "galv")
        box(p, (x, y + D / 2 - 0.02, H + 0.3), (L, 0.03, 0.6), "board")
        box(p, (x - L / 2 + 0.25, y - D / 2 + 0.15, H + 0.08), (0.2, 0.14, 0.16), "steel_dark")       # vice
    elif k == "cabinet":
        box(p, (x, y, H / 2), (L, D, H), "cabinet")
    elif k == "bin":
        box(p, (x, y, H / 2 + 0.08), (L, D, H), "bin")
        box(p, (x, y, H + 0.085), (L - 0.08, D - 0.08, 0.01), "steel_dark")
    elif k == "pallet":
        box(p, (x, y, 0.07), (L, D, 0.14), "wood")
        if H > 0.2:
            box(p, (x, y, 0.14 + (H - 0.14) / 2), (L - 0.06, D - 0.06, H - 0.14), "load_a")
    elif k == "shelf":
        for sx in (-1, 1):
            box(p, (x + sx * (L / 2 - 0.02), y, H / 2), (0.04, D, H), "wood")
        for j in range(4):
            box(p, (x, y, 0.15 + j * (H - 0.2) / 3), (L, D, 0.03), "wood")
    elif k == "screen":
        box(p, (x, y, H / 2 + 0.1), (L - 0.06, 0.02, H - 0.1), "screen")
        for sx in (-1, 1):
            box(p, (x + sx * (L / 2 - 0.02), y, H / 2), (0.04, 0.04, H), "steel_dark")
            box(p, (x + sx * (L / 2 - 0.02), y, 0.02), (0.05, D, 0.04), "steel_dark")
    elif k == "steel_rack":
        for i in range(4):
            xx = x - L / 2 + 0.3 + i * (L - 0.6) / 3
            box(p, (xx, y, H / 2), (0.15, 0.2, H), "rack_blue")
            box(p, (xx, y, 0.06), (0.15, D, 0.12), "rack_blue")
            for j in range(3):
                z = 0.8 + j * 0.9
                box(p, (xx, y, z), (0.1, D, 0.1), "rack_blue")
        for j in range(3):
            for s in (-1, 1):
                box(p, (x, y + s * D / 3, 0.8 + j * 0.9 + 0.12), (L - 0.3, 0.3, 0.14), "steel_dark")


def fittings(d: dict, dv: dict, plan) -> Part:
    p = Part("fittings")
    fit = d.get("fittings", {})
    rooms = {r["name"]: r for r in d["rooms"]}
    for name, (x0, x1, y0, y1) in dv["rects"].items():
        r = rooms[name]
        z = r["eaves"]
        t0, t1 = G.wall_t(d, r, "y0"), G.wall_t(d, r, "y1")
        frames = dv["frames"].get(name) or [x0, x1]
        if r["roof"] == "pitched":
            ya, yb = y0 - t0 / 2 - 0.35, y1 + t1 / 2 + 0.35
            tp = math.tan(math.radians(r["pitch"]))
            zr = z + ((y0 + y1) / 2 - ya) * tp + 0.15
            if fit.get("gutters"):
                for yy, s in ((ya, -1), (yb, 1)):
                    beam(p, (x0 - 0.3, yy + s * 0.08, z + 0.02), (x1 + 0.3, yy + s * 0.08, z + 0.02), 0.16, 0.12, "gutter")
                    if fit.get("downpipes"):
                        xs = frames[::2] if len(frames) > 3 else [frames[0], frames[-1]]
                        for xx in xs:
                            yw = (y0 - t0 / 2 - 0.07) if s < 0 else (y1 + t1 / 2 + 0.07)
                            cylinder(p, (xx, yy + s * 0.08, z - 0.04), (xx, yw, z - 0.5), 0.05, "gutter", n=8, caps=False)
                            cylinder(p, (xx, yw, z - 0.5), (xx, yw, 0.15), 0.05, "gutter", n=8, caps=False)
                    else:
                        cylinder(p, (x1 + 0.2, yy + s * 0.08, z - 0.04), (x1 + 0.2, yy + s * 0.08, 0.15), 0.035, "gutter",
                                 n=6, caps=False)
            beam(p, (x0 - 0.4, (y0 + y1) / 2, zr + 0.02), (x1 + 0.4, (y0 + y1) / 2, zr + 0.02), 0.5, 0.04, "gutter")   # ridge
            if z >= 8 and len(frames) > 3:                     # roof fans along the ridge
                for xx in frames[1:-1:2]:
                    box(p, (xx + 1.5, (y0 + y1) / 2, zr + 0.35), (1.2, 1.2, 0.6), "galv")
        else:                                                  # a flat roof: a coping on the parapet
            zc = z + 0.5
            for ax, ay, bx, by in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
                if _shared_edge(dv, name, ax, ay, bx, by):
                    continue
                beam(p, (ax, ay, zc + 0.02), (bx, by, zc + 0.02), 0.42, 0.05, "gutter")
        if fit.get("cable_trays") and r.get("columns"):
            s = r["columns"]["size"]
            zt = min(z - 0.8, 5.0)
            for yy in (y0 + t0 / 2 + s + 0.3, y1 - t1 / 2 - s - 0.3):
                beam(p, (x0 + 0.6, yy, zt), (x1 - 0.6, yy, zt), 0.3, 0.06, "galv")
                for xx in frames[1:-1]:
                    cylinder(p, (xx, yy, zt), (xx, yy, min(z, zt + 1.2)), 0.008, "galv", n=4, caps=False)
    main = None
    for o in d["openings"]:
        if o["kind"] == "window":
            continue
        c, u, n, t, shared = _inside_dir(d, dv, o)
        if shared:
            continue
        out_n = -n
        top = o["height"]
        if fit.get("door_lamps"):
            q = c + out_n * (t / 2 + 0.07)
            beam(p, (q[0] - u[0] * 0.15, q[1] - u[1] * 0.15, top + 0.35), (q[0] + u[0] * 0.15, q[1] + u[1] * 0.15, top + 0.35),
                 0.12, 0.1, "lamp_glow")
        if fit.get("bollards") and o["width"] >= 3.0:
            for s in (-1, 1):
                q = c + u * s * (o["width"] / 2 + 0.25) + out_n * (t / 2 + 0.6)
                cylinder(p, (q[0], q[1], 0), (q[0], q[1], 1.0), 0.08, "yellow", n=10)
        if main is None and o["kind"] != "door":
            main = (o, c, u, out_n, t)
    if fit.get("sign") and main:
        o, c, u, out_n, t = main
        wd = min(6.0, max(1.6, o["width"] * 0.8))
        hall = d["rooms"][0]
        zs = min(o["height"] + 1.3, hall["eaves"] - 0.6)
        q = c + out_n * (t / 2 + 0.04)
        beam(p, (q[0] - u[0] * wd / 2, q[1] - u[1] * wd / 2, zs), (q[0] + u[0] * wd / 2, q[1] + u[1] * wd / 2, zs), 0.05,
             min(0.9, wd * 0.22), "sign")
    return p


def _shared_edge(dv, name, ax, ay, bx, by) -> bool:
    """True when another (taller or equal) room lies on the other side of this edge of a room's rectangle."""
    mx, my = (ax + bx) / 2, (ay + by) / 2
    for other, (x0, x1, y0, y1) in dv["rects"].items():
        if other != name and x0 - 1e-6 <= mx <= x1 + 1e-6 and y0 - 1e-6 <= my <= y1 + 1e-6:
            return True
    return False


def triangles(ps: dict) -> int:
    return sum(p.tris() for p in ps.values())


def changed_parts(d: dict, node: str) -> set:
    """The parts a moved corner rewrites (0571's ``parts_of_node`` + what follows by rule here)."""
    plan = C.to_plan(d)
    out = set()
    for name in W.parts_of_node(plan, node):
        out.add(name.replace("steel ", "roofsteel ") if name.startswith("steel ") else
                ("openings" if name.startswith("opening ") else name))
    return out | {"columns", "lamps", "fittings", "crane 0"}
