"""1018w4 measurements. Run from either checkout, PYTHONPATH=. plus the folder containing checker.py from 1023g."""
import json
import runpy
import sys
import time
from pathlib import Path

from fresing_render.core import building as B, building_gen as G, building_draw as D, building_rows as R
from fresing_render.core import building_pieces as P
from fresing_render.core.building_pieces import life

STYLES = ('nl_thirties', 'gb_thirties', 'it_old_town', 'plain')
KINDS = ('row', 'row', 'shop', 'shop', 'row', 'shop', 'flats', 'row', 'shop', 'row')


def mixed(i):
    b = G.make(KINDS[i % 10], 1000+i, STYLES[i//10 % 4])
    if i % 10 in (3, 5):
        b.plot = {'front': 4.5, 'fence': 'none'}
    return b


def front(b):
    return life.numbered(b, B.number_of(b)) if hasattr(life, 'numbered') else b


def inspect():
    import bpy  # Load mathutils before importing the checker.
    import checker
    m = runpy.run_path(str(Path(__file__).parents[1] / 'm/check.py'))
    for i, b in enumerate([*m['buildings'](), *(mixed(j) for j in range(200) if KINDS[j % 10] == 'shop')]):
        for level in ('full', 'close'):
            d = D.draw(front(b), level)
            faults = checker.inspect(list(m['parts'](d)))
            for f in faults:
                print(i, level, f.kind, f.names, f.point, flush=True)
            if d.said:
                print(i, level, d.said, flush=True)
        print('checked', i, flush=True)


def area(m):
    return sum(getattr(m, k).nbytes for k in m.KEYS if getattr(m, k) is not None)/2**20


def describe(p, families):
    key, pack = p.key, p.pack
    if key[0] == "life/terrace":
        plan = key[5] if len(key) > 5 else 0
        families["terrace"].add(plan)
        if plan == 0:
            families["roof"].add("eight")
            families["set"].add("pedestal")
        else:
            if plan in (3, 5, 6) and not key[8]:
                families["roof"].add(key[7])
            if plan == 2:
                families["set"].add("counter")
            else:
                families["set"].add((1, 3)[key[6]%2] if plan == 3 else key[6])
        return
    if key[0].startswith("life/") or len(key) < 9 or not isinstance(key[4], str):
        return
    if key[0] not in ("shop", "door", "window", "balcony"):
        return
    words = json.loads(key[4])
    seed = key[-1][0] if len(key) > 9 else 0
    if P.WHAT["awning"] in pack.tag:
        shade = words.get("shade", "drop" if key[1]<1.65 or seed % 4 == 1 else "folding")
        if "shade" not in words and key[0] == "window" and seed % 3 == 1:
            shade = "roller"
        families["shade"].add(shade)
    if key[0] != "shop":
        return
    head = words.get("head", "flat")
    if words.get("opens") == "leaf" or head != "flat" and key[6] < .35:
        families["shop"].add(head+" door")
        return
    from fresing_render.core.building_pieces import shops
    form = shops.section(words, key[1], key[6]) if hasattr(shops, "section") else "plain"
    foot = min(key[2]*.2, .45-key[6])
    if form == "plain":
        form = "clear" if foot <= .05 else "panel" if foot > .25 else "foot"
    families["shop"].add(form)
    if P.WHAT["shutter"] in pack.tag:
        families["security"].add("boxed" if "security" in words else "roll")
    stock = words.get("stock", "books" if seed%2 else "bread")
    clear = key[1]
    if form == "centre":
        a = clear/2-.49
        clear = a-min(.19, a*.46)
    if form == "lobby":
        clear -= 1.015
    if stock != "paper" and clear >= .542:
        families["stock"].add(stock)
        families["display"].add({"pastry":"domes", "produce":"bins", "piles":"cubes", "clothes":"rail"}.get(stock, "rack"))


def walk():
    from collections import defaultdict
    families = defaultdict(set)
    resident = {}
    own = shared = size = 0
    total = 0
    P._kept.clear()
    occupied = []
    for i in range(200):
        b = front(mixed(i))
        start = time.process_time()
        d = D.draw(b, "close")
        total += time.process_time()-start
        own = max(own, d.mesh.triangles())
        if d.said:
            print("warning", i, d.said)
        for p in d.puts:
            if not d.slots[p.tag//P.STEP].startswith("main/0/"):
                continue
            if p.key[0].startswith("life/") or p.key[0]=="shop" or P.WHAT["awning"] in p.pack.tag:
                shared, size = max(shared, p.pack.triangles()), max(size, area(p.pack))
                resident[p.key] = area(p.pack)
            describe(p, families)
            if p.key[0] == "life/terrace":
                occupied.append((i, p.key[5:]))
        if i%10 == 9:
            print(i+1, own, shared, round(size, 3), round(sum(resident.values()), 3), round(total, 3), flush=True)
        if i in (39, 199):
            print(dict(families), flush=True)
            print("terraces", occupied, flush=True)


def streets():
    from fresing_render.core import building_styles as ST
    for style, kind in zip((*STYLES, 'plain', 'it_old_town'), ('row', 'semi', 'row', 'row', 'shop', 'shop')):
        street = R.street([(0, 0), (3000, 0)], 1018, {kind:1}, {style:1}, width=9, sides=(1,))
        actions, forms, requests, shades = set(), set(), set(), set()
        for i, raw in enumerate(street.buildings[:200]):
            b = front(raw)
            for o in B.openings(b, b.parts[0], 0):
                words = ST.piece(b, o.letter)
                if o.kind == "shop":
                    head = words.get("head", "flat")
                    action = words.get("opens", "fixed"), head
                    actions.add(action)
                    form = "plain"
                    if hasattr(life, "numbered") and action[0] != "leaf":
                        from fresing_render.core.building_pieces.shops import section
                        form = section(words, round((o.u1-o.u0)*20)/20, round((o.z0+.0249)*20)/20)
                    forms.add((action, form))
                if words.get("over") == "awning":
                    requests.add("awning")
                    shades.add(words.get("shade", "awning"))
            if i in (39, 199):
                print(style, kind, i+1, len(actions), len(forms), len(requests), len(shades), flush=True)


def compare(before, after):
    """Count like faults once per occurrence, irrespective of face ordering and contact point."""
    import re
    from collections import Counter

    def rows(path):
        result = Counter()
        done = set()
        for line in Path(path).read_text().splitlines():
            if line.startswith("checked"):
                done.add(int(line.split()[1]))
                continue
            index, level, kind, rest = line.split(maxsplit=3)
            result[(int(index), level, kind, tuple(sorted(re.findall("'([^']+)'", rest))))] += 1
        assert done == set(range(120))
        return result

    old, new = rows(before), rows(after)
    print(sum(old.values()), sum(new.values()), "new", new-old)
    assert not (new-old)


def panes():
    """Charge the window body to w4 as well, even for an unchanged shop leaf.

    Draw only the shop openings with standard clearances. The extra stock, shades,
    street furniture and service parts all live on shared meshes.
    """
    from fresing_render.core import building_styles as ST
    count = most = mb = 0
    for i in range(200):
        b = front(mixed(i))
        total = size = 0
        for p in b.parts:
            for j in range(len(p.walls)):
                for o in B.openings(b, p, j):
                    if o.kind != "shop":
                        continue
                    words = ST.piece(b, o.letter)
                    piece = P.opening("shop", round((o.u1-o.u0)*20)/20, round((o.z1-o.z0)*20)/20,
                                      P.CLOSE, words, floor=round(o.z0*20)/20)[1]
                    count += 1
                    total += piece.body.triangles()
                    size += area(piece.body)
        most, mb = max(most, total), max(mb, size)
    print("openings", count, "max per building", most, "triangles", mb, "MiB")


if __name__ == "__main__":
    if "inspect" in sys.argv:
        inspect()
    elif "compare" in sys.argv:
        compare(*sys.argv[2:])
    elif "panes" in sys.argv:
        panes()
    elif "streets" in sys.argv:
        streets()
    else:
        walk()
