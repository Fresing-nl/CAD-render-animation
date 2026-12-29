"""Where the 3D page draws a wire, cable, hose or chain on a moving ship, against the app (task 0866a). Not a test; needs
``bpy``. Shared by the ``test_web3d_ride*`` files.

``Page`` reads an exported page back and works out, with the Python twins of the page's scripts, where it has a thing at any
moment: ``ts`` = the sea's second, ``t`` = the animation's, ``on`` = the visitor's Vessel motion switch. ``off`` is the
measure: every spot of the app's line that lies on something (a wheel, a fitting, a clip, the seabed) is taken along with
that thing to where the PAGE has the thing; how far the page's line passes from it is the error."""

from __future__ import annotations

import os

import numpy as np

import bpy

import test_web3d_moving as MV
from fresing_render.blender import build, logic, vessel_motion as VM, web3d, web3d_env
from fresing_render.core import web3d as core, web3d_env as env, web3d_ride as K, web3d_sail as SAIL, web3d_tubes as T

E4 = np.eye(4)


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def frame(sc, f):
    sc.frame_set(f)
    sc.frame_set(f)
    update()


def put(M, p):
    p = np.asarray(p, np.float64)
    return p @ M[:3, :3].T + M[:3, 3]


class Page:
    def __init__(self, sc, folder, vessel: bool, animation: bool, name="p", **kw):
        sc.fresing.web3d.env_mode = "PROJECT"
        self.sc = sc
        ch = dict(web3d_env.choice(sc), vessel=vessel)
        self.job = web3d.Job(sc, os.path.join(str(folder), name + ".glb"), size=256, hide_names=False, surroundings=ch,
                             animation=animation, light="LIVE", **kw)
        self.out = self.job.run()
        update()
        data = open(self.out["path"], "rb").read()
        assert core.problems(data) == []
        self.doc, self.binary = core.read_glb(data)
        self.html = self.out["html"]
        self.text = open(self.html, encoding="utf-8").read()
        self.st = env.page_settings(self.text)
        self.nodes = {ob.name: k for ob, k in self.job._nodes}
        self.vessel = self.st.get("vessel")
        self.start = float((self.st.get("time") or {}).get("start", 0.0))
        self.chan, self._stand = {}, {}
        for c in (self.doc.get("animations") or [{}])[0].get("channels", []) if self.st.get("animated", animation) else []:
            s = self.doc["animations"][0]["samplers"][c["sampler"]]
            self.chan.setdefault(c["target"]["node"], {})[c["target"]["path"]] = (
                core.accessor_array(self.doc, self.binary, s["input"]), core.accessor_array(self.doc, self.binary, s["output"]))

    def stands_for(self, ob):
        """A part on the page that moves with ``ob`` (a joint's empty holds a wheel: the wheel's own part)."""
        if ob is None or ob.name in self.nodes:
            return ob
        if ob.name not in self._stand:
            best = None
            for name in self.nodes:
                x, k = self.sc.objects.get(name), 0
                if x is None or x.modifiers:
                    continue
                part = x
                while x is not None and x != ob:
                    x, k = build.above(x), k + 1
                if x is not None and (best is None or k < best[0]):
                    best = (k, part)
            assert best is not None, f"no part on the page rides on {ob.name}"
            self._stand[ob.name] = best[1].name
        return self.sc.objects[self._stand[ob.name]]

    def place(self, ob, t: float) -> np.ndarray:
        """The node's own place (below the page's groups) at the animation's second ``t``."""
        k = self.nodes[ob.name]
        nd, ch = self.doc["nodes"][k], self.chan.get(k, {})
        if "matrix" in nd:
            return np.array(nd["matrix"], np.float64).reshape(4, 4).T
        m = np.eye(4)
        q = MV._sample(*ch["rotation"], t, rot=True) if "rotation" in ch else np.array(nd.get("rotation", [0, 0, 0, 1]))
        m[:3, :3] = core.quat_to_matrix(q)[:3, :3] @ np.diag(nd.get("scale", [1.0, 1.0, 1.0]))
        m[:3, 3] = MV._sample(*ch["translation"], t) if "translation" in ch else nd.get("translation", [0, 0, 0])
        return m

    def extras(self, ob) -> dict:
        return self.doc["nodes"][self.nodes[ob.name]].get("extras") or {}

    def ship(self, ob, ts: float, on: bool) -> np.ndarray:
        """What the page's own ship motion does to a part (the group its node says it is in). On a page with vessels that
        sail or things that float (task 0844b) ``ts`` is the film's moment."""
        if self.st.get("sail"):
            return SAIL.matrix(self.st["sail"], self.vessel, self.extras(ob).get("fr_vm", ""), ts - self.start, True, on, ts)
        return env.vessel_matrix(self.vessel, ts, self.extras(ob).get("fr_vm", "")) if self.vessel and on else E4

    def moves(self, spec, ts, t, on):
        if self.st.get("sail"):
            def g(at, mode, moves=True):
                return SAIL.matrix(self.st["sail"], self.vessel, mode, at, True, moves, self.start + at)
            rb, now = spec.get("rb", ""), ts - self.start
            back, then = np.linalg.inv(g(now, rb, on)), g(t, rb)
            return np.array([back @ g(now, m, on) @ np.linalg.inv(g(t, m)) @ then for m in spec["rg"]]).reshape(-1, 4, 4)
        return K.matrices(self.vessel, on, ts, self.start + t, spec.get("rb", ""), spec["rg"])

    def line(self, ob, ts, t, on=True):
        """(points (n, 3) of the middle line in the world, None) – or (None, points of the mesh) for a still plain hose."""
        M, ex = self.place(ob, t), self.extras(ob)
        G = self.ship(ob, ts, on)
        spec = ex.get("fr_tube")
        if spec is None:
            return None, put(G @ M, self.mesh(ob))
        a = MV.arrays(self.doc, self.binary, spec)
        p = T.at(spec, a, t)["points"]
        if spec.get("rw") is not None:
            n = len(spec["rg"])
            rw = core.accessor_array(self.doc, self.binary, spec["rw"]).reshape(max(int(spec.get("k", 1)), 1), -1, n) / 65535.0
            w = T.blend_at(a["times"] if len(rw) > 1 else np.zeros(1), rw, t)
            p = K.ride(p, w, M, self.moves(spec, ts, t, on))
        return put(G @ M, p), None

    def mesh(self, ob) -> np.ndarray:
        """All points of its mesh in its own metres (every material's piece, not only the first)."""
        nd, off, scale = self.doc["nodes"][self.nodes[ob.name]], np.zeros(3), 1.0
        if "mesh" not in nd:                        # (the child that turns 16-bit points into metres)
            nd = self.doc["nodes"][nd["children"][0]]
            off, scale = np.asarray(nd.get("translation", [0, 0, 0]), float), float(nd.get("scale", [1.0])[0])
        return np.concatenate([core.accessor_array(self.doc, self.binary, p["attributes"]["POSITION"]).astype(np.float64)
                               for p in self.doc["meshes"][nd["mesh"]]["primitives"]]) * scale + off

    def shape(self, ob, ts, on=True) -> np.ndarray:
        """The points in the world of a chain drawn as one mesh."""
        M, spec = self.place(ob, 0.0), self.extras(ob).get("fr_ride")
        p = put(M, self.mesh(ob))
        if spec is not None:
            G = len(spec["rg"])
            w = K.along(p, np.array(spec["line"]).reshape(-1, 3), np.array(spec["lw"]).reshape(-1, G))
            p = K.ride(p, w, E4, self.moves(spec, ts, spec["t"], on))
        return put(self.ship(ob, ts, on), p)

    def rigid(self, ob, ts, t, on=True) -> np.ndarray:
        """The place of a part that moves as one piece."""
        M, ride = self.place(ob, t), self.extras(ob).get("fr_ride")
        if ride:
            D = self.moves(ride, ts, t, on)
            if "rw" in ride:
                rw = core.accessor_array(self.doc, self.binary, ride["rw"]).reshape(-1, len(ride["rg"])) / 65535.0
                w = T.blend_at(core.accessor_array(self.doc, self.binary, ride["times"]).reshape(-1), rw, t)
            else:
                w = np.array(ride["w"])
            M = ((1.0 - w.sum()) * E4 + np.einsum("g,gij->ij", w, D)) @ M
        return self.ship(ob, ts, on) @ M


