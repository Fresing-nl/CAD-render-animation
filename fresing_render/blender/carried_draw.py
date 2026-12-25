"""What parts carry, drawn (task 0898b): small float pictures that one node tree reads, as the live ground's tiles
(``soil_draw.py`` says why: 2 – 3 ms beside 11,500 parts, a mesh written anew 80 – 100).

Every object is a **sheet**: a grid as large as its picture, whose pixels are (x, y, z, what): 0 = no point, 100 + depth = the
edge, 200 + depth = material. In the collection "FR live ground", tagged by a text:

- ``load:<row>``   what lies in one container, in the axes of the part that carries it (a Copy Transforms constraint: it moves
                   with the part also between two pictures and before the next one is worked out)
- ``air:<kind>``   what runs out: a closed ribbon per stream; ``bits:<kind>`` = the loose pieces that fall with it
- ``heap:<kind>:<x>,<y>``   heaps on a floor (4 x 4 tiles of 40 cells); on the live ground its own tiles draw them

Never saved (``soil_draw.blank`` before a save, ``settle`` when nothing moves: they carry the same tag)."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import carried as K
from ..core import soil as C
from . import carried_look as L
from . import live_made
from . import soil_draw as D

MOD = "FR carried"
FOLLOW = "FR carried"
VERSION = 2
ROUND, LONG = 13, 400               # points round a stream's ribbon; rows for all streams of a kind together
BITS = 64                           # 64 x 64 pieces of a kind in the air
BLOCK = 4                           # tiles along a heap sheet's side
DRUM_IN = 0.09                      # m a drum's sheet stays off its shell
FALL = 3.0                          # the pattern of a stream: so many m of it a second


# ---------------------------------------------------------------------------------------------------- the node trees

def _group(name: str, sockets, build):
    g = next((g for g in bpy.data.node_groups if g.get(D.TAG) == f"{name} {VERSION}" and g.library is None), None)
    if g is None:
        g = live_made.made("node_groups", bpy.data.node_groups.new(name, "GeometryNodeTree"))
        g[D.TAG] = f"{name} {VERSION}"
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for label, kind in sockets:
            g.interface.new_socket(label, in_out="INPUT", socket_type="NodeSocket" + kind)
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        build(D.GL.Nodes(g))
    return g


def _store(b, geo, name, value, kind="FLOAT", domain="POINT"):
    s = b.new("GeometryNodeStoreNamedAttribute")
    s.data_type, s.domain = kind, domain
    s.inputs["Name"].default_value = name
    b.links.new(geo, s.inputs["Geometry"])
    b.put(s.inputs["Value"], value)
    return s.outputs[0]


def _random(b, kind, lo, hi, who, seed):
    r = b.new("FunctionNodeRandomValue")
    r.data_type = kind
    b.put(r.inputs["Min"], lo)
    b.put(r.inputs["Max"], hi)
    b.put(r.inputs["ID"], who)
    r.inputs["Seed"].default_value = seed
    return r.outputs[0]


def _read(b, gi):
    """A grid with a point per pixel of the picture, every point where its pixel says: (geometry, what)."""
    info = b.new("GeometryNodeImageInfo")
    b.links.new(gi.outputs["Picture"], info.inputs["Image"])
    w, h = info.outputs["Width"], info.outputs["Height"]
    grid = b.new("GeometryNodeMeshGrid")
    b.links.new(w, grid.inputs["Vertices X"])
    b.links.new(h, grid.inputs["Vertices Y"])
    i = b.new("GeometryNodeInputIndex").outputs[0]
    col = b.math("FLOOR", b.math("DIVIDE", b.math("ADD", i, 0.25), h))
    row = b.math("SUBTRACT", i, b.math("MULTIPLY", col, h))
    at = D._xyz(b, b.math("DIVIDE", b.math("ADD", col, 0.5), w), b.math("DIVIDE", b.math("ADD", row, 0.5), h), 0.0)
    pic = D._picture(b, gi.outputs["Picture"], at)
    rgb = b.new("FunctionNodeSeparateColor")
    b.links.new(pic.outputs["Color"], rgb.inputs[0])
    geo = _store(b, grid.outputs[0], "fr_what", b.math("ADD", pic.outputs["Alpha"], D._own_size(b)))
    geo = _store(b, geo, "fr_id", i, "INT")
    put = b.new("GeometryNodeSetPosition")
    b.links.new(geo, put.inputs["Geometry"])
    b.put(put.inputs["Position"], D._xyz(b, rgb.outputs[0], rgb.outputs[1], rgb.outputs[2]))
    gone = b.new("GeometryNodeDeleteGeometry")
    b.links.new(put.outputs[0], gone.inputs["Geometry"])
    b.put(gone.inputs["Selection"], b.math("LESS_THAN", D._named(b, "fr_what"), 50.0))
    return gone.outputs[0]


def _pieces(b, gi, geo, share, size, lift):
    """Lumps on the points of ``geo``: which one, how turned and how large goes by the point's own number."""
    who = D._named(b, "fr_id", "INT")
    take = b.new("GeometryNodeCollectionInfo")
    b.links.new(gi.outputs["Lumps"], take.inputs["Collection"])
    take.inputs["Separate Children"].default_value = True
    take.inputs["Reset Children"].default_value = True
    on = b.new("GeometryNodeInstanceOnPoints")
    b.links.new(geo, on.inputs["Points"])
    b.put(on.inputs["Selection"], b.math("LESS_THAN", _random(b, "FLOAT", 0.0, 1.0, who, 1), share))
    b.links.new(take.outputs[0], on.inputs["Instance"])
    on.inputs["Pick Instance"].default_value = True
    b.put(on.inputs["Instance Index"], _random(b, "INT", 0, 3, who, 2))
    b.put(on.inputs["Rotation"], _random(b, "FLOAT_VECTOR", (0.0, 0.0, 0.0), (6.283, 6.283, 6.283), who, 3))
    much = b.math("MULTIPLY", size, _random(b, "FLOAT", 0.55, 1.35, who, 4))
    b.put(on.inputs["Scale"], much)
    out = on.outputs[0]
    if lift:                                                          # not in rows, and half sunk in
        move = b.new("GeometryNodeTranslateInstances")
        b.links.new(out, move.inputs["Instances"])
        r = _random(b, "FLOAT_VECTOR", (-0.5, -0.5, -0.35), (0.5, 0.5, 0.12), who, 5)
        b.put(move.inputs["Translation"], b.vec("SCALE", r, scale=size))
        move.inputs["Local Space"].default_value = False
        out = move.outputs[0]
    return out


