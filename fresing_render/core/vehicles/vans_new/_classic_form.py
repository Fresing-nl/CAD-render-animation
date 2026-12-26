"""The outside of the classic van, two faces (task 0887i; no Blender): measured in photos of real ones (seven of the split screen, six of the curved one; the same points
marked in each, cameras and points worked out together, the wheelbase of 2.400 m as the scale), checked with the maker's length, width and height."""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ..van_kit import Form, sym, through


@dataclass(frozen=True)
class Face:
    """The numbers of one face. Metres; x forward from the front axle, z up from the road."""
    id: str
    front: float                    # its bumper's front, the bumper's rear end
    rear: float
    tail: float                     # the sheet at the rear, low down in the middle
    rail: float                     # height of the drip rail
    rail_half: float                # half its width there
    low: float                      # the sheet's lower edge (the form goes on below it and is cut off there: a corner in its outline would crease the round rear corners)
    belt: float                     # the dividing line along the sides: under it one colour, above it the other


SPLIT = Face("split", 1.028, -3.254, -3.125, 1.705, .728, .372, 1.178)
CURVED = Face("curved", 1.060, -3.362, -3.275, 1.730, .738, .402, 1.225)
FACES = {"split": SPLIT, "curved": CURVED}
TOP = 1.940
WB = 2.400


class Shoulder(Form):
    """Where the rounding of the rear corner meets that under the roof, ``Form`` takes the nearer of the two: a faint fold, with a wrong point here and there. Here the two run into each other."""
    def middle(self, x, z):
        d, r = super().middle(x, z)
        on = np.flatnonzero((x < self.rear + .60) & (z > 1.35) & (d < -.01))
        if not len(on):
            return d, r
        u, v, own = x[on], z[on], d[on]
        up, back = self._to(u, v, True), self._to(u, v, False)                                   # to the roof, to the rear, each as if the other were not there
        first, other = np.maximum(up, back), np.minimum(up, back)
        k = np.clip(-first * .6, .001, .09)
        h = np.clip(1 - (first - other) / k, 0, 1)
        d = d.copy()
        d[on] = np.where(np.abs(first - own) < .03, first, own) + h * h * k / 4
        return d, r

    def _to(self, x, z, roof):
        c = self.C[(self.C[:, 0] < self.rear + .95) & (self.C[:, 1] > .95)]
        n = self.n[(self.C[:, 0] < self.rear + .95) & (self.C[:, 1] > .95)]
        mine = (n[:, 1] > .72) if roof else (n[:, 1] <= .72)
        c, n = c[mine], n[mine]
        i = np.concatenate([((x[a:a + 4000, None] - c[None, :, 0]) ** 2 + (z[a:a + 4000, None] - c[None, :, 1]) ** 2).argmin(1) for a in range(0, len(x), 4000)])
        return (x - c[i, 0]) * n[i, 0] + (z - c[i, 1]) * n[i, 1]


