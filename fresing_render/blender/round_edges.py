"""Edges that catch the light (task 0855b): the shading of every part's edges rounded in Final and Best pictures.

Cycles' Bevel node in front of the normal of the app's own part looks; no geometry changes. The nodes are **only there
while such a picture is made**: ``render.apply_quality`` calls ``for_quality`` (in for Final / Best with the project's
tick on, out for everything else) and ``off`` takes them out when the picture is done. So the project, the web page's
bakes, the worn looks and an older project never see them, and Live preview keeps its speed. No datablock is made: an
undo during a render finds nothing that could be missing.

* ``put(mat)`` / ``take(mat)`` – one material; the nodes carry ``TAG``, the material ``MARK``.
* ``ON`` – a picture with them is being made: a look built meanwhile (a milled part's cut faces) gets them too
  (``materials.build_nodes``).

Left out: glass and clear plastic (a line there would bend what lies behind it), things that shine by themselves,
cables and hoses (nothing to round), and materials the user made in Blender."""

from __future__ import annotations

import bpy

from ..core import finishes as fin_core
from ..core import materials_lib
from ..core import round_edges as core

TAG = "fr_edge"                   # on a node: it is one of ours ("out" = its result feeds the look)
SOURCE = "fr_edge_src"            # on an "out" node: the input that holds what the look had there, or -1
MARK = "fr_edges_in"              # on a material: the nodes are in it now (taken off again after the picture)
NOT_OURS = ("blender_material",)
ON = [False]


def fits(mat) -> bool:
    """One of the app's part looks (or a mesh file's own) that has edges to round."""
    if mat is None or mat.library is not None or mat.node_tree is None:
        return False
    mid = str(mat.get("fr_material", ""))
    if mid == "file":
        return True
    if not mid or mid in NOT_OURS or "fr_look_version" not in mat:
        return False
    spec = materials_lib.MATERIALS.get(mid)
    return spec is not None and not any(spec.get(k) for k in ("transmission", "emission", "cable"))


def _radius(b):
    """The nodes of ``core.round_edges.radius``."""
    from . import materials as M
    x, y = -1500, 2300
    cam = b.node("ShaderNodeCameraData", x, y)
    ang = b.node("ShaderNodeAttribute", x, y - 200)
    ang.attribute_type, ang.attribute_name = "VIEW_LAYER", fin_core.PIXEL_PROP
    r = b.math("MULTIPLY", b.math("MULTIPLY", cam.outputs["View Distance"], ang.outputs["Fac"], x=x + 180, y=y),
               core.PIXELS, x=x + 360, y=y)
    r = b.math("MAXIMUM", r, core.MIN_RADIUS, x=x + 540, y=y)
    size = b.node("ShaderNodeSeparateXYZ", x + 360, y - 400)
    b.put(size.inputs[0], b.vmath("SUBTRACT", b.attr(M.AX_HI), b.attr(M.AX_LO), x=x + 180, y=y - 400))
    sx, sy, sz = size.outputs
    long = b.math("MAXIMUM", b.math("MAXIMUM", sx, sy, x=x + 540, y=y - 350), sz, x=x + 720, y=y - 350)
    thin = b.math("MINIMUM", b.math("MINIMUM", sx, sy, x=x + 540, y=y - 550), sz, x=x + 720, y=y - 550)
    most = b.math("MINIMUM", b.math("MULTIPLY", long, core.SHARE_LONG, x=x + 900, y=y - 350),
                  b.math("MULTIPLY", thin, core.SHARE_THIN, x=x + 900, y=y - 550), x=x + 1080, y=y - 450)
    # a mesh that does not know its box (drawn by nodes): no limit
    free = b.math("MULTIPLY", b.math("LESS_THAN", long, 1e-9, x=x + 900, y=y - 700), 1e6, x=x + 1080, y=y - 700)
    r = b.math("MINIMUM", r, b.math("ADD", most, free, x=x + 1260, y=y - 450), x=x + 1440, y=y)
    # only where the picture sees the surface (straight on, in a mirror, through clear glass): a radius of nothing
    # costs no rays, and nobody sees an edge in the light a wall sends on
    lp = b.node("ShaderNodeLightPath", x + 1080, y + 350)
    seen = b.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Singular Ray"], x=x + 1260, y=y + 300)
    return b.math("MULTIPLY", r, seen, x=x + 1620, y=y)