def _dress(b, gi, geos):
    join = b.new("GeometryNodeJoinGeometry")
    for g in geos:
        b.links.new(g, join.inputs[0])
    m = b.new("GeometryNodeSetMaterial")
    b.links.new(join.outputs[0], m.inputs["Geometry"])
    b.links.new(gi.outputs["Material"], m.inputs["Material"])
    b.links.new(m.outputs[0], b.new("NodeGroupOutput").inputs[0])


def _sheet_nodes(b) -> None:
    gi = b.new("NodeGroupInput", -900)
    geo = _read(b, gi)
    what = D._named(b, "fr_what")
    full = b.math("GREATER_THAN", what, 150.0)
    geo = _store(b, geo, "fr_full", full)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    deep = b.math("SUBTRACT", what, b.math("MULTIPLY_ADD", full, 100.0, 100.0))
    geo = _store(b, geo, "fr_deep", b.mix("FLOAT", gi.outputs["Stream"], deep, 0.05))
    p = b.new("ShaderNodeSeparateXYZ")
    b.links.new(pos, p.inputs[0])
    flow = D._xyz(b, p.outputs[0], p.outputs[1], b.math("MULTIPLY", deep, FALL))
    geo = _store(b, geo, "fr_tex", b.mix("VECTOR", gi.outputs["Stream"], pos, flow), "FLOAT_VECTOR")
    geo = _store(b, geo, "fr_lump", 0.0)
    gone = b.new("GeometryNodeDeleteGeometry")                           # a face of four edge points: nothing is there
    gone.domain = "FACE"
    b.links.new(geo, gone.inputs["Geometry"])
    b.put(gone.inputs["Selection"], b.math("LESS_THAN", D._named(b, "fr_full"), 0.1))
    base = gone.outputs[0]
    # its surface is never quite even; at the walls it stays where it is
    fine = b.new("GeometryNodeSubdivideMesh")
    b.links.new(base, fine.inputs[0])
    fine.inputs["Level"].default_value = 1
    n = b.new("ShaderNodeTexNoise")
    b.links.new(D._named(b, "fr_tex", "FLOAT_VECTOR"), n.inputs["Vector"])
    b.put(n.inputs["Scale"], gi.outputs["Waves"])
    n.inputs["Detail"].default_value = 2.0
    way = b.new("GeometryNodeInputNormal").outputs[0]
    far = b.math("MULTIPLY", b.math("MULTIPLY_ADD", n.outputs[0], 2.0, -1.0), gi.outputs["Uneven"])
    far = b.math("MULTIPLY", far, b.math("MULTIPLY_ADD", D._named(b, "fr_full"), 2.0, -1.0, clamp=True))
    put = b.new("GeometryNodeSetPosition")
    b.links.new(fine.outputs[0], put.inputs["Geometry"])
    b.put(put.inputs["Offset"], b.vec("SCALE", way, scale=far))
    soft = b.new("GeometryNodeSetShadeSmooth")
    b.links.new(put.outputs[0], soft.inputs[0])
    soft_ = b.new("GeometryNodeBlurAttribute")                            # none through a wall: smaller near it, none at it
    soft_.data_type = "FLOAT"
    b.links.new(D._named(b, "fr_full"), soft_.inputs["Value"])
    soft_.inputs["Iterations"].default_value = 4
    in_ = b.math("MULTIPLY_ADD", soft_.outputs[0], 3.0, -2.0, clamp=True)
    thick = b.math("DIVIDE", D._named(b, "fr_deep"), b.math("ADD", gi.outputs["Size"], 0.001))       # (nor through its floor)
    in_ = b.math("MULTIPLY", in_, b.math("GREATER_THAN", thick, 0.8))
    geo = _store(b, base, "fr_in", in_)
    share = b.math("MULTIPLY", gi.outputs["Share"], b.math("GREATER_THAN", D._named(b, "fr_in"), 0.15))
    bits = _pieces(b, gi, geo, share, b.math("MULTIPLY", gi.outputs["Size"], D._named(b, "fr_in")), True)
    bits = _store(b, bits, "fr_lump", 1.0, domain="INSTANCE")
    _dress(b, gi, (soft.outputs[0], bits))


