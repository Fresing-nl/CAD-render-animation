"""1018i · Two streets. Run with Python from the checkout to redraw growth.svg."""
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fresing_render.core import building as B
from fresing_render.core import building_grow as H
from fresing_render.core import building_rows as R
from fresing_render.core import building_shape as S
from fresing_render.core import building_styles as ST

INK, LINE, PAPER = "#20343f", "#839298", "#fcfbf7"
ACCENT, NEW = "#126b69", "#b2ddd3"
W = 1920
out = []


def text(x, y, label, size=16, fill=INK, bold=False):
    weight = 700 if bold else 400
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}">{label}</text>')


def rect(x, y, w, h, fill=PAPER, stroke=INK, weight=1):
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{weight}"/>')


def line(x, y, u, v, stroke=INK, weight=1):
    out.append(f'<path d="M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}" stroke="{stroke}" stroke-width="{weight}"/>')


def street(style, seed, name, y):
    houses = [H.grow(b) for b in R.row(seed, "row", style, 40)]
    assert len(houses) == 40
    last = None
    extensions = 0
    for b in houses:
        assert not H.check(b)
        sig = sorted(i["id"] for i in H.items(b))
        assert sig and sig != last
        last = sig
        extensions += "rear_extension" in sig
        roof = b.parts[0].roof
        assert roof.dormers or roof.chimneys or len(b.parts) > 1 or any(
            i["family"] == "roofs" or i["z1"]-i["z0"] > 1 for i in H.items(b))
    text(70, y, name, 32, bold=True)
    text(750, y, f"40 houses    /    {extensions} rear extensions    /    street {seed}", 20, ACCENT)
    text(1535, y, "FRONT     +     ROOF PLAN", 16, LINE, True)
    scale = min(1700 / max(sum(S.bbox(b.parts[0].outline)[2] for b in houses[j:j+10])
                           for j in range(0, 40, 10)), 25)
    for j in range(0, 40, 10):
        row = houses[j:j+10]
        top = max(B.top(b) for b in row)
        depth = max(max(pt[1] for p in b.parts for pt in p.outline) for b in row)
        ground = y + 50 + top*scale
        base = ground + 58 + depth*scale
        x = start = (W - sum(S.bbox(b.parts[0].outline)[2] for b in row)*scale)/2
        text(start-44, ground-4, f"{j+1:02d}", 18, ACCENT, True)
        for k, b in enumerate(row):
            p = b.parts[0]
            w, d = S.bbox(p.outline)[2:]
            elevation(b, x, ground, scale, w)
            plan(b, x, base, scale, w, d)
            text(x+scale*w/2-9, ground+22, f"{j+k+1:02d}", 14, LINE)
            x += scale*w
        line(start, ground, x, ground, INK, 2)
        text(x+16, ground-4, str(j+10), 18, ACCENT, True)
        y = base + 98
        line(70, y-25, W-70, y-25, "#c7cecb")
    return y