def app_line(ob) -> np.ndarray:
    """The middle line of a drawn tube in the world, as Blender draws it now."""
    c = T.find_rings(MV.evaluated(ob))[0]
    return put(np.array(ob.matrix_world, np.float64), c)


def beside(line, q) -> np.ndarray:
    """How far each point of ``q`` lies from the line."""
    a, d = line[:-1], line[1:] - line[:-1]
    u = np.clip(((q[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0.0, 1.0)
    return np.linalg.norm(q[:, None] - a - u[..., None] * d, axis=2).min(1)


def wheel(ob, centre, axis, radius):
    return ("wheel", ob, np.asarray(centre, float), np.asarray(axis, float), float(radius))


def end(ob, at):
    return ("end", ob, at)


def spots(line, holds) -> list:
    """[(what holds it, the points of the app's line there, which end of the line it is or None)] now."""
    out = []
    for h in holds:
        if h[0] == "end":
            out.append((h[1], line[[0 if h[2] == 0 else -1]], 0 if h[2] == 0 else -1))
        elif h[0] == "bed":
            q = line[line[:, 2] < h[2] + 0.003]
            out.append((None, q, None)) if len(q) else None
        else:
            W = np.array(logic.world(h[1]), np.float64)
            c, a = put(W, h[2]), W[:3, :3] @ h[3]
            a = a / np.linalg.norm(a)
            d = line - c
            r = np.linalg.norm(d - (d @ a)[:, None] * a, axis=1)
            q = line[(np.abs(r - h[4]) < 0.01 * h[4] + 0.002) & (np.abs(d @ a) < max(h[4], 0.1))]
            out.append((h[1], q, None)) if len(q) else None
    return out


def cable_holds(sc, it, f, bed=False) -> list:
    """What a cable lies on at frame ``f``, read from its list: its wheels, its fixed ends, the seabed (``bed``)."""
    from fresing_render.blender import paths, paths_sea, surroundings
    out = [wheel(c.carrier, c.centre, c.axis, paths.radius_of(it, c)) for c in paths._wheels(it)
           if not 0 <= int(c.let_go_frame) <= f]
    bed = surroundings.waterline(sc) + paths_sea.bottom_z(sc, it) if bed else None
    for key, at in (("a", 0), ("b", -1)):
        ob = getattr(it, key + "_part")
        if getattr(it, key + "_kind") == "FIXED" and ob is not None and not getattr(it, key + "_free_end"):
            out.append(end(ob, at))
    return out + ([("bed", None, bed)] if bed is not None else [])


def seen(sc, page: Page, ob, holds, f, later=0.0, on=True, moving=True) -> float:
    """The largest error (m) on what holds the line at frame ``f``, the sea ``later`` seconds on."""
    frame(sc, f)
    line = app_line(ob)
    got = [(page.stands_for(c), q, k) for c, q, k in spots(line, holds)]
    got = [(c, q, k, None if c is None else np.linalg.inv(np.array(logic.world(c), np.float64))) for c, q, k in got]
    assert got, f"the app's line lies on nothing at frame {f}"
    fps = sc.render.fps / sc.render.fps_base
    t = (f - sc.frame_start) / fps if moving else 0.0
    ts = page.start + t + later
    centre, skin = page.line(ob, ts, t, on)
    worst = 0.0
    for c, q, k, inv in got:
        want = q if c is None else put(page.ship(c, ts, on) @ page.place(c, t) @ inv, q)
        if centre is not None:
            d = beside(centre, want) if k is None else np.linalg.norm(centre[[k]] - want, axis=1)     # (an end: its point)
        else:                                       # a still hose is its mesh: its skin lies one radius off its middle
            r = T.find_rings(MV.evaluated(ob))[2]
            d = np.abs(np.linalg.norm(want[:, None] - skin, axis=2).min(1) - r)
        if d.max() * 1000.0 > float(os.environ.get("RIDE_SAY", 1e9)):
            k = int(d.argmax())
            print(f"SAY {ob.name} f {f} later {later} on {on} vessel {bool(page.vessel)}: {d.max() * 1000:.1f} mm on "
                  f"{c.name if c is not None else 'the seabed'} (point {k} of {len(q)}, z {q[k][2]:.2f})")
        worst = max(worst, float(d.max()))
    return worst


def seen_rigid(sc, page: Page, pairs, f, later=0.0, on=True, moving=True) -> float:
    """The same for parts that move as one piece: ``pairs`` = [(part, what it sits on)]."""
    frame(sc, f)
    fps = sc.render.fps / sc.render.fps_base
    t = (f - sc.frame_start) / fps if moving else 0.0
    ts, worst = page.start + t + later, 0.0
    for ob, on_ob in pairs:
        on_ob = page.stands_for(on_ob)
        app = put(np.array(ob.matrix_world, np.float64), MV.evaluated(ob))
        own = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", own)
        M = page.ship(on_ob, ts, on) @ page.place(on_ob, t) @ np.linalg.inv(np.array(logic.world(on_ob), np.float64))
        worst = max(worst, float(np.linalg.norm(put(page.rigid(ob, ts, t, on), own.reshape(-1, 3)) - put(M, app), axis=1).max()))
    return worst


LATER = (0.0, 7.3, 31.7)                    # seconds the sea has gone on beyond the animation's own first loop


def table(sc, folder, error, frames, animation=True, still=None) -> dict:
    """{(page motion, project motion): largest error in mm} of ``error(page, frame, later, on)``."""
    VM.sync(sc)
    out = {}
    for project in (True, False):
        still(project) if still is not None else None
        if not project and still is None:
            continue
        for vessel in (True, False) if project else (False,):
            frame(sc, sc.frame_start if animation else frames[0])
            page = Page(sc, folder, vessel, animation, f"p{project:d}{vessel:d}")
            got = [error(page, f, 0.0 if not page.vessel else x, True) for f in frames for x in (LATER if vessel else (0.0,))]
            out["on" if vessel else "off", "on" if project else "off"] = round(max(got) * 1000.0, 2)
            if vessel:                      # the visitor switches it off on the page itself
                assert page.vessel, "the page has no vessel motion"
                out["switched off", "on"] = round(max(error(page, f, x, False) for f in frames for x in LATER[:2]) * 1000.0, 2)
            out.setdefault("pages", []).append(page)
    return out
