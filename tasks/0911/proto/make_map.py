"""An invented square of the app's Outdoor tab -> a folder a game reads: heights and ground paint as pictures, roads / houses / water as .glb
in blocks, plants as a list of places.   ~/venv/bin/python make_map.py village 700 <out> [--hall]       (never a real address)"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [REPO, os.path.join(REPO, "tools"), HERE]
import make_test_places as M
from fresing_render.core import mapdata, plant_shapes as PS, real_place, roads as R, road_junctions as RJ, scatter as S, terrain as T, water as WA, workshop as W, workshop_looks as WL
from glb import Glb, Palette, png

BLOCK = 128.0


def block(co):
    c = co.mean(0)
    return int(np.floor(c[0] / BLOCK)), int(np.floor(c[1] / BLOCK))


def flat(V, F):
    """Faces with corners of their own and their normal."""
    F = np.asarray(F)
    P = V[F.ravel()].reshape(len(F), F.shape[1], 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    k = F.shape[1]
    base = np.arange(len(F))[:, None] * k
    T_ = np.concatenate([base + (0, i, i + 1) for i in range(1, k - 1)])
    return P.reshape(-1, 3), np.repeat(n, k, 0), T_


def main(name, side, out, hall):
    os.makedirs(out, exist_ok=True)
    clock, t0 = {}, time.time()
    md = mapdata.read(json.dumps((M.build(name) if name in M.NAMES else M.big(name, side)).data()).encode())
    ground = None
    if name in M.NAMES:
        x0, y0, x1, y1 = real_place.rect_of(side, side)
        X, Y = np.meshgrid(np.arange(x0, x1 + .5), np.arange(y0, y1 + .5))
        ground = M.ground(name, X, Y)
    pl = real_place.make(md, M.LAT, M.LON, side, side, ground=ground)
    t = pl.terrain
    clock["the app makes the place"] = time.time() - t0
    t0 = time.time()
    info = {"name": name, "rect": list(t.rect), "step": t.step, "shape": list(t.shape), "counts": pl.counts, "files": {}}
    if hall:                                                   # the hall's place: a level pad beside the main street
        x, y, turn = hall
        z = float(t.height(np.array([x]), np.array([y]))[0])
        c_, s_ = abs(np.cos(turn)), abs(np.sin(turn))
        lx, ly = (60 * c_ + 44 * s_) / 2, (60 * s_ + 44 * c_) / 2
        t.add_stamp(T.Pad(id="hall", rect=(x - lx, y - ly, x + lx, y + ly), z=z))
        info["hall"] = [x, y, z, turn]
    h = t.h.astype(float)
    lo, hi = float(h.min()), float(h.max())
    span = max(hi - lo, .001)
    q = np.round((h - lo) / span * 65535).astype("<u2")
    q.tofile(os.path.join(out, "heights.u16"))
    info["low"], info["span"] = lo, span
    p = np.round(np.moveaxis(np.asarray(t.shares if t.shares is not None else t.paint), 0, -1) * 255).astype(np.uint8)
    for k in (0, 1):
        open(os.path.join(out, f"paint{k}.png"), "wb").write(png(p[:, :, 4 * k:4 * k + 4]))
    info["slots"] = [s.kind for s in t.slots]
    # roads and crossings
    g, by = Glb(), {}
    grey = [g.material("asphalt", (.055, .055, .058, 1), .9), g.material("kerb", (.33, .32, .30, 1), .85), g.material("pavement", (.22, .21, .20, 1), .9), g.material("white", (.75, .75, .73, 1), .6)]
    rs = [s for s in t.stamps if isinstance(s, R.Road)]
    js = [s for s in t.stamps if isinstance(s, RJ.Junction)]
    lines = []
    for r in rs:
        m = R.mesh(r, [o for o in t.stamps if o is not r and isinstance(o, (R.Road, RJ.Junction))], t)
        if m is None:
            continue
        ln = r.line()
        at = np.asarray(ln.xy, float)[:, :2]
        step = np.r_[0, np.cumsum(np.hypot(*np.diff(at, axis=0).T))]
        s_ = np.arange(0, step[-1], 4.0)
        px, py = np.interp(s_, step, at[:, 0]), np.interp(s_, step, at[:, 1])
        lines.append({"half": r.half, "points": np.round(np.stack([px, py], 1), 2).tolist(), "length": float(step[-1])})
        co, F, mt = np.asarray(m["co"], float), np.asarray(m["faces"])[:, ::-1], np.asarray(m["mat"])
        co[:, 2] = np.maximum(co[:, 2], t.height(co[:, 0], co[:, 1]) + .01)      # never under the ground's own triangles (1 m apart)
        mid = co[F].mean(1)
        cell = np.floor(mid[:, :2] / BLOCK).astype(int)
        for c in np.unique(cell, axis=0):
            for k in np.unique(mt):
                s = (cell == c).all(1) & (mt == k)
                if s.any():
                    by.setdefault((tuple(c), int(k)), []).append(flat(co, F[s]))
    blocks = {}
    for (c, k), L in sorted(by.items()):
        n = np.cumsum([0] + [len(a[0]) for a in L])
        blocks.setdefault(c, []).append((grey[k], np.concatenate([a[0] for a in L]), np.concatenate([a[1] for a in L]), None, np.concatenate([a[2] + n[i] for i, a in enumerate(L)])))
    for c, prims in blocks.items():
        g.node(f"road_{c[0]}_{c[1]}", g.mesh("road", prims))
    json.dump(lines, open(os.path.join(out, "lines.json"), "w"))      # the middle lines, for the traffic
    info["files"]["roads.glb"] = {"bytes": g.save(os.path.join(out, "roads.glb")), "triangles": g.tris, "surfaces": sum(len(m["primitives"]) for m in g.d["meshes"])}
    # houses: every surface's plain colour in one palette, one mesh a block
    ws = pl.workshop
    parts = W.parts(ws, "simple")
    looks, cells = {}, {}
    for key, part in parts.items():
        a = part.arrays()
        if not len(a["co"]):
            continue
        c = block(a["co"])
        co, st, tot = a["co"].astype(float), a["loop_start"], a["loop_total"]
        for i, (kind, choice) in enumerate(a["slots"]):
            r = WL.resolve(kind, choice)
            col = getattr(r, "colour", None) or getattr(r, "rgb", None)
            looks.setdefault((kind, choice), col or W.KIND_COLOUR[kind])
            for f in np.flatnonzero(a["slot"] == i):
                cells.setdefault(c, []).append(((kind, choice), co[st[f]:st[f] + tot[f]]))
    g = Glb()
    lin = lambda s: tuple(((np.array(s) + .055) / 1.055) ** 2.4)
    pal = Palette(g, {k: (lin(v), .8, 0) for k, v in looks.items()}, ())
    for c, L in cells.items():
        rows = []
        for k, P in L:
            nn = np.cross(P[1] - P[0], P[2] - P[0]); nn /= max(np.linalg.norm(nn), 1e-12)
            rows.append((k, P, np.tile(nn, (len(P), 1)), np.array([(0, i, i + 1) for i in range(1, len(P) - 1)])))
        g.node(f"houses_{c[0]}_{c[1]}", g.mesh("houses", pal.prims(rows)))
    info["files"]["houses.glb"] = {"bytes": g.save(os.path.join(out, "houses.glb")), "triangles": g.tris, "blocks": len(cells), "houses": len(ws.rooms)}
    # water
    g = Glb()
    wm = g.material("water", (.02, .045, .04, .82), .06, 0, alpha="BLEND")
    for b in WA.sync(t).bodies:
        r = WA.surface_mesh(t, b)
        V, F = np.asarray(r[0], float), np.asarray(r[1])
        if len(F):
            g.node(f"water_{b.id}", g.mesh("water", [(wm, V, np.tile((0, 0, 1.), (len(V), 1)), None, F)]))
    info["files"]["water.glb"] = {"bytes": g.save(os.path.join(out, "water.glb")), "triangles": g.tris}
    # plants: the shapes once, their places as numbers (x, y, z, yaw, scale, shape)
    from plant_colours import COLOUR
    rows, names, g = [], [], Glb()
    mats = {}
    for l in pl.scatter.layers:
        if S.KINDS[l.kind].dense:
            continue
        P = S.points(t, l)
        P["var"] = P["var"] % 4                                 # four shapes a kind are enough for a game
        for v in np.unique(P["var"]):
            for lod in ("FAR", "VIEW"):
                nm = f"{l.kind}_{v}_{lod}"
                if nm not in names:
                    names.append(nm)
                    b = PS.shape(l.kind, int(v), lod)
                    V, prims = b.verts(), []
                    for F, m, _u in b._f:
                        a, n, T_ = flat(V, F)
                        if m not in mats:
                            mats[m] = g.material(m, (*COLOUR.get(m, (.06, .12, .03)), 1), .85, double=not m.startswith("bark"))
                        prims.append((mats[m], a, n, None, T_))
                    pp = {}
                    for q_ in prims:
                        pp.setdefault(q_[0], []).append(q_)
                    done = []
                    for m, L in pp.items():
                        n = np.cumsum([0] + [len(q_[1]) for q_ in L])
                        done.append((m, np.concatenate([q_[1] for q_ in L]), np.concatenate([q_[2] for q_ in L]), None, np.concatenate([q_[4] + n[i] for i, q_ in enumerate(L)])))
                    g.node(nm, g.mesh(nm, done))
            s = P["var"] == v
            k = names.index(f"{l.kind}_{v}_FAR")
            rows.append(np.stack([P["x"][s], P["y"][s], P["z"][s], P["yaw"][s], P["scale"][s], np.full(s.sum(), k)], 1))
    A = np.concatenate(rows).astype("<f4") if rows else np.zeros((0, 6), "<f4")
    A.tofile(os.path.join(out, "plants.f32"))
    info["plants"] = {"count": len(A), "shapes": names}
    info["files"]["plants.glb"] = {"bytes": g.save(os.path.join(out, "plants.glb")), "triangles": g.tris}
    clock["written"] = time.time() - t0
    for f in ("heights.u16", "paint0.png", "paint1.png", "plants.f32"):
        info["files"][f] = {"bytes": os.path.getsize(os.path.join(out, f))}
    info["seconds"] = {k: round(v, 1) for k, v in clock.items()}
    info["bytes"] = sum(v["bytes"] for v in info["files"].values())
    json.dump(info, open(os.path.join(out, "map.json"), "w"), indent=1, default=float)
    print(json.dumps({k: info[k] for k in ("counts", "files", "bytes", "seconds", "span", "plants")}, default=float)[:2500])


if __name__ == "__main__":
    a = sys.argv
    main(a[1], float(a[2]), a[3], [float(x) for x in a[4].split(",")] if len(a) > 4 else None)
