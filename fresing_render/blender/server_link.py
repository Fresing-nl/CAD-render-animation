"""Study 0789, PROTOTYPE: "Render on: this PC / the server" – the app's side.

``outside(scene)`` lists every file outside the project a render reads; it is written beside each copy of the project
the queue makes (``queue.save_copy``), as another project's copy cannot be asked later. ``put_paths`` is the same walk
on the server: each path as the project says it -> where the server put that file."""

from __future__ import annotations

import json
import os

import bpy

STATE = "fresing_server.json"                     # {"address", "key", "on"} in the settings folder


def state_path() -> str:
    return os.environ.get("FRESING_SERVER_FILE") or os.path.join(bpy.utils.user_resource("CONFIG"), STATE)


def state() -> dict:
    try:
        with open(state_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def set_on(on: bool) -> None:
    data = dict(state(), on=bool(on))
    with open(state_path(), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)


def is_on() -> bool:
    st = state()
    return bool(st.get("on") and st.get("address") and st.get("key"))


def _groups(owner, depth=0):
    """Every property group below ``owner`` (its own settings, lists, lists in lists)."""
    yield owner
    if depth > 6:
        return
    for p in owner.bl_rna.properties:
        if p.identifier == "rna_type":
            continue
        if p.type == "COLLECTION":
            for it in getattr(owner, p.identifier):
                if isinstance(it, bpy.types.PropertyGroup):
                    yield from _groups(it, depth + 1)
        elif p.type == "POINTER":
            it = getattr(owner, p.identifier)
            if isinstance(it, bpy.types.PropertyGroup):
                yield from _groups(it, depth + 1)


def walk(visit) -> None:
    """``visit(path)`` for every file path in the project; what it returns (not None) takes its place."""
    def block(_id, path, _meta):
        return visit(path)
    bpy.data.file_path_foreach(block, flags={"SKIP_PACKED", "SKIP_WEAK_REFERENCES"})
    for sc in bpy.data.scenes:
        if sc.library is not None or not hasattr(sc, "fresing"):
            continue
        for g in _groups(sc.fresing):
            for p in g.bl_rna.properties:
                if p.type == "STRING" and p.subtype == "FILE_PATH":
                    val = getattr(g, p.identifier)
                    new = visit(val) if val else None
                    if new is not None:
                        setattr(g, p.identifier, new)
        for shot in sc.fresing.shots:             # a saved scene keeps its 360° photo in its settings text
            try:
                data = json.loads(shot.world or "{}")
            except ValueError:
                continue
            hit = False
            for key in ("hdri_path", "light_hdri_path"):
                new = visit(data[key]) if data.get(key) else None
                if new is not None:
                    data[key], hit = new, True
            if hit:
                shot["world"] = json.dumps(data)
        from . import liquid
        val = sc.get(liquid.CACHE_PROP)
        new = visit(val) if val else None
        if new is not None:
            sc[liquid.CACHE_PROP] = new


def outside() -> list[dict]:
    """[{"as": the path as the project says it, "full": the file, "with": [files that belong beside it]}]; a path whose
    file is not there is left out (the render says so itself, here as on the server)."""
    rows, seen = [], set()

    def visit(path):
        if path in seen or not path:
            return None
        seen.add(path)
        full = os.path.normpath(bpy.path.abspath(path))
        if os.path.isfile(full) and not full.lower().endswith((".step", ".stp")):    # a render never reads the model
            beds = full + ".beds.npz"
            rows.append({"as": path, "full": full, "with": [beds] if os.path.isfile(beds) else []})
        return None
    walk(visit)
    return rows


def write_outside(blend: str) -> None:
    with open(blend + ".outside.json", "w", encoding="utf-8") as fh:
        json.dump(outside(), fh, indent=1)


def put_paths(new: dict) -> None:
    walk(new.get)


def command(qdir: str) -> list[str]:
    from ..importer import runner
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server", "sender.py")
    return [runner.python_executable(), here, qdir, state_path()]


def versions() -> dict:
    from ..core import updates
    try:
        app = updates.installed_version()
    except AttributeError:
        import tomllib
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blender_manifest.toml"),
                  "rb") as fh:
            app = tomllib.load(fh)["version"]
    return {"app": app, "blender": bpy.app.version_string}


def draw(layout) -> None:
    """One row in 7 Render queue, only when a server is set up."""
    st = state()
    if not st.get("address"):
        return
    row = layout.row(align=True)
    row.label(text="Render on:")
    row.operator("fresing.render_on", text="This PC", depress=not st.get("on")).server = False
    row.operator("fresing.render_on", text="The server", depress=bool(st.get("on"))).server = True


class FRESING_OT_render_on(bpy.types.Operator):
    """Choose where the render queue renders: on this PC, or on your render server – this PC stays free then and the
    frames come back by themselves"""

    bl_idname = "fresing.render_on"
    bl_label = "Render on"
    bl_options = {"INTERNAL"}

    server: bpy.props.BoolProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        set_on(self.server)
        return {"FINISHED"}


CLASSES = (FRESING_OT_render_on,)
