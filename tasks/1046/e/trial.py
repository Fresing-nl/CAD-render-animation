"""Invented street, independently drawn elevations and answer key. Run with the project's Python."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
KEY = [
    (3, 4, 2, "left", "brick", "red", "gable", "dark", 2, False),
    (2, 3, 2, "centre", "render", "yellow", "hip", "red", 0, True),
    (4, 3, 3, "right", "render", "blue", "flat", "dark", 0, False),
    (3, 5, 2, "centre", "brick", "brown", "gable", "red", 3, True),
    (2, 4, 3, "left", "render", "white", "hip", "dark", 0, False),
    (3, 3, 2, "right", "brick", "yellow", "gable", "red", 1, False),
    (4, 4, 2, "left", "render", "red", "flat", "dark", 0, True),
    (2, 2, 2, "centre", "brick", "brown", "gable", "dark", 1, False),
    (3, 4, 3, "right", "render", "cream", "hip", "red", 0, False),
    (3, 3, 2, "centre", "brick", "red", "gable", "dark", 2, True),
]
COLOURS = dict(red='#ac4935', brown='#704737', yellow='#e5b856', blue='#6896bc', white='#f9f8ef',
               cream='#e8d5aa', dark='#3a404a', grey='#979695', black='#2d3135')


def drawing(rows, name, title):
    img = Image.new("RGB", (1600, 382), "#edf2f3")
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    d.text((32, 18), title, "#1f3944", font)
    d.rectangle((0, 328, 1600, 382), "#18313e")
    for i, (n, up, ground, door, wall, colour, roof, cap, count, shop) in enumerate(rows):
        x = 33 + i*154
        y = 328 - n*52
        d.text((x+71, 355), str(i+1), "white", font, anchor="mm")
        d.rectangle((x,y,x+142,327), COLOURS.get(colour,'#bab9af'), "#68777b")
        if wall == "brick":
            for j in range(y+4,328,5):
                d.line((x,j,x+141,j), "#98735d")
                for k in range(x+6*(j%2), x+141, 13):
                    d.line((k,j-4,k,j), "#98735d")
        h, inset = (8,0) if roof == 'flat' else (43,35 if roof == 'hip' else 0)
        d.polygon([(x-2,y),(x+inset,y-h),(x+142-inset,y-h),(x+144,y)], COLOURS.get(cap, '#464345'))
        d.rectangle((x-2,y,x+144,y+3), "#e8e4d7")
        for j in range(count):
            u = x + int(142*(j+.5)/count)
            d.rectangle((u-12,y-27,u+12,y-4),"#e7e4dc")
            d.rectangle((u-8,y-24,u+8,y-7),"#384f5c")
            d.rectangle((u-14,y-31,u+14,y-27),"#202e37")
        for level in range(n):
            num = up if level else ground + int(door != 'none')
            for j in range(num):
                u = x + int(142*(j+.5)/num)
                v = 328 - 52*level
                entry = not level and j == dict(left=0, centre=num//2, right=num-1, none=-1)[door]
                display = shop and not level and not entry
                w = int(55/num) if display else min(10, int(53/num))
                bottom = v if entry else v-6 if display else v-13
                d.rectangle((u-w,v-39,u+w,bottom), "#20303b" if entry else "#385d70", "#f5eee6", 2)
                if entry:
                    d.ellipse((u+2,v-19,u+5,v-16),"#e6b151")
                elif not display:
                    d.line((u-w,v-30,u+w,v-30),"#f5eee6")
                    d.line((u,v-39,u,bottom),"#f5eee6")
    img.save(HERE / name, quality=91)


if __name__ == "__main__":
    drawing(KEY, "street.jpg", "HARBOUR LANE     /     Ten invented fronts     •     Read from left to right")


def map_cards():
    import sys
    root = HERE.parents[2]
    sys.path[:0] = [str(root), str(root / "tests")]
    from test_street_fronts import street, E, F
    from fresing_render.core import place_fit, place_details
    rd = place_fit.work_out(street, details=place_details.Options(frozenset({"outlines"})))
    pl = rd.place
    book = E.catalogue(pl, pl.raw.map)
    layer = E.Layer()
    return book, layer, F.cards(book, layer, pl.workshop)


def row(card):
    from fresing_render.core.street_fronts import OPTIONS
    return tuple(card.values[k] for k in OPTIONS)


if __name__ == "__main__":
    book, layer, cards = map_cards()
    drawing([row(c) for c in cards], "map.jpg", "HARBOUR LANE     /     The map's first guess")


def score():
    import json
    from test_street_fronts import E, F, street
    from fresing_render.core import place_fit, place_details
    book, layer, cards = map_cards()
    before = [row(c) for c in cards]
    answers = json.loads((HERE / "answers.json").read_text())
    for c, (values, _) in zip(cards, answers, strict=True):
        for key, value in zip(F.OPTIONS, values, strict=True):
            c.set(key, value)
        c.confirm()
    F.batch(book, layer, cards, "fronts-trial")

    def write(pl):
        base = E.catalogue(pl, pl.raw.map, known=book)
        return E.write(E.lay(base, layer), pl, plants=False)

    rd = place_fit.work_out(street, edits=write, details=place_details.Options(frozenset({"outlines"})))
    after = [row(c) for c in F.cards(E.catalogue(rd.place, rd.place.raw.map, known=book), layer, rd.place.workshop)]
    drawing(after, "checked.jpg", "HARBOUR LANE     /     After the independent reading")
    for n, (key, a, b, (_, seconds)) in enumerate(zip(KEY, before, after, answers, strict=True), 1):
        print(n, seconds, sum(x == y for x,y in zip(a,key)), sum(x == y for x,y in zip(b,key)))
    print("Layer bytes",len(json.dumps(layer.to_data(), separators=(",",":")).encode()))
    print("Real openings",len(rd.place.workshop.openings))
    return rd.place.workshop


if __name__ == "__main__":
    score()
