"""The shape of any work of a railway (task 0904g): which module makes which kind. No Blender."""

from __future__ import annotations

from . import rail_works as RW
from .rail_work_mesh import Mesh

VERSION = 2


def build(s: RW.Site, ground, things=()) -> Mesh:
    if s.kind.group == "bridge" or s.kind.id == "tunnel":
        from . import rail_bridge_shapes, rail_tunnel_shapes, rail_works_things
        m = rail_bridge_shapes.build(s, ground, things) if s.kind.group == "bridge" else rail_tunnel_shapes.build(s, ground)
        rail_works_things.put(m, s, ground, things)
        return m
    if s.kind.group in ("tunnel", "bank"):
        from . import rail_tunnel_shapes as M
        return M.build(s, ground)
    from . import rail_hall_shapes as M
    return M.build(s, ground)