def _bits_nodes(b) -> None:
    gi = b.new("NodeGroupInput", -900)
    geo = _read(b, gi)
    much = b.math("SUBTRACT", D._named(b, "fr_what"), 200.0)
    bits = _pieces(b, gi, geo, 2.0, b.math("MULTIPLY", gi.outputs["Size"], much), False)
    bits = _store(b, bits, "fr_lump", 1.0, domain="INSTANCE")
    _dress(b, gi, (bits,))


def sheet_group():
    return _group("FR carried sheet", (("Picture", "Image"), ("Material", "Material"), ("Lumps", "Collection"), ("Stream", "Float"),
                                       ("Uneven", "Float"), ("Waves", "Float"), ("Share", "Float"), ("Size", "Float")), _sheet_nodes)


def bits_group():
    return _group("FR carried bits", (("Picture", "Image"), ("Material", "Material"), ("Lumps", "Collection"), ("Size", "Float")),
                  _bits_nodes)


# ---------------------------------------------------------------------------------------------------- the objects

class Sheets:
    """The objects that draw a ``carried.Hold`` in its scene; ``draw`` writes what changed."""

    def __init__(self, scene, hold):
        self.scene, self.hold = scene, hold
        self.coll = D.home(scene)
        self.obs: dict = {}                # tag -> (object, its picture)
        self.was: dict = {}                # tag -> what was drawn last
        self.kind_of: dict = {}
        self.short = False
        for ob in list(self.coll.objects):
            tag = ob.get(D.TAG)
            if isinstance(tag, str) and tag.partition(":")[0] in ("load", "air", "bits", "heap"):
                m = ob.modifiers.get(MOD)
                ids = D._ids(m.node_group) if m is not None and m.node_group is not None else {}
                im = D.own(getattr(m.properties.inputs, ids["Picture"]).value) if "Picture" in ids else None
                if im is not None and tag not in self.obs:
                    self.obs[tag] = (ob, im)
        want = {f"load:{b.row}" for b in hold.bodies}
        for tag, (ob, im) in list(self.obs.items()):
            D.wipe(im)
            self.nudge(ob)
            if tag.startswith("load:") and tag not in want:              # (its row is gone: ``tidy`` takes it at the next button)
                del self.obs[tag]
        for b in hold.bodies:
            n = max(b.shape.grid.n) + 2
            ob, im = self.sheet(f"load:{b.row}", b.kind_name, (n, n))
            con = ob.constraints.get(FOLLOW) or ob.constraints.new("COPY_TRANSFORMS")
            con.name = FOLLOW
            if con.target != b.mover.top:
                con.target = b.mover.top
        for kind in self.kinds():
            self.sheet(f"air:{kind}", kind, (LONG, ROUND))
            self.sheet(f"bits:{kind}", kind, (BITS, BITS))

    def kinds(self) -> list:
        """Every material there can be: what lies in the parts, what the steps bring, the soil a bucket digs."""
        from . import soil
        out = [b.kind_name for b in self.hold.bodies] + [s.kind for _n, s in self.hold.sources]
        if any(b.tool is not None for b in self.hold.bodies):
            out.append(soil.KINDS[soil.settings(self.scene).kind])
        return list(dict.fromkeys(out))

    def alive(self) -> bool:
        try:
            return self.coll.name is not None and all(ob.name and im.name and ob.modifiers.get(MOD) is not None
                                                      for ob, im in self.obs.values())
        except ReferenceError:
            return False

    @staticmethod
    def nudge(ob) -> None:
        ob.scale.z = 1.0 if ob.scale.z != 1.0 else 1.0 + D.NUDGE

    def sheet(self, tag: str, kind: str, size) -> tuple:
        """The object of a tag, made when it is not there."""
        got = self.obs.get(tag)
        what = tag.partition(":")[0]
        if got is None:
            me = live_made.made("meshes", bpy.data.meshes.new(f"{D.COLL} {what}"))
            me[D.TAG] = "sheet"
            ob = live_made.made("objects", bpy.data.objects.new(f"{D.COLL} {what}", me))
            ob[D.TAG] = tag
            ob.hide_select = True
            m = ob.modifiers.new(MOD, "NODES")
            m.show_expanded = False
            im = D.picture(f".{D.COLL} {what}", size[1], size[0])
            got = self.obs[tag] = (ob, im)
            self.dress(tag, kind)
            self.coll.objects.link(ob)
            if what != "load":
                self.ride(ob)
        else:
            D.fit(got[1], size[1], size[0])
            self.dress(tag, kind)
            if what != "load":
                self.ride(got[0])
        return got

    def ride(self, ob) -> None:
        """What is in the air or on the seabed slides along with it when the ship sails by the bed moving under her."""
        from . import soil, surroundings
        if soil._ride(self.scene) is not None:
            surroundings.follow_seabed_motion(ob)

    def dress(self, tag: str, kind: str) -> None:
        """Its tree, material and lumps, when they are not those of this kind yet."""
        if self.kind_of.get(tag) == kind:
            return
        self.kind_of[tag] = kind
        ob, im = self.obs[tag]
        k, what = L.of(kind), tag.partition(":")[0]
        v = {"Picture": im, "Material": L.material(kind), "Lumps": L.lumps(k.form)}
        if what == "bits":
            D.give(ob.modifiers[MOD], bits_group(), {**v, "Size": k.bit})
            return
        air = what == "air"
        D.give(ob.modifiers[MOD], sheet_group(), {
            **v, "Stream": 1.0 if air else 0.0, "Uneven": min(k.uneven, 0.03) if air else k.uneven,
            "Waves": 6.0 if air else min(max(0.35 / max(k.uneven, 0.01), 3.0), 12.0),
            "Share": 0.0 if air else k.share, "Size": k.lump})

    def write(self, tag: str, data) -> None:
        ob, im = self.obs[tag]
        if data is None:
            if self.was.get(tag) is not None or tag not in self.was:
                D.wipe(im)
                self.nudge(ob)
            return
        im.pixels.foreach_set(data.ravel())
        self.nudge(ob)

    # ---- a picture
    def draw(self, sim, make: bool = True, again: bool = False) -> int:
        """What changed since the last picture. ``make`` False: nothing new may be made now."""
        world, n = sim.world, 0
        h = 0.5 * sim.f.cell
        self.short = False
        if again:
            self.was = {}
        for b, c, at in zip(self.hold.bodies, world.containers, self.places(sim)):
            tag = f"load:{b.row}"
            now = None if at is None else (c.M, c.loose, c.kind, c.side, c.coats.get(c.side),
                                           np.round(np.linalg.inv(at) @ c.place, 5).tobytes() if c.drum is not None and c.place is not None
                                           else None)
            was = self.was.get(tag, 0)
            if _same(was, now):
                continue
            data = None if now is None else self.load(b, c, at, self.obs[tag][1])
            if now is not None and make:
                self.dress(tag, c.kind.name)
            elif now is not None and self.kind_of.get(tag) != c.kind.name:
                self.dress(tag, c.kind.name)                           # (its trees and lumps are there: ``kinds``)
            self.write(tag, data)
            self.was[tag] = now
            n += 1
        n += self.fall(world, h, make)
        n += self.heaps(world, make)
        return n

    def places(self, sim) -> list:
        """Where every body's mover stands in the picture drawn."""
        got = sim.shown
        return [None] * len(self.hold.bodies) if got is None else got

    @staticmethod
    def load(b, c, at, im):
        """One container's picture, in the coordinates of the part that carries it."""
        w, h = im.size
        out = c.picture(h, w)
        if out is None:
            return None
        A = b.on if c.drum is None else np.linalg.inv(at) @ c.place
        there = out[..., 3] > 50
        q = out[..., :3].astype(np.float64)
        if c.drum is not None:                                          # its shell is thin and round, the columns are square
            r = np.hypot(q[..., 1], q[..., 2])
            q[..., 1:] *= np.maximum(1 - DRUM_IN / np.maximum(r, 1e-6), 0)[..., None]
        p = (q @ A[:3, :3].T + A[:3, 3]) / b.mover.size
        out[..., :3] = np.where(there[..., None], p, 0)
        return out

    def fall(self, world, h: float, make: bool) -> int:
        """What is in the air: ribbons and pieces per kind."""
        by: dict = {}
        for s in world.streams() if len(world.air) else ():
            by.setdefault(s.kind.name, []).append(s)
        n = 0
        for kind in {*by, *(t[4:] for t in self.obs if t.startswith("air:"))}:
            tags = (f"air:{kind}", f"bits:{kind}")
            if kind not in by:
                for tag in tags:
                    if self.was.get(tag, 0) is not None:
                        self.write(tag, None)
                        self.was[tag] = None
                        n += 1
                continue
            if tags[0] not in self.obs:
                if not make:
                    self.short = True
                    continue
                self.sheet(tags[0], kind, (LONG, ROUND))
                self.sheet(tags[1], kind, (BITS, BITS))
            self.write(tags[0], ribbons(by[kind], L.of(kind), h, world.t))
            self.write(tags[1], pieces(world, kind, L.of(kind), h))
            self.was[tags[0]] = self.was[tags[1]] = True
            n += 2
        return n

    def heaps(self, world, make: bool) -> int:
        n, seen = 0, set()
        for kind, g in world.heaps.items():
            f = g.f
            blocks: dict = {}
            for q in f.tiles:
                blocks.setdefault((q[0] // BLOCK, q[1] // BLOCK), []).append(q)
            for at, qs in blocks.items():
                tag = f"heap:{kind}:{at[0]},{at[1]}"
                seen.add(tag)
                now = tuple(f.tiles[q][0] for q in sorted(qs))
                if _same(self.was.get(tag, 0), now):
                    continue
                if tag not in self.obs:
                    if not make:
                        self.short = True
                        continue
                    self.sheet(tag, kind, _BLOCK_SIZE)
                self.write(tag, block(f, at))
                self.was[tag] = now
                n += 1
        for tag in self.obs:
            if tag.startswith("heap:") and tag not in seen and self.was.get(tag, 0) is not None:
                self.write(tag, None)
                self.was[tag] = None
                n += 1
        return n

    def room(self, state) -> None:
        """The heap sheets the last picture of a film needs (a heap only grows: the pictures before need no other)."""
        from . import carried
        for kind, kept in (state[carried.GROUND][1][2] if len(state) > carried.GROUND else {}).items():
            for q in kept[0]:
                tag = f"heap:{kind}:{q[0] // BLOCK},{q[1] // BLOCK}"
                if tag not in self.obs:
                    self.sheet(tag, kind, _BLOCK_SIZE)
                    self.was.setdefault(tag, None)


_BLOCK_SIZE = (BLOCK * C.TILE + 2, BLOCK * C.TILE + 2)        # one cell before it, one behind it: its edge is closed


def _same(a, b) -> bool:
    """The same arrays (none is ever changed in place) and equal numbers."""
    if a is None or b is None or a == 0 or b == 0 or len(a) != len(b):
        return a is None and b is None
    return all(p is q or (not isinstance(p, np.ndarray) and not isinstance(q, np.ndarray) and p == q) for p, q in zip(a, b))


def block(f, at) -> np.ndarray:
    """A piece of a heap: the middles of 4 x 4 tiles' cells with one more all round. The edge lies a hair under the floor."""
    n = _BLOCK_SIZE[0]
    i0, j0 = at[0] * BLOCK * C.TILE - 1, at[1] * BLOCK * C.TILE - 1
    S, _loose = f.read(i0 - 1, j0 - 1, n + 2, n + 2)
    U = f.read_undug(i0 - 1, j0 - 1, n + 2, n + 2)
    up = (S - U).astype(np.float64)
    full = up > 0.004
    ring = full.copy()
    for a, b in ((slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None))):
        ring[a] |= full[b]
    wide = ring.copy()
    for a, b in ((slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None))):
        wide[:, a] |= ring[:, b]
    s = (slice(1, -1), slice(1, -1))
    full, wide, up = full[s], wide[s], up[s]
    out = np.zeros((n, n, 4), np.float32)
    x, y = (i0 + np.arange(n)) * f.cell, (j0 + np.arange(n)) * f.cell
    out[..., 0], out[..., 1] = x[None], y[:, None]
    out[..., 2] = U[s].astype(np.float64) + f.z0 + np.where(full, up, -0.004)
    out[..., 3] = np.where(wide, 100.0 + 100.0 * full + np.clip(np.where(full, up, 0), 0, 99), 0)
    out[~wide] = 0
    return out


