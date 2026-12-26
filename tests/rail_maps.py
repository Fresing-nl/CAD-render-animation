"""Little invented railway maps for the tests of ``core/real_rails.py`` (task 0906a): draw one with ``new()`` (the ``Map`` of
``tools/make_test_places.py``), read it with ``rails(m)`` (the tracks alone) or ``place(m)`` (the whole place)."""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import make_test_places as MP  # noqa: E402
import make_test_rails as T  # noqa: E402

from fresing_render.core import geo  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_rails as RR  # noqa: E402
from fresing_render.core import terrain as TT  # noqa: E402

RAIL = dict(railway="rail", gauge=1435)


def new():
    return MP._new(1)


def read(m):
    return M.read(json.dumps(m if isinstance(m, dict) else m.data(T.LAT, T.LON)).encode())


def sorted_things(m, change=None) -> dict:
    """kind -> [(thing, its points in metres)], as the place's maker sorts them."""
    xy = RP._xy_all(m, geo.Local(T.LAT, T.LON))
    by = defaultdict(list)
    for th in (change(list(m.things)) if change else m.things):
        a = xy[id(th)]
        by[th.kind].append((th, a[0] if th.points is not None else a[:len(th.rings)]))
    return by


def rails(m, side: float = 1000.0, country: str | None = "NL", port=None, change=None) -> RR.Rails:
    by = sorted_things(read(m), change)
    return RR.make(by["rail"], by["rail_point"], RP.rect_of(side, side), T.LAT, T.LON, country, port, by["road"], by["rail_old"])


def ground(side: float, height):
    """The terrain's heights for a function ``height(X, Y)``."""
    t = TT.Terrain.new(side, side, 1.0, (0.0, 0.0))
    return height(*t.grid((slice(0, t.base.shape[0]), slice(0, t.base.shape[1]))))


def place(m, side: float = 1000.0, height=None, country: str | None = "NL", with_rails: bool = True) -> RP.Place:
    return RP.make(read(m), T.LAT, T.LON, side, ground=None if height is None else ground(side, height), rails=with_rails,
                   country=country)


def sample(name: str, with_rails: bool = True) -> RP.Place:
    data = json.loads((T.FOLDER / f"{name}.json").read_text(encoding="utf-8"))
    return place(data, T.SIZE[name], lambda x, y: T.ground(name, x, y), "DE" if name == "yard" else "NL", with_rails)


def ground_of(m, side: float, height):
    """The heights on the points the place's own terrain has (a big square has wider ones)."""
    t = RP._Maker(m, T.LAT, T.LON, side, side, None, None, None, False, None, None, False, None).t
    return height(*t.grid((slice(0, t.base.shape[0]), slice(0, t.base.shape[1]))))
