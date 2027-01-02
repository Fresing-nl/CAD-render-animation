"""Fresing Render application template.

Blender opens straight into a clean set-up for rendering CAD models:
an empty scene, millimetres, Cycles, and the Fresing side panel open.
"""

import bpy
from bpy.app.handlers import persistent


def _tidy_screens():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                space.show_region_ui = True          # the side panel with the Fresing tab
                space.show_region_toolbar = False    # no modelling tools
                space.shading.type = "SOLID"
                space.shading.color_type = "MATERIAL"
                space.shading.light = "STUDIO"
                space.overlay.show_floor = True
                space.overlay.show_relationship_lines = False    # no dotted parent lines across the model
                space.overlay.show_bones = False                # no Blender rig or motion-path editing in this view
                space.overlay.show_motion_paths = False
                space.clip_start = 0.01              # 10 mm..1 km: no flicker on touching CAD faces
                space.clip_end = 1000.0
            for region in area.regions:
                if region.type == "UI" and hasattr(region, "active_panel_category"):
                    try:
                        region.active_panel_category = "Fresing"
                    except (AttributeError, TypeError):
                        pass


@persistent
def _setup_new_file(_dummy=None):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    _tidy_screens()


@persistent
def _set_preferences(_dummy=None):
    prefs = bpy.context.preferences
    prefs.view.show_splash = True
    prefs.view.show_tooltips_python = False
    prefs.filepaths.use_relative_paths = True
    if not bpy.app.background:
        prefs.system.use_region_overlap = False     # task 0221: a solid side panel, not see-through over the 3D view


def _enable_fresing_render() -> str:
    """Blender keeps a separate list of enabled add-ons for every app template, so the
    template switches the Fresing Render extension on itself (and keeps it in that list)."""
    import addon_utils
    prefs = bpy.context.preferences
    for mod in addon_utils.modules():
        name = mod.__name__
        if name == "fresing_render" or name.endswith(".fresing_render"):
            if name not in prefs.addons:
                addon_utils.enable(name, default_set=True, persistent=True)
            return name
    print("Fresing Render: the extension is not installed (run Install.bat again)")
    return ""


def _show_fresing_tab():
    """Open the side panel on the Fresing tab (the tab only exists once the extension is on)."""
    done = False
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type == "UI":
                    try:
                        region.active_panel_category = "Fresing"
                        done = True
                    except (AttributeError, TypeError, ValueError):
                        pass
    return None if done else 0.5            # timer: try again until the panel has been drawn


def _no_blender_quick_setup(name: str) -> None:
    """Task 0276: Blender shows its own first-start window (language, keys, theme) while its settings folder has no
    saved preferences. The extension writes Blender's choices and saves them before the splash is made, so the Fresing
    set-up is the first thing a new user sees (``first_setup.at_load``; it also leaves the splash out on the start
    that shows the set-up)."""
    import os
    if bpy.app.background:
        return
    try:
        if name:
            import importlib
            importlib.import_module(name + ".blender.first_setup").at_load(name)
        elif not os.path.isfile(os.path.join(bpy.utils.user_resource("CONFIG"), "userpref.blend")):
            bpy.ops.wm.save_userpref()
    except Exception as exc:  # never stop Blender from starting
        print("Fresing Render: the first-start set-up:", exc)


_MEND = {"asked": False}


def _mend_stopped_update(name: str) -> bool:
    """Task 0973: an update that was stopped half-way (power cut, Task Manager) may have left an extension that does not
    start, or none. A note beside its safety copy says so: the update helper – a copy of it lies there too – puts the whole
    version back while this window is closed, and opens the app again."""
    import addon_utils
    import importlib.util
    import os
    import sys
    if _MEND["asked"]:                          # once a session (a project from the command line loads right after this)
        return False
    folder = os.path.join(bpy.utils.user_resource("CONFIG"), "fresing_update")
    helper = os.path.join(folder, "update_helper.py")
    if (bpy.app.background or name and addon_utils.check(name)[1] or not os.path.isfile(helper)
            or not os.path.isfile(os.path.join(folder, "backup", "not_put_back.json"))):
        return False
    _MEND["asked"] = True
    spec = importlib.util.spec_from_file_location("fresing_update_helper", helper)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    words = sys.argv[1:sys.argv.index("--")] if "--" in sys.argv else sys.argv[1:]
    project = bpy.data.filepath or next((os.path.abspath(a) for a in words if a.lower().endswith(".blend")), "")
    wait = 0.5
    if mod.busy_helper(os.path.join(folder, "installing.json")) is not None:       # clicked again meanwhile: it waits for
        print("Fresing Render: its files are being put in place right now; it opens by itself")    # this window to close

        def say(self, _context):
            self.layout.label(text="Its files are being put in place right now. It opens again by itself.")

        def box():
            with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
                bpy.context.window_manager.popup_menu(say, title="Fresing Render", icon="INFO")
        bpy.app.timers.register(box, first_interval=0.5, persistent=True)
        wait = 5.0
    elif not mod.start_mend(folder, os.getpid(), "", project, blender=bpy.app.binary_path,
                            template_dir=os.path.dirname(os.path.abspath(__file__)),
                            ext_dir=os.path.join(bpy.utils.user_resource("EXTENSIONS"), "user_default", "fresing_render")):
        print("Fresing Render: a stopped update could not be mended now (see", os.path.join(folder, "update.log") + ")")
        return False
    else:
        print("Fresing Render: closing to put the whole version back after a stopped update; it opens again by itself")

    def close():
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.wm.quit_blender()
    bpy.app.timers.register(close, first_interval=wait, persistent=True)
    return True