def _soft(a, n: int = 2):
    """A row's numbers with its neighbours', ends kept."""
    for _i in range(n):
        if len(a) > 2:
            a = np.concatenate([a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]])
    return a


def _across(st):
    """Which way each row is wide: a row that is nearly round says nothing, so its neighbours' say counts with their width."""
    T = _soft((st.across[:, :, None] * st.across[:, None] * (st.wide ** 2)[:, None, None]).reshape(-1, 9), 8)
    x = np.linalg.eigh(T.reshape(-1, 3, 3))[1][:, :, 2]
    turn = np.sign((x[1:] * x[:-1]).sum(1))
    return x * np.concatenate([[1.0], np.cumprod(np.where(turn == 0, 1.0, turn))])[:, None]


def ribbons(streams, look, h: float, now: float) -> np.ndarray:
    """All streams of a kind: a closed band round each, a row per picture it left in, an empty row between two. A stream that
    is nearly nothing is narrow, not thin: what is left of it are the loose pieces."""
    out = np.zeros((LONG, ROUND, 4), np.float32)
    turn = np.linspace(0, 2 * math.pi, ROUND)
    c, s = np.cos(turn), np.sin(turn)
    least = min(max(look.bit, 0.006), 0.02)
    k = 0
    for st in sorted(streams, key=lambda q: -float(q.much.sum())):
        born = st.born
        if len(born) < 2:
            continue
        gap = -np.diff(born)
        step = float(gap.min())
        thick = np.maximum(_soft(st.thick), 0)
        wide = _soft(np.minimum(st.wide, st.wide * thick / least), 4)
        thick, at, across = np.maximum(thick, least) / 2, st.at, _across(st)
        for q in np.split(np.arange(len(born)), np.flatnonzero(gap > 1.6 * step) + 1):
            if len(q) < 2 or wide[q].max() < 0.03 or k + len(q) + 3 > LONG:
                continue
            p, w, t, x, b = at[q], wide[q], thick[q], across[q], born[q]
            n = len(q)
            if now - b[0] < 1.5 * step:                                 # still running: on to the edge it comes over
                p, w, t, x, b = (np.concatenate([e, v]) for e, v in (
                    ((2 * p[:1] - p[1:2]), p), (w[:1], w), (t[:1], t), (x[:1], x), (b[:1] + step, b)))
            p, w, t, x, b = (np.concatenate([v, e]) for v, e in (        # and into what it falls on
                (p, 1.5 * p[-1:] - 0.5 * p[-2:-1]), (w, w[-1:] * 0.9), (t, t[-1:] * 0.6), (x, x[-1:]), (b, b[-1:] - step)))
            n = len(p)
            go = np.gradient(p, axis=0)
            go /= np.maximum(np.linalg.norm(go, axis=1), 1e-9)[:, None]
            side = np.cross(go, x)
            side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
            x = np.cross(side, go)
            out[k:k + n, :, :3] = p[:, None] + (c[None, :, None] * (w / 2)[:, None, None] * x[:, None]
                                                + s[None, :, None] * t[:, None, None] * side[:, None]) - (h, h, 0)
            out[k:k + n, :, 3] = (200.0 + np.mod(b, 60.0))[:, None]
            k += n + 1
    return out


