"""Buildings outdoors in the scene (prep 0630 – PROTOTYPE on ``prep/0630-buildings-outdoors``, never merged; design
``tasks/0630_prep/DESIGN.md``). Hooks itself into ``maker_workshop.AFTER``: after every workshop build / rebuild

1. every workshop object stands at its building's level (``workshop_site.part_levels``; the build moves the level
   into the core, so this step goes away),
2. the aprons and concrete / asphalt yards are meshes of their own in the workshop's collection (tag ``SITE_TAG`` –
   not ``maker_workshop.TAG``, whose build would take them away as "gone parts"), rewritten in place,
3. the terrain (if the scene has one) gets the buildings' and yards' stamps (``workshop_site.sync``) and writes only
   its dirty tiles (``maker_terrain.update``).
"""

from __future__ import annotations

import time

import bpy

from ..core import workshop as W
from ..core import workshop_site as S

SITE_TAG = "fr_ws_site"
TIMES: dict = {}


def _mw():
    from . import maker_workshop
    return maker_workshop


def _site_objects(coll) -> dict:
    return {ob[SITE_TAG]: ob for ob in coll.objects if SITE_TAG in ob}


def after(scene, ws: W.Workshop, names) -> None:
    t0 = time.perf_counter()
    MW = _mw()
    coll = MW.collection(scene)
    lv = S.part_levels(ws, list(MW.objects(scene)))
    for name, ob in MW.objects(scene).items():
        z = lv.get(name, 0.0)
        if abs(ob.location.z - z) > 1e-9:
            ob.location.z = z
    t1 = time.perf_counter()
    parts = S.site_parts(ws)
    have = _site_objects(coll)
    for name in set(have) - set(parts):
        me = have[name].data
        bpy.data.objects.remove(have[name])
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    for name, part in parts.items():
        ob = have.get(name)
        if ob is None:
            me = bpy.data.meshes.new(MW.PREFIX + name)
            MW.write_mesh(me, part)
            ob = bpy.data.objects.new(MW.PREFIX + name, me)
            ob[SITE_TAG] = name
            coll.objects.link(ob)
        else:
            MW.write_mesh(ob.data, part)
    t2 = time.perf_counter()
    from . import maker_terrain
    t = maker_terrain.current(scene)
    done = {}
    tiles = 0
    if t is not None:
        done = S.sync(t, ws)
        tiles = maker_terrain.update(scene)
    TIMES.clear()
    TIMES.update(levels=t1 - t0, site_parts=t2 - t1, terrain=time.perf_counter() - t2, tiles=tiles,
                 site=len(parts), **{k: len(v) for k, v in done.items()})


def register():
    MW = _mw()
    if after not in MW.AFTER:
        MW.AFTER.append(after)


def unregister():
    MW = _mw()
    if after in MW.AFTER:
        MW.AFTER.remove(after)