@persistent
def _after_load(_dummy=None):
    # runs once the start-up file is read and the extension system is ready
    # (too early in register(): the template's add-on list is set up after it)
    name = ""
    try:
        name = _enable_fresing_render()
    except Exception as exc:  # never stop Blender from starting
        print("Fresing Render: could not enable the extension:", exc)
    try:
        if _mend_stopped_update(name):
            return
    except Exception as exc:
        print("Fresing Render: could not mend a stopped update:", exc)
    _no_blender_quick_setup(name)
    if not bpy.app.background and not bpy.data.filepath:     # a new project: start on the Fresing tab
        tries = {"n": 0}

        def _tab():
            tries["n"] += 1
            res = _show_fresing_tab()
            return None if res is None or tries["n"] > 20 else res

        bpy.app.timers.register(_tab, first_interval=0.3)


# ---------------------------------------------------------------------------
# Help > Fresing Render user guide
# ---------------------------------------------------------------------------

GUIDE_FILE = "user_guide.html"


def guide_path() -> str:
    """The user guide shipped inside the installed extension (so it always matches the installed
    version); a copy in this template folder is the fallback. '' when there is none."""
    import addon_utils
    import os
    places = []
    for mod in addon_utils.modules():
        name = mod.__name__
        if name == "fresing_render" or name.endswith(".fresing_render"):
            places.append(os.path.join(os.path.dirname(mod.__file__), "guide", GUIDE_FILE))
    places.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide", GUIDE_FILE))
    return next((p for p in places if os.path.isfile(p)), "")


def open_path(path: str) -> None:
    """Open a file with the program Windows (or Linux) uses for it: the web browser for the guide."""
    import os
    import subprocess
    import sys
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - opening the user guide for the user
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class FRESING_OT_user_guide(bpy.types.Operator):
    """Open the user guide in your web browser: what each section 1–8 is for and how to work through it,
    step by step, with pictures. Works without internet"""

    bl_idname = "fresing.user_guide"
    fr_client_view = "opens the user guide in the browser"
    bl_label = "Fresing Render user guide"

    def execute(self, context):
        path = guide_path()
        if not path:
            self.report({"ERROR"}, "The user guide is missing: run Install.bat again")
            return {"CANCELLED"}
        try:
            open_path(path)
        except OSError as exc:
            self.report({"ERROR"}, f"Could not open the user guide ({exc}). It is here: {path}")
            return {"CANCELLED"}
        self.report({"INFO"}, "User guide opened in your web browser")
        return {"FINISHED"}


def _draw_help_menu(self, context):
    layout = self.layout
    layout.operator(FRESING_OT_user_guide.bl_idname, icon="HELP")
    layout.separator()


_HANDLERS = ((bpy.app.handlers.load_factory_startup_post, _setup_new_file),
             (bpy.app.handlers.load_factory_preferences_post, _set_preferences),
             (bpy.app.handlers.load_post, _after_load))


def register():
    for lst, fn in _HANDLERS:
        if fn not in lst:
            lst.append(fn)
    try:
        bpy.utils.register_class(FRESING_OT_user_guide)
    except ValueError:           # already registered (template loaded twice)
        pass
    bpy.types.TOPBAR_MT_help.remove(_draw_help_menu)
    bpy.types.TOPBAR_MT_help.prepend(_draw_help_menu)


def unregister():
    for lst, fn in _HANDLERS:
        while fn in lst:
            lst.remove(fn)
    bpy.types.TOPBAR_MT_help.remove(_draw_help_menu)
    try:
        bpy.utils.unregister_class(FRESING_OT_user_guide)
    except RuntimeError:
        pass