def pieces(world, kind: str, look, h: float) -> np.ndarray:
    """The loose pieces that fall with it, and the drops where water lands. Which parcel has which pieces goes by the moment
    it left: always the same ones."""
    names = [q.name for q in world._names]
    a = world.air[world.air[:, K.KIND] == names.index(kind)] if kind in names else world.air[:0]
    out = np.zeros((BITS * BITS, 4), np.float32)
    if len(a):
        each = int(min(max(1, BITS * BITS // max(len(a), 1)), 6))
        a = a[-BITS * BITS // each:]
        n = len(a)
        i = np.floor(a[:, K.BORN] * 1000 + 0.5).astype(np.int64)
        j = np.arange(n) - np.maximum.accumulate(np.where(np.r_[True, i[1:] != i[:-1]], np.arange(n), 0))
        much = a[:, K.MUCH] * world._names[names.index(kind)].swell / (0.4 * look.bit ** 3)      # as many as there is material for
        much = much + C.noise(i, j, 39)
        for e in range(each):
            r = [C.noise(i, j * 8 + e, 40 + q).astype(np.float64) for q in range(4)]
            wide = np.maximum(a[:, K.WIDE], 0.08)
            old = np.maximum(world.t - a[:, K.BORN], 0)
            loose = 0.5 + 0.5 * np.minimum(old / 0.5, 1.0)               # it comes apart while it falls
            p = a[:, K.X:K.VX] + (np.stack(r[:3], 1) - 0.5) * (wide * loose * 0.95)[:, None]
            m = slice(e * n, (e + 1) * n)
            out[m, :3] = p - (h, h, 0)
            out[m, 3] = np.where(much > e + 1, 200.35 + r[3], 0)
    if world.wet and kind == "Water":
        w = np.concatenate(world.wet, 1)
        old = world.t - w[4]
        m = old < 0.35
        w, old = w[:, m][:, -400:], old[m][-400:]
        n = min(w.shape[1], BITS * BITS // 4)
        for e in range(2):
            i = np.floor(w[4, :n] * 1000).astype(np.int64)
            r = [C.noise(i + 7 * np.arange(n), np.full(n, e), 50 + q).astype(np.float64) - 0.5 for q in range(3)]
            up = (1.5 + r[2]) * old[:n] - 4.9 * old[:n] ** 2
            at = len(out) - (e + 1) * n
            out[at:at + n, 0], out[at:at + n, 1] = w[0, :n] - h + 3 * r[0] * old[:n], w[1, :n] - h + 3 * r[1] * old[:n]
            out[at:at + n, 2], out[at:at + n, 3] = w[2, :n] + np.maximum(up, 0), 200.5
    return out


def _mine(scene) -> list:
    c = D.home(scene, new=False)
    return [ob for ob in (c.objects if c is not None else ()) if isinstance(ob.get(D.TAG), str)
            and ob[D.TAG].partition(":")[0] in ("load", "air", "bits", "heap")]


def clear(scene) -> None:
    """The scene shows no material any more: its sheets are empty (a live update never takes an object out: ``live_made``)."""
    for ob in _mine(scene):
        m = ob.modifiers.get(MOD)
        ids = D._ids(m.node_group) if m is not None and m.node_group is not None else {}
        im = getattr(m.properties.inputs, ids["Picture"]).value if "Picture" in ids else None
        if im is not None and im.get(D.TAG):
            D.wipe(im)
            Sheets.nudge(ob)


def tidy(scene, uids) -> None:
    """From a button, with its undo step: the sheets of rows that are gone, or all when no row is left."""
    gone = [ob for ob in _mine(scene) if not uids or (ob[D.TAG].startswith("load:") and ob[D.TAG][5:] not in uids)]
    if gone:
        D._remove(gone)
