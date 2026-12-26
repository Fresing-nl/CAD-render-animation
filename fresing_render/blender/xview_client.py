"""An exploded view's slider in the Client view (task 0480g, the owner's pick P2 of study 0480) and the Exploded views
window under the Client view's lock (review 0551, 0480c #3).

* **The sliders.** The top bar's Lead motions drop-down (``ui_lead_motions.draw_menu``) lists the project's exploded
  views under the lead motions, one slider each (0–100 %) and ▶. A slider is one element of
  ``WindowManager.fresing_xv_client`` – a vector with ``get`` / ``set`` and nothing stored: moving it shows that view at
  that % (``xviews.slide`` / ``show`` with ``view=``: a realistic take-apart round by round, as its step plays it; above
  ``xviews.BIG`` objects a drawn stand-in, the real pieces once the slider stands still). It never writes a row, a
  field, which view is the active one or a key; a save keeps the CAD places (``xviews._save_pre``).
* **The lock goes on** (``lock.apply``): what the project's views say is noted (``SNAP``), the Exploded views window
  closes (from a timer of its own: closing a window in the same step as the workspace switch crashed Blender, CLAUDE.md
  section 8) and its fields refuse (``refuse`` puts a changed value back). **The lock goes off**: the model stands as it
  did when the lock went on – the view then shown at its %, else every piece back where it was.
"""

from __future__ import annotations

import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import FloatProperty, FloatVectorProperty, IntProperty

MAX = 32                     # sliders in the drop-down (a vector property has a fixed length); more: said in a line
SECONDS = 3.0                # ▶ plays a view from where it stands to 100 % (or back to 0 %) in this time
FPS = 24

SNAP: dict = {}              # {scene name: {"index": i, "views": [(name, kind, spread, target)], "shown": (view, share)
#                              or None, "moved": bool}} – taken when the lock goes on
_PLAY: dict = {"index": -1, "from": 0.0, "to": 0.0, "t0": 0.0, "scene": ""}
STATS: dict = {"slides": 0}


def _views(scene):
    return scene.fresing.exploded_views if scene is not None and hasattr(scene, "fresing") else []


# ---------------------------------------------------------------------------
# the lock: note, refuse, put back
# ---------------------------------------------------------------------------

def _shown(scene):
    """(view name, share) shown now, or None."""
    from . import xviews
    try:
        got = xviews.shown_view(scene)
    except Exception:  # noqa: BLE001 - nothing known: nothing to put back
        return None
    if got is None:
        return None
    name = xviews._S.get("view") or got[0].name
    return name, float(got[1])


def lock_on(scene) -> None:
    """The Client view's lock is on (again – ``lock.apply`` may run many times): note the views once, close the
    window."""
    if scene is None or not hasattr(scene, "fresing"):
        return
    if scene.name not in SNAP:
        s = scene.fresing
        SNAP[scene.name] = {"index": int(s.exploded_views_index),
                            "views": [(v.name, v.kind, float(v.spread), v.target) for v in s.exploded_views],
                            "shown": _shown(scene), "moved": False}
    from . import form_window, xviews
    if form_window.is_open(xviews.WINDOW) and not bpy.app.background:
        bpy.app.timers.register(_close_window, first_interval=0.25)


def _close_window():
    from . import form_window, xviews
    try:
        if locked_now() and form_window.is_open(xviews.WINDOW):
            form_window.close(xviews.WINDOW)
    except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
        print("Fresing Render (exploded views): the window did not close under the lock:", exc)
    return None


def locked_now() -> bool:
    from . import xviews
    return xviews.locked(bpy.context.scene)


def lock_off(scene) -> None:
    """The lock is off: what the sliders showed goes, the model stands as it did when the lock went on."""
    snap = SNAP.pop(getattr(scene, "name", ""), None)
    stop()
    if snap is None or not snap.get("moved"):
        return
    from . import xviews
    try:
        was = snap.get("shown")
        if was is not None and xviews.view_named(scene, was[0]) is not None:
            xviews.show(scene, was[1], xviews.view_named(scene, was[0]))
        else:
            xviews.reset(scene)
        xviews.redraw()
    except Exception as exc:  # noqa: BLE001 - never stop the lock over a view
        print("Fresing Render (exploded views): the model not put back after the Client view:", exc)


def refuse(scene) -> bool:
    """With the lock on: every view's choice and which view is active as they were when the lock went on (a typed
    value is put back). True when the lock is on (the caller then does nothing else)."""
    from . import xviews
    if not xviews.locked(scene):
        return False
    snap = SNAP.get(getattr(scene, "name", ""))
    if snap is None:
        lock_on(scene)
        snap = SNAP.get(scene.name)
    s = scene.fresing
    quiet = xviews._S.get("quiet")
    xviews._S["quiet"] = True
    _BUSY[0] = True
    try:
        if s.exploded_views_index != snap["index"]:
            s.exploded_views_index = snap["index"]
        for v, (name, kind, spread, target) in zip(s.exploded_views, snap["views"]):
            if v.name != name:
                v["_old_name"] = name
                v.name = name
            if v.kind != kind:
                v.kind = kind
            if abs(v.spread - spread) > 1e-9:
                v.spread = spread
            if v.target != target:
                v.target = target
    finally:
        xviews._S["quiet"] = quiet
        _BUSY[0] = False
    return True


