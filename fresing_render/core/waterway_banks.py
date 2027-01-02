"""1035g. Inland water from an ordered local map line. See tasks/1035/g-API.md.

The line, stations, levels and offsets are all in metres. Only the terrain
maker needs to know how the water is cut into a particular map.
"""
import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import locks, place_region
from .waterway_things import banks, details, land, swing, works as structures
from .waterway_things.mesh import Mesh

# Surface width, depth, freeboard, horizontal bank run, towpath, bank, air draft.
# Design defaults for pictures, never navigation. Sources and guesses in REF-g.
STYLES = {
    'ring': (24., 2.4, .72, 1.6, 2., 'reed', 4.),
    'polder': (3.4, .85, .44, .68, 0., 'willow', 1.4),
    'town': (15., 2.6, 1.42, 0., 2.5, 'brick', 3.2),
    'ship': (54., 5., 1.83, 0., 3., 'sheet', 7.),
    'narrow': (7., 1.3, .46, 0., 1.6, 'timber', 2.2),
    'french': (16., 2.2, .9, 1.23, 2.4, 'stone', 3.7),
    'venice': (10., 2., .92, 0., 1.9, 'brick', 2.7),
    'drain': (4., .58, 1.29, 1.5, 0., 'concrete', 1.6),
    'irrigation': (2.5, .82, .58, .48, 0., 'gabion', 1.),
    'rice': (1.45, .35, .29, .41, 0., 'crumble', .6),
    'river': (12., 4., .76, 1.8, 0., 'crumble', 3.),
    'stream': (2., .4, .36, .91, 0., 'reed', 1.),
}
# Approximate beam, model bed depth, bridge clearance, chamber.
CEMT = {
    'I': (5.05, 2.5, 3.7, 'barge'), 'II': (6.6, 3., 4., 'ship'),
    'III': (8.2, 3., 4.5, 'ship'), 'IV': (9.5, 3.3, 5.25, 'ship'),
    'VA': (11.4, 4.8, 7., 'ship'), 'VB': (11.4, 4.8, 7., 'convoy'),
    'VIA': (22.8, 5., 7., 'convoy'), 'VIB': (22.8, 5., 9.1, 'convoy'),
    'VIC': (22.8, 5., 9.1, 'convoy'), 'VII': (34.2, 5., 9.1, 'convoy'),
}
BANKS = {row[5] for row in STYLES.values()} | {'asphalt'}
CROSSING = {'lock', 'flood_gate', 'sluice', 'siphon'} | structures.CUTS.keys() | structures.CROSSINGS.keys()


def _metres(value, limit=2000):
    m = re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*(m|ft|cm|\x27)?\s*', str(value).lower())
    if m:
        n = float(m[1].replace(',', '.')) * {'ft': .3048, "'": .3048, 'cm': .01}.get(m[2], 1)
        if .05 <= n <= limit:
            return n
    return None


@dataclass(frozen=True)
class Section:
    style: str
    width: float
    depth: float
    freeboard: float
    run: float
    path: float
    bank: str
    height: float
    fairway: float
    size: str
    cemt: str
    guesses: tuple
    setup: int = 2


