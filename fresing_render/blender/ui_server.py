"""The render server's rows (task 0878b): its section of Fresing Settings > General, "Render on" in 7 Render queue, and what a
job's box says of the server. Without a server set up nothing here draws anything but the Settings section."""

from __future__ import annotations

from ..core import server_words as SW
from ..core.settings_pages import Section
from . import ops_server, queue, server_link, ui


def draw_settings(layout, context, p) -> None:
    """Settings > General > Render server: address, key, Test the connection, Remove, what the server said."""
    v = ops_server.fields(context)
    col = layout.column()
    col.label(text="Render server", icon="NETWORK_DRIVE")
    if v is None:
        col.label(text="(not there – is the extension switched on?)")
        return
    there = server_link.is_set_up()
    col.prop(v, "address", placeholder="192.168.1.20")
    col.prop(v, "key", placeholder="Saved – paste a new one to change it" if there else "Paste your key")
    row = col.row(align=True)
    row.operator("fresing.server_test", text="Save and test the connection" if ops_server.typed() or not there
                 else "Test the connection", icon="FILE_REFRESH")
    sub = row.row(align=True)
    sub.enabled = there or ops_server.typed()
    sub.operator("fresing.server_remove", icon="X")
    ok, lines = ops_server.test_result()
    if lines:
        icon = "CHECKMARK" if ok else "TIME" if ok is None else "ERROR"
        for i, line in enumerate(lines):
            ui.wrap(col, context, line, icon=icon if i == 0 else "BLANK1", alert=ok is False)
    elif ops_server.typed():
        ui.wrap(col, context, "Not saved yet", icon="INFO")
    else:
        ui.wrap(col, context, "Set up: 7 Render queue has a row Render on" if there
                else "None: everything renders on this PC", icon="INFO")
    ui.hint(col, context, "A computer of your own with one or more graphics cards that renders for this PC. Nothing is sent "
            "before you pick The server in 7 Render queue and start a render")


def draw_render_on(layout, context, scene, running: bool) -> None:
    """7 Render queue: Render on This PC / The server and, for the server, what goes there. Nothing without a server."""
    if not server_link.is_set_up():
        return
    v = ops_server.fields(context)
    if v is None:
        return
    col = layout.column()
    split = col.split(factor=0.36, align=True)
    split.enabled = not running                    # a render that is going stays where it is
    split.label(text="Render on")
    split.row(align=True).prop(v, "render_on", expand=True)
    if v.render_on != "SERVER":
        return
    ui.wrap(col, context, SW.goes_line(ops_server.goes_bytes(scene), v.forget), icon="EXPORT")
    row = col.row()
    row.enabled = not running
    row.prop(v, "forget")


def going_words(scene) -> str:
    """Under the Stop buttons while the server renders ('' = this PC renders)."""
    if not ops_server.server_runs(scene):
        return ""
    return ("The server goes on when you close the app or switch this PC off: the frames come when the app is open again. "
            "Stop now loses the frames being made")


def ready_words(scene, running: bool) -> str:
    """In place of "Ready about 05:40", which this PC's own times would say ('' = this PC renders, or the server's own
    frames say it)."""
    if not (ops_server.server_runs(scene) if running else server_link.is_on()):
        return ""
    if running:
        jobs = [j for j in queue.pending(scene) if j.status == "RUNNING" or queue.in_run(scene, j)]
        if len(jobs) > 1:
            return "Ready at: shown when the server is at its last job"
        if jobs and queue.time_left(jobs[0]) is not None:
            return ""
    return "Ready at: shown once the server has made a few frames"


def cards_are_the_servers(scene, job) -> bool:
    """This PC's graphics card limits do not count for this job: the server renders it, or will."""
    if job.status == "RUNNING":
        return ops_server.server_runs(scene)
    return job.status == "WAITING" and server_link.is_on()


def draw_job(box, context, scene, job) -> None:
    """In the box of the picked job: what is being sent, which card makes what, a refusal's way out."""
    if not server_link.is_set_up():
        return
    if job.status in ("WAITING", "RUNNING"):
        got = SW.sending(job.message)
        if got:
            box.progress(factor=min(1.0, got[0] / max(1, got[1])), text=f"Sending {got[0]} of {got[1]} MB")
    if job.status == "RUNNING" and job.kind == "ANIMATION" and ops_server.server_runs(scene):
        ui.wrap(box, context, ops_server.cards_words(scene, job), icon="MEMORY", inset=12)
    old = server_link.is_on() and ops_server.old_copy(scene, job)
    if old:
        ui.wrap(box, context, SW.OLD_COPY, icon="ERROR", inset=12)
    if old or job.status == "FAILED" and "open the project" in job.message and not queue.is_own(scene, job):
        row = box.row()
        row.enabled = bool(ops_server.project_file(job))
        row.operator("fresing.server_open_project", icon="FILE_FOLDER").job_id = job.job_id
    if ops_server.can_come_here(scene, job):
        row = box.row()
        row.scale_y = ui.MEDIUM
        row.operator("fresing.server_here", icon="DESKTOP").job_id = job.job_id


SETTINGS_SECTIONS = (Section("general", "render_server", 65, draw_settings),)
