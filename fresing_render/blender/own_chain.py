"""The CAD pose of the chains an edit touches, for the callers outside joints.py (task 0488a).

Task 0488 gave ``joints.cad_pose(scene, objs=…)``: when the parent chains of the given objects already stand in their
CAD pose (every joint on them at 0 and leading itself, no free move, no mechanism link, no cylinder, no keys …), nothing
is changed or updated – the old whole-model pose cost ~3 s at 25k parts and ~12 s at 100k. This file lets cylinders,
mechanisms, Place, copies and the crane set-up take the same path:

- ``cad_pose(scene, objs)`` – ``objs`` must name EVERY object whose place the caller reads or changes (parts, not only
  the sub-assemblies above them: a joint below a sub-assembly is not on the sub-assembly's chain). ``None`` = the
  whole model, the old way. In a chain pose the parts on the chains that the app disabled in viewports take part in
  the scene's updates for the moment (``logic.awake`` on the chain only), so ``matrix_world`` and evaluated meshes read
  inside are right – as the whole pose gives them.
- ``ensure_bases(scene)`` – ``build.ensure_bases`` once per project (``joints.BASES_OK``), not at every call.
"""
from __future__ import annotations

import contextlib

from . import build, joints, logic


def ensure_bases(scene) -> None:
    """Every model object has its CAD matrices (a pass over every object, once per project – 0488's open point 3)."""
    if not scene.get(joints.BASES_OK):
        build.ensure_bases(scene)
        scene[joints.BASES_OK] = True


def parts_below(objs, tree=None) -> list:
    """``objs`` and every object below them in the CAD tree (one kept part tree, no walk of the scene)."""
    tree = tree or logic.cached_tree()
    out, seen = [], set()
    for ob in objs:
        if ob is None or ob.name in seen:
            continue
        seen.add(ob.name)
        out.append(ob)
        for d in tree.descendants(ob):
            if d.name not in seen:
                seen.add(d.name)
                out.append(d)
    return out


@contextlib.contextmanager
def cad_pose(scene, objs):
    """``joints.cad_pose`` of the chains of ``objs`` (None: the whole model). Yields True in a chain pose."""
    if objs is None:
        with joints.cad_pose(scene):
            yield False
        return
    objs = [ob for ob in objs if ob is not None]
    with joints.cad_pose(scene, objs=objs):
        if not joints.chained():
            yield False
            return
        pool = list(joints.chain_objects(objs).values())
        with logic.awake(scene, objs=pool):
            yield True