def section(tags, country='', style=None, year=None):
    """Assume nothing regional for a country borrowing another country's house style."""
    date = str(tags.get('start_date', ''))[:4]
    if date.isdecimal() and int(date):
        year = int(date)
    region = place_region.for_country(country, year)
    code = region['country']
    way = tags.get('waterway', 'canal')
    c = str(tags.get('CEMT', tags.get('cemt', tags.get('waterway:class', '')))).upper()
    c = c.replace('CEMT', '').replace(' ', '')
    c = {'1': 'I', '2': 'II', '3': 'III', '4': 'IV', '5': 'VA', '5A': 'VA', '5B': 'VB',
         '6': 'VIA', '6A': 'VIA', '6B': 'VIB', '6C': 'VIC', '7': 'VII', 'V': 'VA', 'VI': 'VIA'}.get(c, c)
    guesses = ['freeboard', 'run', 'path', 'size', 'fairway']
    if not style and tags.get('style') in STYLES:
        style = tags['style']
    if not style:
        guesses.append('style')
        if tags.get('crop') == 'rice':
            style = 'rice'
        elif tags.get('usage') == 'irrigation':
            style = 'irrigation'
        elif way in ('river', 'stream', 'drain', 'ditch'):
            style = 'polder' if way == 'ditch' else way
        elif (c in CEMT and c != 'I') or tags.get('boat') == 'ship':
            style = 'ship'
        elif tags.get('canal') == 'urban' or tags.get('landuse') == 'residential':
            style = 'venice' if code == 'IT' and tags.get('tidal') == 'yes' else 'town'
        elif code == 'NL' and year and year < 1850 and tags.get('usage') != 'drainage':
            style = 'town'
        else:
            style = {'NL': 'ring', 'GB': 'narrow', 'FR': 'french'}.get(code, 'town')
    if style not in STYLES:
        raise ValueError('Choose a known waterway style.')
    width, depth, free, run, path, bank, height = STYLES[style]
    size = {'ship': 'ship', 'narrow': 'narrow'}.get(style, 'barge')
    beam = None
    if c in CEMT:
        beam, depth, height, size = CEMT[c]
        width = beam*3.5
    else:
        c = ''
    dims = []
    for key, default, limit in (('width', width, 2000), ('depth', depth, 100), ('maxheight:marine', height, 100)):
        n = _metres(tags.get(key), limit)
        if n is None:
            guesses.append(key)
        dims.append(n or default)
    width, depth, height = dims
    if year and style in ('ship', 'town', 'narrow', 'french', 'ring'):
        if year < 1900:
            bank = {'GB': 'timber', 'NL': 'brick', 'IT': 'brick'}.get(code, 'stone')
        elif style == 'ship' and code == 'NL' and 1950 <= year < 1990:
            bank = 'asphalt'
        elif year >= 1950 and style in ('town', 'ship'):
            bank = 'sheet' if code in ('NL', 'DE', 'BE') else 'concrete'
        run = free*1.6 if bank == 'asphalt' else 0.
    if str(tags.get('setup')) in ('1', '2', '3'):
        setup = int(tags['setup'])
    else:
        guesses.append('setup')
        setup = 1 if year and year < 1900 else 3 if style == 'ship' else 2
    if tags.get('bank') in BANKS:
        bank = tags['bank']
        run = 0 if bank in ('timber', 'brick', 'sheet', 'gabion') else run or free*1.5
    else:
        guesses.append('bank')
    return Section(style, width, depth, free, run, path, bank, height,
                   min(width, beam*1.4 if beam else width*.68), size, c, tuple(guesses), setup)


@dataclass
class Plan:
    section: Section
    pieces: list = field(default_factory=list)
    ends: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    states: dict = field(default_factory=dict)
    guesses: dict = field(default_factory=dict)
    trees: list = field(default_factory=list)
    sites: list = field(default_factory=list)
    pockets: list = field(default_factory=list)  # start, end, side, offsets from bank, water level
    reaches: list = field(default_factory=list)  # start m, end m, start z, end z

    def level(self, s):
        for a, b, hi, lo in self.reaches:
            if a <= s <= b:
                return hi if hi == lo else hi+(lo-hi)*(s-a)/(b-a)
        raise ValueError('The crossing lies outside the waterway.')

    def bridge(self, s, tags=None):
        h = _metres((tags or {}).get('maxheight:marine'), 100)
        level = self.level(s)
        return dict(level=level, width=self.section.fairway, height=h or self.section.height,
                    underside=level+(h or self.section.height),
                    guess=h is None and 'maxheight:marine' in self.section.guesses)


def _line(line):
    xy = np.asarray(line, dtype=float)
    if xy.ndim != 2 or xy.shape[1] != 2 or len(xy) < 2 or not np.isfinite(xy).all():
        raise ValueError('A waterway needs at least two finite local points.')
    xy = xy[np.r_[True, np.linalg.norm(np.diff(xy, axis=0), axis=1) > 1e-6]]
    delta = np.diff(xy, axis=0)
    distance = np.linalg.norm(delta, axis=1)
    if not len(distance) or distance.sum() > 200000:
        raise ValueError('Use a waterway of positive length up to 200 km.')
    along = delta/distance[:, None]
    left = np.column_stack((-along[:, 1], along[:, 0]))
    # Bisect bends. Limit the mitre so a sharp turn does not throw the bank across town.
    mid = left[1:]+left[:-1]
    if np.any((mid*mid).sum(axis=1) < 1e-10):
        raise ValueError('Split the waterway where it doubles back on itself.')
    mid /= np.maximum(.5, (mid*left[1:]).sum(axis=1))[:, None]
    return xy, np.r_[0., distance.cumsum()], np.vstack((left[0], mid, left[-1])), along


def _rounded(stations, xy, left, chambers):
    """Round each free corner on both offset lines with the same quadratic blend.

    Keep station numbers, tangents at each end and every chamber joint fixed.
    The bend itself only moves by a quarter of the tangent difference.
    """
    if len(stations) == 2:
        return stations, xy, left
    fixed = {w[k] for w in chambers for k in ('start', 'end')}
    samples = [stations[0]]
    centres, normals = [xy[0]], [left[0]]
    for i, s in enumerate(stations[1:-1], 1):
        radius = min(2., .36*(s-stations[i-1]), .36*(stations[i+1]-s))
        if s in fixed or radius < .05 or np.allclose(left[i-1:i+2], left[i]):
            samples.append(s)
            centres.append(xy[i])
            normals.append(left[i])
            continue
        t = np.linspace(0., 1., 17)[:, None]
        samples.extend(np.linspace(s-radius, s+radius, len(t)))
        for values, target in ((xy, centres), (left, normals)):
            before = (values[i-1]-values[i])*(radius/(s-stations[i-1]))
            after = (values[i+1]-values[i])*(radius/(stations[i+1]-s))
            target.extend(values[i]+before*(1-t)**2+after*t**2)
    return np.r_[samples, stations[-1]], np.vstack([*centres, xy[-1]]), np.vstack([*normals, left[-1]])