def elevation(b, x, ground, s, w):
    p = b.parts[0]
    h = B.eaves(p)
    ridge = h+B.roof_height(p)

    def box(a, c, low, high, colour=PAPER, stroke=INK):
        rect(x+a*s, ground-high*s, (c-a)*s, (high-low)*s, colour, stroke)

    box(0, w, 0, h)
    box(0, w, h, ridge, "#e1e4e3")
    for ox, _, width, _, above in p.roof.chimneys:
        box(ox-width/2, ox+width/2, ridge-.6, ridge+above, PAPER)
        box(ox-width/2-.05, ox+width/2+.05, ridge+above-.1, ridge+above, INK)
    additions = [d for item in H.items(b) for d in item["detail"].get("dormers", [])]
    for d in p.roof.dormers:
        if d["wall"] == 0:
            a = d["at"]-d["w"]/2
            box(a, a+d["w"], h+.35, h+.35+d["h"])
            box(a+.09, a+d["w"]-.09, h+.45, h+.24+d["h"], NEW if d in additions else "#e5eeee")
            for k in range(1, max(2, round(d["w"]))):
                u = a + k*d["w"]/max(2, round(d["w"]))
                line(x+u*s, ground-(h+.45)*s, x+u*s, ground-(h+.24+d["h"])*s)
    for o in B.openings(b, p, 0):
        a, c, low, high = o.u0, o.u1, o.z0, o.z1
        piece = ST.piece(b, o.letter)
        if piece.get("shutters", "none") not in ("none", "roller"):
            box(a-(c-a)*.45, a, low, high, "#d5d9d8", LINE)
            box(c, c+(c-a)*.45, low, high, "#d5d9d8", LINE)
        box(a, c, low, high, INK if o.kind == "door" else "#e5eeee")
        if o.kind != "door":
            line(x+(a+c)/2*s, ground-low*s, x+(a+c)/2*s, ground-high*s, LINE)
            line(x+a*s, ground-(high-.36)*s, x+c*s, ground-(high-.36)*s, LINE)
        if piece.get("box") or piece.get("balcony"):
            box(a-.09, c+.09, low-.12, low, INK)
    for item in H.items(b):
        a, y0, c, y1 = S.bbox(item["outline"])
        low, high = item["z0"], item["z1"]
        if item["family"] == "roofs":
            if item["id"] == "chimney" or "dormers" in item["detail"]:
                continue
            if (y0+y1)/2 > S.bbox(p.outline)[3]/2:
                low = max(low, ridge)
        elif item["wall"] != 0:
            continue
        if high > low:
            box(a, c, low, high, "none" if high-low > .85 and c-a > .6 else NEW, ACCENT)


def plan(b, x, base, s, w, d):
    p = b.parts[0]
    rect(x, base-d*s, w*s, d*s, "#f1f1ed")
    line(x, base-d*s/2, x+w*s, base-d*s/2, LINE)
    for dx, dy, width, depth, _ in p.roof.chimneys:
        rect(x+(dx-width/2)*s, base-(dy+depth/2)*s, width*s, depth*s, INK)
    additions = [d for item in H.items(b) for d in item["detail"].get("dormers", [])]
    for dormer in p.roof.dormers:
        if dormer in additions:
            continue
        left = dormer["at"]-dormer["w"]/2
        if dormer["wall"] == 2:
            left = w-left-dormer["w"]
        pitch = math.tan(math.radians(p.roof.pitch))
        run = dormer["h"]/pitch
        back = .35/pitch+run if dormer["wall"] == 0 else d-.35/pitch
        rect(x+left*s, base-s*back, dormer["w"]*s, run*s)
    for i in H.items(b):
        a, u, c, v = S.bbox(i["outline"])
        if "dormers" in i["detail"]:
            for dormer in i["detail"]["dormers"]:
                left = dormer["at"]-dormer["w"]/2
                if dormer["wall"] == 2:
                    left = w-left-dormer["w"]
                rect(x+left*s, base-v*s, dormer["w"]*s, (v-u)*s, NEW, ACCENT)
        else:
            rect(x+a*s, base-v*s, (c-a)*s, (v-u)*s, NEW, ACCENT)
        if i["part"]:
            line(x+a*s, base-v*s, x+c*s, base-u*s, ACCENT)
            text(x+(a+.18)*s, base-(v-.72)*s, str(i["year"]), 12, ACCENT, True)


if __name__ == "__main__":
    text(70, 65, "1018i     /     BUILDINGS", 18, ACCENT, True)
    text(70, 127, "What houses grow", 50, bold=True)
    text(800, 102, "Grey shows the original house. Green marks additions.", 22, ACCENT)
    text(800, 135, "Read each street left to right in four runs of ten. The street is below each plan.", 19)
    y = street("nl_thirties", 1023, "01    Dutch thirties", 220)
    y = street("it_old_town", 1024, "02    Italian old town", y+52)
    text(70, y+20, "Schematic elevations and roof plans in metres    /    rectangles show the space each fitting needs", 18, LINE)
    header = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{int(y+74)}" '
              f'viewBox="0 0 {W} {int(y+74)}" font-family="DejaVu Sans, sans-serif">\n'
              f'<rect width="100%" height="100%" fill="{PAPER}"/>')
    Path(__file__).with_name("growth.svg").write_text("\n".join([header, *out, "</svg>"]), encoding="utf-8")
