"""Where a finished output goes – the customer folder (task 0516, user tests S1 / S2). No Blender.

A saved project whose outputs go to the standard place ("Next to the project (Renders)", Fresing Settings > Exports)
gets a second folder beside it: ``<project> – for the customer``. Finished pictures, videos and 3D pages land there;
working files – Draft pictures and videos, Time tests, quick looks, the frames of a video, the 3D page's ``.glb`` –
stay in ``Renders``. A project not saved yet keeps today's folder (Pictures\\Fresing Render) and the line says why.
An own folder typed into the project, or another export place, wins: everything goes there, as before.

The 3D page is one ``.html`` with the model packed inside (since task 0175); above ``ZIP_ABOVE`` bytes the customer
folder gets a ``.zip`` of it as well ("send this one": e-mail and chat take a zip more readily, and it is ~25 % smaller
than the page's base64 text).
"""

from __future__ import annotations

import os
import zipfile

CUSTOMER = "for the customer"
DASH = " – "
ZIP_ABOVE = 100 * 1000 * 1000            # bytes: a page above this also goes out as a .zip ("send this one")

WORKING_QUALITIES = ("draft",)           # a Draft picture or video is a working look, never the customer's
FINISHED_KINDS = ("STILL", "ANIMATION", "VIEW", "PAGE", "INSTRUCTIONS")


def customer_folder(project_file: str) -> str:
    """``<folder of the project>/<project> – for the customer`` ('' for a project never saved)."""
    if not project_file:
        return ""
    stem = os.path.splitext(os.path.basename(project_file))[0] or "Project"
    return os.path.join(os.path.dirname(project_file), f"{stem}{DASH}{CUSTOMER}")


def is_customer_folder(folder: str) -> bool:
    return os.path.basename(os.path.normpath(folder or "")).endswith(DASH + CUSTOMER)


def is_finished(kind: str, quality: str = "final") -> bool:
    """A finished output (for the customer) or a working file. Time tests are working files; a Draft picture or
    video is a working look."""
    return kind in FINISHED_KINDS and (quality or "final").lower() not in WORKING_QUALITIES


def finished_folder(output_dir: str, project_file: str, place_key: str, own_folder: str = "") -> str:
    """The folder a finished output goes to. The customer folder only for a saved project on the standard place
    without an own folder; otherwise the outputs' folder as before."""
    if own_folder or place_key != "project" or not project_file:
        return output_dir
    return customer_folder(project_file)


def folder_for(kind: str, quality: str, output_dir: str, finished_dir: str) -> str:
    return finished_dir if (finished_dir and is_finished(kind, quality)) else output_dir


def unsaved_line() -> str:
    """The one line of a project not saved yet (shown where finished outputs are made)."""
    return ("The project is not saved yet: outputs go to Pictures\\Fresing Render. Save it to get a "
            f"\"<project>{DASH}{CUSTOMER}\" folder next to it")


def where_line(finished_dir: str, project_saved: bool) -> str:
    """The panels' line on where finished outputs go."""
    if not project_saved:
        return unsaved_line()
    name = os.path.basename(os.path.normpath(finished_dir)) if finished_dir else ""
    if is_customer_folder(finished_dir):
        return f"Finished pictures, videos and 3D pages go to \"{name}\" next to the project"
    return f"Outputs go to \"{name}\"" if name else ""


def saved_words(path: str) -> str:
    """"Saved to <folder name>: <file>" – the folder by its name, so the line fits; Show in folder sits beside it."""
    folder, name = os.path.split(path)
    return f"Saved to {os.path.basename(os.path.normpath(folder))}: {name}"


# ---------------------------------------------------------------------------------------------------------------------
# the 3D page as one file (S2)

def needs_zip(page_bytes: int) -> bool:
    return int(page_bytes) > ZIP_ABOVE


def zip_page(page: str, zip_path: str) -> str:
    """Packs the one-file page into ``zip_path`` (deflate; written beside, then put in place). Returns the path."""
    tmp = zip_path + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.write(page, os.path.basename(page))
        os.replace(tmp, zip_path)
    except BaseException:                                  # task 0849: nothing half is left behind
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return zip_path


def page_words(page: str, zipped: str = "", page_bytes: int = 0) -> str:
    """What the export says about the page: one file to send, or the zip above ``ZIP_ABOVE``."""
    from .web3d import mb
    if zipped:
        return (f"The page is {mb(page_bytes)}: send \"{os.path.basename(zipped)}\" (the page packed, "
                f"{mb(os.path.getsize(zipped)) if os.path.exists(zipped) else '?'}); unpacked it opens by double-click")
    return f"One file to send: \"{os.path.basename(page)}\" – it opens by double-click in any browser"