def _items(plan, items, stations, along, edits):
    works = []
    for source in items:
        ident = source['id']
        tags = source.get('tags', {})
        mapped = tags.get('waterway')
        kind = {'sluice_gate': 'sluice', 'floodgate': 'flood_gate'}.get(mapped, mapped)
        if tags.get('lock') == 'yes':
            kind = 'lock'
        item = dict(kind=kind, width=tags.get('width'), length=tags.get('length'),
                    drop=tags.get('lock:height', tags.get('height')))
        for key in ('layout', 'gate', 'gear', 'setup', 'ponds', 'slider'):
            if key in tags:
                item[key] = tags[key]
        item.update(source)
        item.update(edits.get(ident, {}))
        item['id'] = ident
        if item.get('deleted'):
            continue
        kind = item['kind']
        try:
            s = item['s'] = float(item['s'])
            item['setup'] = int(item.get('setup', plan.section.setup))
            item['slider'] = float(item.get('slider', 50))
            if item['setup'] not in (1, 2, 3) or not 0 <= item['slider'] <= 100:
                raise ValueError
            if kind == 'lock':
                length, width = locks.SIZES[item.get('size', plan.section.size)]
                if 'size' not in item and plan.section.cemt:
                    c = plan.section.cemt
                    # Upper vessel envelope (west of Elbe), then guessed working room.
                    length = locks.LENGTHS[c]
                    width = CEMT[c][0]+(.25 if c == 'I' else .6 if c in ('II','III','IV','VA','VB') else 1.2)
                if 'size' not in item:
                    plan.guesses[ident] = ('size',)
                for key, limit in (('length', 500), ('width', 50), ('drop', 30)):
                    if _metres(item[key], limit) is None:
                        plan.guesses[ident] = (*plan.guesses.get(ident, ()), key)
                item['length'] = _metres(item.get('length'), 500) or length
                item['width'] = _metres(item.get('width'), 50) or width
                item['drop'] = _metres(item.get('drop'), 30) or 2.
                if not 0 <= item['slider'] <= 100 or item['length'] < max(12., item['width']*2) or item['width'] < 2:
                    raise ValueError
                reserve = locks.configure(item)
                # Survey points along a straight wall are harmless, a corner is not.
                if any(s-reserve < k < s+reserve and np.dot(along[i], along[i+1]) < .999999
                       for i, k in enumerate(stations[1:-1])):
                    raise ValueError
            else:
                if kind in structures.CUTS or kind in structures.CROSSINGS:
                    reserve = structures.reserve(kind, item['setup'], plan.section)
                else:
                    reserve = details.KINDS[kind]
                if kind == 'weir':
                    item['drop'] = _metres(item.get('drop'), 30) or .6
                item['side'] = -1 if float(item.get('side', 1)) < 0 else 1
                if kind == 'kilometre':
                    item['km'] = int(item.get('km', s//1000))
                if plan.section.width < 1 and kind in ('pump', 'siphon', 'sluice', 'flood_gate'):
                    raise ValueError
                if plan.section.width < 2.5 and kind in ('buoy', 'dolphin', 'landing', 'berth', 'ramp'):
                    raise ValueError
            if not reserve <= s <= stations[-1]-reserve:
                raise ValueError
        except (ValueError, KeyError, TypeError, OverflowError):
            plan.notes.append(f'{ident} left out. Check kind, size and space on a straight reach.')
            continue
        item.update(start=s-reserve, end=s+reserve)
        works.append(item)
    # Reserve locks first. Stable even if map elements arrive in a different order.
    accepted = []
    for w in sorted(works, key=lambda it: (it['kind'] != 'lock', it['s'], it['id'])):
        if any(it['id'] == w['id'] or (it['start'] < w['end'] and w['start'] < it['end'] and
               (it['kind'] in CROSSING or w['kind'] in CROSSING or it['side'] == w['side'])) for it in accepted):
            plan.notes.append(f"{w['id']} left out. Its space or name is taken.")
        else:
            accepted.append(w)
    return sorted(accepted, key=lambda it: it['s'])


def build(name, line, tags, *, country='', year=None, style=None, level=0., fall=0., items=(),
          seed=1, month=6, detail='normal', edits=None):
    """One named waterway. See g-API.md for item fields, limits and persistent overrides."""
    edits = edits or {}
    own = edits.get(name, {})
    tags = {**tags, **own}
    detail = own.get('detail', detail)
    items = [*items, *own.get('items', ())]
    plan = Plan(section(tags, country, own.get('style', style), year))
    if own.get('deleted'):
        return plan
    xy, stations, left, along = _line(own.get('line', line))
    level = float(own.get('level', level))
    if detail not in ('near', 'normal', 'far') or not math.isfinite(level) or not math.isfinite(fall) or fall < 0:
        raise ValueError('Check detail, water level and downstream fall.')
    plan.guesses[name] = plan.section.guesses
    works = _items(plan, items, stations, along, edits)
    chambers = [w for w in works if w['kind'] == 'lock' or w['kind'] in structures.CUTS]
    # A distant bend must not shear a rectangular chamber. Insert square
    # sections at both ends, where the normal bank strips meet the wings.
    if chambers:
        extra = sorted({w[k] for w in chambers for k in ('start', 'end')} - set(stations))
        if extra:
            axis = np.sort(np.r_[stations, extra])
            points = np.column_stack([np.interp(axis, stations, col) for col in xy.T])
            xy, stations, left, along = _line(points)
    free = stations[-1]-sum(w['end']-w['start'] for w in chambers)
    slope = fall/free if free > 0 and tags.get('waterway') in ('river', 'stream') else 0
    shapes = []

    def make(key):
        m = Mesh(key)
        shapes.append(m)
        return m

    cursor = 0.
    key = 'start'
    blocked = [(w['start'], w['end']) for w in works]
    landscaped = any(w['kind'] in ('lock','swing_bridge') for w in works)
    for w in [*chambers, None]:
        end = w['start'] if w else stations[-1]
        z = level-slope*(end-cursor)
        if end > cursor:
            plan.reaches.append((cursor, end, level, z))
            banks.reach(lambda part: make(f'{name}/{key}/{part}'), plan.section, cursor, end, plan.level,
                        stations, f'{seed}/{name}/{key}', detail, blocked)
            if landscaped:
                land.approach(plan, lambda part: make(f'{name}/{key}/{part}'), plan.section, cursor, end,
                              plan.level, blocked, detail, month)
        if w is None:
            break
        key = w['id']
        if w['kind'] in structures.CUTS:
            structures.cut(make(key), w, plan.section, z, detail)
            if w['kind'] in ('basin', 'marina', 'boathouse'):
                offsets = [structures.pocket(w['kind'], w['setup'], i/128) for i in range(129)]
                plan.pockets.append((end, w['end'], w['side'], offsets, z))
            level = z-w['drop'] if w['kind'] == 'weir' else z
            if w['kind'] == 'weir':
                plan.reaches.extend([(end, w['s']-.5, z, z), (w['s']-.5, w['s']+1, z, level),
                                     (w['s']+1, w['end'], level, level)])
            else:
                plan.reaches.append((end, w['end'], z, level))
            cursor = w['end']
            continue
        state = locks.cycle(z, z-w['drop'], w['slider'])
        plan.states[key] = state
        locks.draw(lambda part: make(f'{key}/{part}'), w, plan.section, state, detail, plan.reaches)
        land.lock(plan, lambda part: make(f'{key}/{part}'), w, state, detail, month)
        cursor, level = w['end'], state.low

    for item in works:
        if item['kind'] == 'swing_bridge':
            swing.draw(lambda part: make(item['id']+('/'+part if part else '')),
                       item, plan.section, plan.level(item['s']), detail)
        elif item['kind'] in structures.CROSSINGS:
            structures.crossing(make(item['id']), item, plan.section, plan.level(item['s']), detail)
        elif item['kind'] != 'lock' and item['kind'] not in structures.CUTS:
            details.draw(make(item['id']), item, plan.section, plan.level(item['s']), detail)
    if detail == 'near':
        stations, xy, left = _rounded(stations, xy, left, chambers)
    if plan.trees:
        feet = Mesh('feet', [row['place'] for row in plan.trees])
        feet.place(stations, xy, left, {})
        for row, point in zip(plan.trees, feet.vertices):
            row['place'] = point.tolist()
    for m in shapes:
        edit = edits.get(m.name, {})
        if m.faces and not edit.get('deleted'):
            m.place(stations, xy, left, edit)
            plan.pieces.append(m)
    for i, sign in ((0, -1), (-1, 1)):
        direction = tuple(sign*along[i])
        width = plan.section.width
        line = [tuple(xy[i]+j*width*left[i]) for j in (-.5, .5)]
        plan.ends.append(dict(line=line, level=plan.level(stations[i]), width=width, cross_fall=0.,
                              direction=direction, surface='water'))
    return plan