@lru_cache(None)
def form(which: str) -> Form:
    """The skin of a face, from its lower edge to the top of the roof."""
    if which == "split":
        nose = [(.80, -.15, .05), (.830, .25, .05), (.857, .375, .05), (.885, .45, .06), (.898, .58, .07), (.898, .72, .07), (.884, .87, .07), (.857, 1.00, .07), (.818, 1.125, .07), (.777, 1.215, .06), (.742, 1.288, .05), (.630, 1.482, .05), (.523, 1.668, .05), (.500, 1.712, .06, .012)]
        roof = [(.455, 1.764, .10), (.33, 1.826, .12), (.10, 1.874, .13), (-.30, 1.904, .13), (-.90, 1.915, .13), (-1.60, 1.908, .13), (-2.15, 1.882, .17), (-2.60, 1.828, .24), (-2.86, 1.768, .24), (-2.945, 1.725, .24, .014)]
        rear = [(-2.985, 1.640, .24), (-3.035, 1.45, .24), (-3.080, 1.25, .26), (-3.108, 1.05, .27), (-3.123, .85, .27), (-3.125, .65, .27), (-3.115, .50, .26), (-3.090, .40, .24), (-3.070, .20, .24), (-3.060, -.15, .24)]
        low = [(0, 0), (.20, .010), (.40, .044), (.51, .082), (.60, .138), (.68, .218), (.74, .310), (.79, .420), (.83, .56), (.86, .75)]
        mid = [(0, 0), (.20, .012), (.40, .050), (.51, .088), (.60, .142), (.68, .222), (.74, .320), (.78, .43), (.82, .60)]
        head = [(0, 0), (.20, .015), (.40, .062), (.50, .100), (.58, .147), (.64, .200), (.70, .29), (.74, .42), (.78, .6)]
        half = [(-.2, .770), (.20, .780), (.36, .800), (.42, .828), (.55, .848), (.72, .855), (.95, .853), (1.10, .847), (1.178, .842), (1.27, .817), (1.45, .780), (1.63, .741), (1.705, .725), (1.80, .705), (1.95, .67)]
        return Shoulder(nose + roof + rear, [(.70, low), (1.12, mid), (1.62, head)], half, ((-9, 0), (9, 0)), (1.66, .13), stern=.05)
    nose = [(.85, -.15, .05), (.878, .25, .05), (.907, .400, .05), (.945, .47, .06), (.972, .60, .07), (.985, .76, .07), (.982, .92, .07), (.970, 1.04, .06), (.952, 1.110, .05, .010), (.905, 1.150, .05, .012), (.832, 1.188, .05), (.795, 1.225, .05, .02), (.690, 1.440, .05), (.582, 1.660, .05), (.553, 1.722, .06, .014)]
    roof = [(.50, 1.775, .10), (.36, 1.848, .12), (.12, 1.898, .13), (-.30, 1.920, .13), (-.90, 1.929, .13), (-1.70, 1.924, .13), (-2.30, 1.898, .17), (-2.76, 1.845, .24), (-3.02, 1.785, .24), (-3.095, 1.748, .24, .014)]
    rear = [(-3.125, 1.670, .24), (-3.175, 1.48, .24), (-3.220, 1.28, .26), (-3.250, 1.10, .27), (-3.270, .90, .27), (-3.275, .70, .27), (-3.262, .54, .26), (-3.235, .44, .24), (-3.212, .20, .24), (-3.200, -.15, .24)]
    low = [(0, 0), (.20, .005), (.40, .022), (.52, .045), (.62, .080), (.68, .122), (.73, .19), (.765, .36), (.795, .57), (.822, .73), (.86, 1.1)]
    mid = [(0, 0), (.20, .006), (.40, .028), (.52, .055), (.62, .092), (.68, .135), (.725, .19), (.76, .31), (.79, .48), (.82, .66), (.86, 1.0)]
    sill = [(0, 0), (.20, .005), (.40, .022), (.52, .042), (.62, .066), (.70, .094), (.745, .118), (.77, .17), (.80, .32), (.83, .50)]                        # the windscreen: wrapped round evenly, its upright edges far out
    head = [(0, 0), (.20, .005), (.40, .022), (.52, .043), (.60, .068), (.645, .096), (.68, .142), (.71, .222), (.74, .36)]
    half = [(-.2, .770), (.20, .785), (.39, .806), (.45, .830), (.57, .850), (.75, .857), (.95, .857), (1.12, .853), (1.195, .848), (1.29, .826), (1.45, .793), (1.66, .748), (1.730, .733), (1.82, .710), (1.95, .67)]
    return Shoulder(nose + roof + rear, [(.72, low), (1.15, mid), (1.30, sill), (1.64, head)], half, ((-9, 0), (-.45, 0), (-.10, .004), (.10, .012), (.25, .024), (.40, .040), (.60, .062), (.80, .085), (1.0, .110)), (1.68, .13), stern=.05)