def put(mat) -> bool:
    """The nodes into one look (once). True when they went in."""
    if not fits(mat) or mat.get(MARK):
        return False
    nt = mat.node_tree
    bsdfs = [n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
    if not bsdfs:
        return False
    from .materials import _Nodes
    before = {n.name for n in nt.nodes}
    b = _Nodes(nt)
    bev = b.node("ShaderNodeBevel", 300, 2300)
    bev.samples = core.SAMPLES
    b.put(bev.inputs["Radius"], _radius(b))
    bev[SOURCE] = -1
    outs = {None: bev}
    lean = []

    def rounded(src):
        """The look's own normal ``src`` (marks, orange peel …), leaning as the rounded edge does."""
        key = None if src is None else (src.node.name, src.identifier)
        if key not in outs:
            if not lean:
                geo = b.node("ShaderNodeNewGeometry", 300, 2100)
                lean.append(b.vmath("SUBTRACT", bev.outputs["Normal"], geo.outputs["Normal"], x=480, y=2200))
            add = b.node("ShaderNodeVectorMath", 660, 2200 - 150 * len(outs))
            b.put(add.inputs[0], src)
            b.put(add.inputs[1], lean[0])
            outs[key] = add
        return outs[key]

    for bsdf in bsdfs:
        names = ["Normal"]
        coat = bsdf.inputs["Coat Weight"]
        if coat.is_linked or coat.default_value > 0.0:
            names.append("Coat Normal")
        for name in names:
            sock = bsdf.inputs[name]
            nt.links.new(rounded(sock.links[0].from_socket if sock.is_linked else None).outputs[0], sock)
    for n in nt.nodes:
        if n.name not in before:
            n[TAG] = "in"
    for key, n in outs.items():
        n[TAG], n[SOURCE] = "out", -1 if key is None else 0
    mat[MARK] = 1
    return True


def take(mat) -> bool:
    """The nodes out again: the look exactly as it was."""
    if mat is None or MARK not in mat:
        return False
    if mat.library is not None:
        return False
    del mat[MARK]
    nt = mat.node_tree
    ours = [n for n in nt.nodes if n.get(TAG)] if nt is not None else []
    for n in ours:
        if n.get(TAG) != "out":
            continue
        k = int(n.get(SOURCE, -1))
        src = n.inputs[k].links[0].from_socket if k >= 0 and n.inputs[k].is_linked else None
        for link in list(n.outputs[0].links):
            to = link.to_socket
            if to.node.get(TAG):
                continue
            nt.links.remove(link)
            if src is not None:
                nt.links.new(src, to)
    for n in ours:
        nt.nodes.remove(n)
    return True


def for_quality(scene, quality: str) -> int:
    """Before a picture: in or out, by the project's tick and the quality. Returns how many looks have them."""
    s = getattr(scene, "fresing", None)
    ON[0] = core.wanted(getattr(s, "round_edges", False), quality)
    if not ON[0]:
        off()
        return 0
    from . import cameras
    cameras.update_pixel_angle(scene)
    for mat in bpy.data.materials:
        put(mat)
    return sum(1 for m in bpy.data.materials if m.get(MARK))


def off() -> None:
    """The picture is done (or another quality comes): every look as it was."""
    ON[0] = False
    for mat in bpy.data.materials:
        if MARK in mat:
            take(mat)


# ---------------------------------------------------------------------------
# a new project has the tick, an older one keeps its pictures
# ---------------------------------------------------------------------------

@bpy.app.handlers.persistent
def new_project(_filepath=None, *_args) -> int:
    """A new project starts with rounded edges; one that was saved before, and what the app makes in the background, has
    no such setting and stays as it was (as ``anim_bars.new_project``). A project saved in the middle of a render has
    the nodes in it: out. Returns how many scenes it set."""
    off()
    if bpy.data.filepath or _in_background():
        return 0
    n = 0
    for sc in bpy.data.scenes:
        s = getattr(sc, "fresing", None)
        if s is None or sc.library is not None or sc.get("fr_format") is not None or s.is_property_set("round_edges"):
            continue
        s.round_edges = True
        n += 1
    return n


def _in_background() -> bool:      # (a test sets the app's window case with monkeypatch)
    return bool(bpy.app.background)


def _after_start() -> None:
    new_project()


def register() -> None:
    if new_project not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(new_project)
    if not bpy.app.background and not bpy.app.timers.is_registered(_after_start):
        bpy.app.timers.register(_after_start, first_interval=0.1)


def unregister() -> None:
    if new_project in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(new_project)
    if bpy.app.timers.is_registered(_after_start):
        bpy.app.timers.unregister(_after_start)
