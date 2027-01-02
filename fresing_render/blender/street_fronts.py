"""One street transaction. Drafts and AI permission live only for the life of the modal operator."""
from __future__ import annotations

import json
import uuid
from copy import copy
from datetime import datetime, timezone

from ..core import helper_tools as H, street_fronts as F, world_edits as E
from . import compat, make_place as MP, maker_workshop as MW, workspaces, world_ai as WA


def _check(scene):
    if compat.blocked(scene) or workspaces.locked(scene) or MP.busy() or not WA.available(scene):
        raise ValueError("Open a finished place for editing first.")


class Street:
    def __init__(self, scene):
        _check(scene)
        self.scene = scene.session_uid
        self.snapshot = scene[MP.MADE]
        made = MP.made(scene)
        book, layer, notes = WA._read(scene, made)
        if notes:
            raise ValueError("Review earlier edits at Make the place first.")
        visible = MW.objects(scene)
        self.book = book
        self.streets = {}
        for card in F.cards(book, layer, MW.get(scene)):
            p = card.piece
            if "roof " + p.refs["rooms"][0] in visible:
                self.streets.setdefault(p.street, []).append(card)
        if not self.streets:
            raise ValueError("No editable houses facing a mapped street here.")
        self.names = sorted(self.streets, key=lambda k: (-len(self.streets[k]), book.piece(k).words, k))
        self.index = self.house = 0

    @property
    def cards(self):
        return self.streets[self.names[self.index]]

    @property
    def current(self):
        return self.cards[self.house]

    def move(self, step, street=False):
        if street:
            if any(c.changed for c in self.cards):
                raise ValueError("Apply this street or reset its edited houses before switching streets.")
            self.index = (self.index+step) % len(self.names)
            self.house = 0
        else:
            self.house = (self.house+step) % len(self.cards)

    def apply(self, scene):
        _check(scene)
        if scene.session_uid != self.scene or scene.get(MP.MADE) != self.snapshot or MP.changes(scene):
            raise ValueError("The place changed. Close this check and open the street again.")
        made = MP.made(scene)
        book, layer, notes = WA._read(scene, made)
        if notes:
            raise ValueError("Review earlier edits at Make the place first.")
        run = "fronts-" + uuid.uuid4().hex
        rows = F.batch(book, layer, self.cards, run)
        if not rows:
            raise ValueError("No changes to apply yet.")
        layer.runs[run].update(when=datetime.now(timezone.utc).isoformat(),
                               ask="Check this street · " + book.piece(self.current.piece.street).words)
        # The live workshop already contains the earlier edits. Write just this batch to a
        # detached copy. A fresh Make refits the surrounding ground from the full layer.
        ws = MW.copy(scene)
        pl = WA._live(scene, book, ws)
        pl.terrain = copy(pl.terrain)
        pl.terrain.stamps = []
        laid = E.lay(book, E.Layer(rows))
        if laid.aside:
            raise ValueError(laid.aside[0][1])
        written = E.write(laid, pl, plants=False)
        written.finish(WA.PF.Ready(pl, pl.scatter))
        if written.reasons:
            raise ValueError(next(iter(written.reasons.values())))
        names = {r.piece for r in rows}
        ids = {rid for n in names for rid in book.pieces[n].refs["rooms"]}
        pl.workshop = WA._subset(ws, ids)
        made["world"].update(book=WA._refresh(book, pl, names).to_text(), layer=layer.to_data())
        before = MW.get(scene)
        try:
            WA._rebuild(scene, ws, ids)
            made["stamp"] = MP._stamp(scene, fresh=True)
            scene[MP.MADE] = json.dumps(made)
        except Exception:
            WA._rebuild(scene, before, ids)
            raise
        from . import ui_review_changes
        ui_review_changes.dirty()
        return len(names)


def history(scene):
    """Project-backed history follows Ctrl+Z and does not depend on an external review folder."""
    if not WA.available(scene):
        return []
    d = MP.made(scene)["world"]
    layer = E.Layer.from_data(d["layer"])
    rows = [r for r in layer.rows if r.by == "hand" and r.run.startswith("fronts-")]
    if not rows:
        return []
    book = E.Book.from_text(d["book"])
    laid = E.lay(book, layer)
    out = []
    for r in rows:
        info = layer.runs.get(r.run, {})
        state = laid.states[r.no]
        status = "In the place" if state.state == "laid" else state.words or state.state
        if str(r.no) in d.get("waits", {}):
            status = "Kept in the layer"
        out.append(dict(id=f"{r.run}-{r.no}", run=r.run, key=("building", "", r.piece, r.field),
                        when=info.get("when", ""), title=E.title(r, book.piece(r.piece)), ask=info.get("ask", "Check this street"),
                        kind="building", name=r.piece, who="you", helper="", why="From the street check",
                        op="make", field=r.field, state="applied", now=None, external=status, checks=[], card=""))
    return out