_BUSY = [False]


def field_changed(self, context) -> None:
    """``update=`` of a view's Kind / Spread / the list's row: refused under the lock."""
    if _BUSY[0]:
        return
    refuse(getattr(context, "scene", None) or bpy.context.scene)


# ---------------------------------------------------------------------------
# the sliders (nothing stored)
# ---------------------------------------------------------------------------

def _now(scene):
    """(view name, % shown now) – cheap: asked at every redraw of the drop-down."""
    from . import xviews
    S = xviews._S
    if not S["touched"]:
        return None
    st = S["stand"]
    name = (st.get("view") if st is not None else None) or S.get("view")
    if not name:
        return None
    uid = next(iter(S["put"]), None)
    if uid is None:
        return None
    try:
        ob = xviews.model(scene).by_uid.get(uid)
        if ob is None or not xviews._ours(ob, uid):
            return None
    except (ReferenceError, AttributeError):
        return None
    share = st["shown"] if st is not None else S.get("shown", 1.0)
    return name, float(share) * 100.0


def _get(self):
    scene = bpy.context.scene
    out = [0.0] * MAX
    now = _now(scene)
    if now is not None:
        for i, v in enumerate(_views(scene)):
            if i >= MAX:
                break
            if v.name == now[0]:
                out[i] = now[1]
    return out


def _set(self, values):
    scene = bpy.context.scene
    old = _get(self)
    for i, (a, b) in enumerate(zip(old, values)):
        if abs(a - b) > 1e-6:
            if _PLAY["index"] >= 0:
                stop()
            slide(scene, i, b)
            return


def shown_by_app(scene) -> None:
    """Task 0696: the app showed a view under the lock (Use scene, the turntable – ``xviews.show_view``): the model is
    put back when the lock goes off, as after a slider."""
    snap = SNAP.get(getattr(scene, "name", ""))
    if snap is None and scene is not None and hasattr(scene, "fresing"):
        lock_on(scene)
        snap = SNAP.get(scene.name)
    if snap is not None:
        snap["moved"] = True


def slide(scene, index: int, pct: float) -> bool:
    """Show view ``index`` at ``pct`` (0–100). Writes nothing of the project."""
    from . import xviews
    vs = _views(scene)
    if not 0 <= index < len(vs):
        return False
    snap = SNAP.get(scene.name)
    if snap is not None:
        snap["moved"] = True
    STATS["slides"] += 1
    if xviews._S["touched"] and xviews._S.get("view") != vs[index].name:
        # another view stands: back to the CAD places first, so this view's plan is worked out from them (a
        # cylinder's frames turn with what a view moves: a plan made with another view standing comes out different)
        xviews.reset(scene)
        xviews._S["plan"] = None
        bpy.context.view_layer.update()
    xviews.slide(scene, min(max(float(pct), 0.0), 100.0) / 100.0, vs[index])
    if xviews.big(scene):
        _stand_on()
    return True


def value(scene, index: int) -> float:
    """The % view ``index`` stands at now (0 when another view, or none, is shown)."""
    now = _now(scene)
    vs = _views(scene)
    return now[1] if now is not None and 0 <= index < len(vs) and vs[index].name == now[0] else 0.0


def playing() -> int:
    return _PLAY["index"]


def play(scene, index: int) -> bool:
    """▶: from where it stands to 100 % (at 100 %: back to 0 %) in ``SECONDS``; pressed again while it plays: stop.
    A big model goes to the end at once (the stand-in, then the pieces)."""
    from . import xviews
    if _PLAY["index"] == index:
        stop()
        return False
    stop()
    a = value(scene, index)
    b = 0.0 if a >= 99.95 else 100.0
    if xviews.big(scene) or bpy.app.background:
        slide(scene, index, b)
        return False
    _PLAY.update(index=index, to=b, t0=time.perf_counter(), scene=scene.name)
    _PLAY["from"] = a
    bpy.app.timers.register(_step, first_interval=0.0)
    return True


def stop() -> None:
    _PLAY["index"] = -1


def _step():
    k = _PLAY["index"]
    if k < 0:
        return None
    scene = bpy.data.scenes.get(_PLAY["scene"])
    if scene is None:
        stop()
        return None
    f = min(1.0, (time.perf_counter() - _PLAY["t0"]) / (SECONDS * abs(_PLAY["to"] - _PLAY["from"]) / 100.0 or 1e-9))
    try:
        slide(scene, k, _PLAY["from"] + (_PLAY["to"] - _PLAY["from"]) * f)
    except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
        print("Fresing Render (exploded views):", exc)
        f = 1.0
    _redraw_bar()
    if f >= 1.0:
        stop()
        return None
    return 1.0 / FPS


