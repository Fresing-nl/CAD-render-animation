"""The loader on steel tracks (task 0891f, round 2), 17 and 22 t. Sizes: ``tasks/0891/REF-crawler-loader.md``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts._kit import back_of
from ..machine_parts.crawler_arms import A, B, YA


def s(wheelbase, width, top, tw):
    r = round(.50 * wheelbase / 2.58, 3)
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": tw, "r2": r, "w2": tw}


SIZES = (Klass("17", "17 t", 3.9, s(2.45, 2.30, 3.162, .56), 1), Klass("22", "22 t", 5.0, s(2.58, 2.39, 3.33, .56), 2))
TOOLS = ("bucket", "forks", "clamp_bale", "pipe_grab", "jib", "hook", "plough")


def plan(g) -> Plan:
    k, W, r = g.wheelbase / 2.58, g.width, g.r1
    X = lambda x: x * k                                               # noqa: E731
    y = min(YA * k, W / 2 - g.w1 - .125 * k)
    return Plan(round(X(-4.32), 4), round(X(-.10), 4), .43 * k, 1.665 * k, 2.25 * k, (X(-1.90), 0.0), (1.30 * k, 1.50 * k), (X(A[0]), 0.0, A[1] * k), 2 * y, X(B[0]) + .13 * k + back_of(g),
                mounts={"back": Mount((X(-4.29), 0.0, 1.55 * k), (-1, 0, 0), .40 * k), "hood": Mount((X(-2.55), 0.0, 2.175 * k), (0, 0, 1), .30 * k)},
                solids=((X(-2.58) - r, X(.5), W / 2, 0.0, 2 * r, False), (X(-2.65), X(-1.25), .70 * k, 1.68 * k, g.top, False), (X(-4.32), X(-2.2), .82 * k, 1.0 * k, 2.2 * k, False)))


MODULE = Machine("crawler_loader", "Loader on steel tracks", None, kind=("crawler_loader", "Loader on steel tracks"), sizes=SIZES, plan=plan, steers=("skid",), tyres=("foam",), offered=False,
                 has={"body": ("crawler_body",), "drive": ("diesel",), "run": ("crawler_tracks",), "place": ("crawler_cab",), "arm": ("crawler_lift",), "tool": TOOLS},
                 usual={"size": "22", "things": ("beacon",)}, colour="RAL 2011", about="Digs, pushes and loads where wheels would sink in.", often=.5,
                 starts={"crawler_loader_22t": ("Loader on steel tracks, 22 t", {"tool_teeth": "yes"}), "crawler_loader_17t": ("Loader on steel tracks, 17 t", {"size": "17", "tool_teeth": "yes"})})
