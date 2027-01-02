"""Drawing estimates for a generated place. No wall clock, forecast or random seed."""
from dataclasses import dataclass
from math import cos, pi

import numpy as np

PLOTS = "season_plot"
# Linear reflectances. Bare earth, seed rows, green cereal, standing grain, straw.
FIELDS = ((.105,.056,.028), (.126,.098,.039), (.082,.175,.028), (.44,.286,.073), (.235,.154,.064))


def _ramp(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


@dataclass(frozen=True)
class Year:
    leaves: float
    spring: float
    autumn: float
    flowers: float
    snow: float
    aspect: float
    water: float
    dry: float
    crop: int
    field: tuple


def year(latitude, month, day=21, height=0.):
    """Shift the growing season by half a year in the south. At high latitudes
    and in the hills spring is later AND autumn earlier, not a calendar offset.
    """
    if not 1 <= month <= 12:
        raise ValueError("Choose a month from 1 to 12")
    m = (month-1 + (6 if latitude < 0 else 0)) % 12 + 1 + (day-15)/31
    cold = abs(latitude) + max(0., height)/145
    delay = max(-1., min(2., (cold-52)/8))
    temperate = _ramp((cold-22)/20)
    opening = _ramp((m-3.35-delay)/1.55)
    fall = _ramp((m-9.43+.65*delay)/1.88)
    leaves = 1-temperate*(1-opening*(1-fall))
    spring = temperate*opening*(1-_ramp((m-5-delay)/1.3))
    autumn = temperate*_ramp((m-8.8+.65*delay)/1.45)*(1-_ramp((m-11)/1.2))
    flowers = (1-temperate) + temperate*opening*(1-_ramp((m-7.25+.4*delay)/1.6))
    winter = cos((m-1.25)*pi/6)
    snow = _ramp((cold-41-17*(1-winter))/14)
    water = .115*temperate*cos((m-3)*pi/6)
    dry = temperate*max(_ramp((winter+.1)/.9), _ramp((m-7)/2)*(1-_ramp(m-10))*.72)
    # Interpolate for the weeks either side of sowing, ripening and harvest.
    times = (3.3+delay, 4.65+delay, 7.1+.45*delay, 8.55+.28*delay, 10.7)
    field = np.array(FIELDS[0])
    crop = 0
    for i, at in enumerate(times, 1):
        share = _ramp((m-at+.48)/.96)
        if share >= .5:
            crop = i % 5
        field += share*(FIELDS[i % 5]-field)
    return Year(leaves, spring, autumn, flowers, snow, 1 if latitude >= 0 else -1,
                water, dry, crop, tuple(field))


def plots(pl, things=()):
    """One terrain channel for seasonal ownership. Zero is reserved for hand paint."""
    from . import geo, place_land, real_place, real_shapes
    t, data = pl.terrain, pl.raw.map
    mask = t.channel(PLOTS)
    mask[:] = .35
    if data is not None:
        grid = real_shapes.Grid.of(t)
        xy = real_place._xy_all(data, geo.Local(pl.lat, pl.lon))
        for th in data.of("land"):
            if not th.is_area or th.what not in ("farmland", "wood", "forest"):
                continue
            rings = place_land._outlines(th, xy[id(th)], grid.rect)
            if rings:
                r, c, inside = real_shapes.fill(grid, rings)
                mask[r, c][inside] = 1 if th.what == "farmland" else .65
    # Fallen leaves collect around single street trees as well as in woods.
    for obj in things:
        if obj.shape[:1] == ("plant",) and obj.high > 3:
            x,y = obj.at[:2]
            radius = min(obj.high*.33, 5.)
            win = t.window(x-radius,y-radius,x+radius,y+radius)
            if win is not None:
                X,Y = t.grid(win)
                mask[win][(X-x)**2+(Y-y)**2 < radius**2] = .65
    # Pavement takes snow but never crops or grass.
    green = sum(s for s, slot in zip(t.shares, t.slots) if slot.kind in ("grass", "mud"))
    mask[green < .25] = .12
