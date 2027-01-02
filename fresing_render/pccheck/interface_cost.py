"""1054c. Counts that a background PC check and a real window can both take."""
from types import SimpleNamespace


def counts(scene, metric):
    """Run the turn on stand-in regions. No input, selection or change to a user's view."""
    from ..blender import handlers, ops_setup, panel_cache, panels, view_nav, web3d

    requests = []

    def region(kind):
        return SimpleNamespace(type=kind, tag_redraw=lambda: requests.append(kind))

    area = SimpleNamespace(regions=[region(k) for k in ("WINDOW", "HEADER", "TOOLS", "UI")],
                           tag_redraw=lambda: requests.append("ALL"))
    view = SimpleNamespace(is_orthographic_side_view=False)
    turn = SimpleNamespace(_area=area, _rv3d=view, _moved=True, _trackball=False, _rot=(1, 0, 0, 0),
                           _rot0=(1, 0, 0, 0), _loc0=(0, 0, 0), _pivot=(0, 0, 0), _prev=(1, 1),
                           _sens=0.1, _reverse=1)
    view_nav.FRESING_OT_view_turn._apply(turn, None, (2, 1))
    metric("turn, view redraws", requests.count("WINDOW"))
    metric("turn, other redraws", len(requests) - requests.count("WINDOW"))
    metric("window split, initial wait", 1000 * ops_setup.SPLIT_WAIT, "ms")

    class Changes:
        read = 0

        def __iter__(self):
            u = SimpleNamespace(is_updated_transform=False, is_updated_geometry=False, is_updated_shading=False)
            for _ in range(25000):
                self.read += 1
                yield u

    dg = SimpleNamespace(updates=Changes(), id_type_updated=lambda kind: kind == "SCENE")
    handlers._only_selection(dg)
    metric("selection check, entries read", dg.updates.read)
    dg.id_type_updated = lambda kind: kind == "OBJECT"
    dg.updates.read = 0
    web3d._only_selection(dg)
    metric("move, Web 3D entries read", dg.updates.read)

    @panels._plain_draw
    def tab(_self, context):
        for _ in range(5):
            panel_cache.state_key(context.scene)

    before = panel_cache.STATS["counted"]
    for _ in range(2):
        tab(None, SimpleNamespace(scene=scene, region=True))
    metric("ten tab questions, object counts", panel_cache.STATS["counted"] - before)


def change(update, metric):
    """Time one selection update. Leave the handler lists and any running profiler alone."""
    import cProfile
    import sys

    import bpy
    if sys.getprofile() is not None:
        update()
        return
    names = {fn.__code__: fn.__module__.split(".")[-1] + "." + fn.__name__
             for group in (bpy.app.handlers.depsgraph_update_pre, bpy.app.handlers.depsgraph_update_post)
             for fn in group if "fresing_render" in getattr(fn, "__module__", "") and hasattr(fn, "__code__")}
    profile = cProfile.Profile()
    profile.runcall(update)
    rows = [r for r in profile.getstats() if r.code in names]
    metric("selection, handler calls", sum(r.callcount for r in rows))
    metric("selection, handlers over 0.2 ms per call", sum(r.totaltime > .0002 * r.callcount for r in rows))
    for row in sorted(rows, key=lambda r: -r.totaltime):
        name = "selection, " + names[row.code]
        metric(name + " calls", row.callcount)
        metric(name + " mean", 1000 * row.totaltime / row.callcount, "ms")
    if rows:
        slow = max(rows, key=lambda r: r.totaltime)
        metric("selection, slowest handler", names[slow.code])
        metric("selection, slowest handler total", 1000 * slow.totaltime, "ms")