def _redraw_bar() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for w in (wm.windows if wm is not None else ()):
        for a in w.screen.areas:
            if a.type in ("TOPBAR", "VIEW_3D"):
                a.tag_redraw()


# ---------------------------------------------------------------------------
# the stand-in on a big model while the window is closed (the window draws its own)
# ---------------------------------------------------------------------------

_DRAW = {"handler": None}


def _stand_on() -> None:
    if bpy.app.background or _DRAW["handler"] is not None:
        return
    _DRAW["handler"] = bpy.types.SpaceView3D.draw_handler_add(_draw_stand, (), "WINDOW", "POST_VIEW")


def _stand_off() -> None:
    if _DRAW["handler"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handler"], "WINDOW")
        _DRAW["handler"] = None


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def _draw_stand() -> None:
    from . import form_window, xviews
    st = xviews._S["stand"]
    if st is None:
        bpy.app.timers.register(lambda: _stand_off(), first_interval=0.0)
        return
    if form_window.is_open(xviews.WINDOW):            # the window draws the stand-in itself
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader

        from . import joint_show
        context = bpy.context
        scene = context.scene
        lines = xviews._stand_boxes(scene, xviews.model(scene), st["shown"], xviews.view_named(scene, st.get("view")))
        if not lines:
            return
        main, _light = joint_show.colours()
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        sh.uniform_float("viewportSize", (context.region.width, context.region.height))
        under = _under()
        if under is not None:
            sh.uniform_float("lineWidth", 5.5)
            sh.uniform_float("color", under)
            batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
        sh.uniform_float("lineWidth", 1.5)
        sh.uniform_float("color", (*main, 0.9))
        batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (exploded views):", exc)


# ---------------------------------------------------------------------------
# the drop-down's rows (ui_lead_motions.draw_menu calls it)
# ---------------------------------------------------------------------------

def draw(layout, context) -> bool:
    """The exploded views' sliders. False when the project has none."""
    scene = context.scene
    vs = _views(scene)
    if not len(vs):
        return False
    col = layout.column()
    col.label(text="Exploded views: together → apart", icon="FULLSCREEN_EXIT")
    wm = context.window_manager
    for i, v in enumerate(vs):
        if i >= MAX:
            from ..core.words import plural
            col.label(text=f"{plural(len(vs) - MAX, 'more view')}: 4 Motion > Exploded views", icon="INFO")
            break
        box = col.box()
        box.label(text=v.name, icon="FULLSCREEN_EXIT")
        row = box.row(align=True)
        a = row.row()
        a.ui_units_x = 3
        a.alignment = "RIGHT"
        a.label(text="Together")
        row.prop(wm, "fresing_xv_client", index=i, text="", slider=True)
        b = row.row()
        b.ui_units_x = 3
        b.label(text="Apart")
        on = playing() == i
        icon = "PAUSE" if on else ("PLAY_REVERSE" if value(scene, i) >= 99.95 else "PLAY")
        row.operator("fresing.xv_slide", text="", icon=icon).index = i
    return True


class FRESING_OT_xv_slide(bpy.types.Operator):
    """Plays this exploded view: its pieces move apart to 100 % (at 100 %: back together). Shows the view only – the
    project keeps every place, nothing is saved. Press again to stop"""
    bl_idname = "fresing.xv_slide"
    fr_try_gate = "shows an exploded view: its places would go into a tried axis"  # task 0777
    fr_client_view = "an exploded view's slider shows it, stores nothing (task 0480g)"
    bl_label = "Play the exploded view"
    bl_options = {"INTERNAL"}

    index: IntProperty(default=0, options={"SKIP_SAVE"})
    to: FloatProperty(default=-1.0, options={"SKIP_SAVE"},
                      description="Where to put the slider (0–100 %); below 0: play to 100 % (or back to 0 %)")

    @classmethod
    def poll(cls, context):
        return len(_views(context.scene)) > 0

    def execute(self, context):
        if not 0 <= self.index < len(_views(context.scene)):
            return {"CANCELLED"}
        if self.to >= 0.0:
            stop()
            slide(context.scene, self.index, self.to)
        else:
            play(context.scene, self.index)
        _redraw_bar()
        return {"FINISHED"}


@persistent
def _on_load_pre(_dummy=None):
    SNAP.clear()
    stop()
    _stand_off()


CLASSES = (FRESING_OT_xv_slide,)


def register() -> None:
    """The window manager's sliders and the load handler (the operator is in the add-on's class list)."""
    bpy.types.WindowManager.fresing_xv_client = FloatVectorProperty(
        name="Exploded view", size=MAX, min=0.0, max=100.0, precision=0, get=_get, set=_set,
        description="How far this exploded view is shown: 0 = together (the CAD places), 100 = apart. Shows the "
                    "view only – nothing of the project changes, nothing is saved")
    if _on_load_pre not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_on_load_pre)


def unregister() -> None:
    stop()
    _stand_off()
    if _on_load_pre in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_on_load_pre)
    if hasattr(bpy.types.WindowManager, "fresing_xv_client"):
        del bpy.types.WindowManager.fresing_xv_client
