"""1018u. Daylight pairs. Run from the project root using PYTHONPATH=.:tools and Blender's Python module."""
import sys
from pathlib import Path

import building_picture as P
from fresing_render.core import building_gen as G, building_rows as R, building_shape as S
from fresing_render.blender import buildings as BL

# Style, kind, seed, height of the detail in the 3 m picture.
VIEWS = [
    ("nl_seventies", "row", 9, 2), ("nl_today", "row", 4, 2), ("gb_byelaw", "row", 1, 2),
    ("it_old_town", "row", 6, 3), ("es_andalucia", "row", 0, 4), ("pt_azulejo", "row", 1, 4),
    ("town_campus", "office", 6, 3), ("town_gallery", "gallery", 6, 4), ("town_ribbon", "office", 6, 4),
    ("field_shed", "cart_shed", 29, 1.8), ("coast_light", "lighthouse", 1, 2),
    ("round_store", "silo", 37, 1.7), ("liquid_store", "silo", 17, 1.7),
    ("sheet_depot", "industry", 17, 2.4), ("quay_office", "office", 17, 4.5),
]


def pictures(folder, style, kind, seed, detail):
    sc = P.scene(544, 384, 4)
    sc.cycles.max_bounces = 3
    sc.cycles.transparent_max_bounces = 5
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    sc.render.use_persistent_data = True
    b = G.make(kind, seed, style)
    p = b.parts[0]
    x0, y0, x1, y1 = S.bbox(p.outline)
    mid = (x0 + x1) / 2
    focus = {"town_gallery": x0 + .5, "sheet_depot": x1 - 4, "round_store": mid,
             "field_shed": x0 + 5, "town_ribbon": x1 - 1}.get(style, mid)
    h = sum(p.heights)
    y = 6 + b.plot['front']
    b.at = (0, y)
    BL.add(b, 'close')
    P.ground(sc, 8, 2, kind in ('row', 'gallery'))
    P.sky(sc)
    for name, distance, height, lens in [('12m', 12, min(5.5, .47*h), 26), ('3m', 3, detail, 24)]:
        P.camera(sc, (focus + distance*.22, y-distance, height-.6), (focus, y, height), lens)
        P.render(sc, str(folder / f'{style}-{name}.png'))
    if kind == 'row':
        # The street uses real neighbours, including paired roofs and party walls.
        sc = P.scene(544, 384, 4)
        P.ground(sc, 8, 2)
        street = R.row(seed, kind, style, count=6)
        for house in street:
            house.at = (house.at[0], house.at[1]+y)
            BL.add(house, 'full')
        mid = street[len(street)//2].at[0]
        P.sky(sc)
    else:
        for j in (-1, 1):
            other = G.make(kind, seed+j, style)
            other.at = (j*(max(x for part in b.parts + other.parts for x, _ in part.outline)+max(5, h*.4)), y)
            BL.add(other, 'full')
        mid = max(x for part in b.parts for x, _ in part.outline)/2
    far = 17 if kind == 'row' else max(22, h*1.65, mid*1.7)
    P.camera(sc, (mid+far*.76, y-far, max(2.6, .48*h)), (mid, y+2, .43*h), 30)
    P.render(sc, str(folder / f'{style}-street.png'))


if __name__ == '__main__':
    folder = Path(sys.argv[1]).absolute()
    folder.mkdir(parents=True, exist_ok=True)
    for view in VIEWS:
        if len(sys.argv) == 2 or view[0] in sys.argv[2:]:
            pictures(folder, *view)
