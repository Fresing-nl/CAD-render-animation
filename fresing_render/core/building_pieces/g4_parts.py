"""1018g4. Whole-building pieces for 1018t, called once after the ordinary shells.

A feed bridge needs every cell, a lantern both parts and a braced front all
its openings. Until the core dispatches building/<style>, use draw below.
"""
import numpy as np

from . import BLOCK, FULL, STEP, WHAT, pieces
from .looks import choice
from .mesh import Mesh, Pack


# Pass to building_grow.grow(..., forbid=ROOF_EXCLUSIONS). The roof carries
# handling gear or a lantern, and the unheated open shed has no house flue.
ROOF_EXCLUSIONS = (
    "chimney", "solar", "roof_window", "aerial", "roof_tank", "roof_vent", "roof_walk",
    "air_handler", "lift_housing", "box_dormer", "dormer_row", "dormer",
)


class Detail(Mesh):
    def __init__(self, b, d):
        super().__init__()
        self.b, self.d = b, d
        self.block, self.full = d.level == BLOCK, d.level >= FULL

    def mark(self, slot, what):
        if slot not in self.d.slots:
            self.d.slots.append(slot)
        self.tag = self.d.slots.index(slot) * STEP + WHAT[what]

    def omit(self, predicate):
        """Remove only faces being replaced. Keep the corner and face attributes aligned."""
        p = self.d.mesh
        mask = np.array([not predicate(*self.d.place(int(t))) for t in p.tag], dtype=bool)
        corners = np.repeat(mask, p.N)
        rows = {k: getattr(p, k) for k in Pack.KEYS}
        for k, row in rows.items():
            if row is not None:
                rows[k] = row[corners if k in ("V", "UV", "D", "P") else mask]
        self.d.mesh = Pack(p.looks, **rows)

    def finish(self):
        pack = self.pack()
        pack.looks = [choice(field, self.b.looks.get(word[1:-1], word) if word.startswith("{") else word)
                      for field, word in pack.looks]
        self.d.mesh = Pack.join([self.d.mesh, pack])


def draw(b, level="full"):
    """1018c's Drawn, including the registered whole-building piece if it fits."""
    from .. import building_draw as D
    if hasattr(D, "_draw"):  # 1018t dispatches from draw itself.
        return D.draw(b, level)
    d = D.draw(b, level)
    piece = pieces().get("building/" + b.style)
    if piece:
        piece(b, d)
    return d
