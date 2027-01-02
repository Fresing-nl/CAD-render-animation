"""1046c. Commit one checked set of opening changes, including their wall cuts."""
from ..core import own_workshop as fittings, workshop as W
from . import maker_workshop as mw, maker_far


def apply(scene, p, clear):
    kind, oid, o = mw.picked(scene)
    if kind != "opening" or not o:
        raise W.WorkshopError("Pick a Workshop opening first.")
    if mw.detail(scene) != "full":
        raise W.WorkshopError("Choose Full detail to see the openings first.")
    scope = scene.fresing.maker.fitting_scope
    ws = mw.copy(scene)
    changed = fittings.change(ws, oid, scope, None if clear else p, maker_far._used_doors(scene))
    names = set()
    for wall in {item.wall for item in changed}:
        names.update(W.changes(ws, wall=wall))
    mw.rebuild(scene, ws, names)
    return "Original fittings restored." if clear else "Fitted to this building."
